import os
import json
import numpy as np
import imagehash
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from sqlalchemy.orm import sessionmaker, joinedload
from sqlalchemy import create_engine, or_, and_, inspect, text
from models import Base, MediaItem, Theme, Collection, Project, AuditLog
from extractors import get_file_hash, get_image_metadata, get_video_metadata, get_text_metadata, generate_thumbnail

class MediaAnalyzer:
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.flv', '.wmv'}
    TEXT_EXTENSIONS = {'.txt', '.md', '.csv', '.log'}

    def __init__(self, db_url='sqlite:///media_analyzer.db', thumb_dir='thumbnails'):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self._run_migrations()
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.thumb_dir = thumb_dir

    def _run_migrations(self):
        inspector = inspect(self.engine)
        cols = [c['name'] for c in inspector.get_columns('media_items')]
        needed = {
            'embedding': 'JSON', 'thumbnail_path': 'VARCHAR', 'rating': 'INTEGER DEFAULT 0',
            'color_label': 'VARCHAR', 'is_favorite': 'BOOLEAN DEFAULT 0', 'perceptual_hash': 'VARCHAR', 'project_id': 'INTEGER'
        }
        with self.engine.connect() as conn:
            for col, t in needed.items():
                if col not in cols:
                    try:
                        conn.execute(text(f"ALTER TABLE media_items ADD COLUMN {col} {t}"))
                        conn.commit()
                    except: pass

    def get_file_type(self, extension):
        ext = extension.lower()
        if ext in self.IMAGE_EXTENSIONS: return 'image'
        if ext in self.VIDEO_EXTENSIONS: return 'video'
        if ext in self.TEXT_EXTENSIONS: return 'text'
        return 'unknown'

    def scan_directory(self, directory_path):
        results = []
        for root, _, files in os.walk(directory_path):
            for file in files:
                filepath = os.path.abspath(os.path.join(root, file))
                file_type = self.get_file_type(os.path.splitext(file)[1])
                if file_type != 'unknown': results.append((filepath, file_type))
        return results

    def log_action(self, media_id, action, details=""):
        session = self.Session()
        try:
            log = AuditLog(media_id=media_id, action=action, details=str(details))
            session.add(log)
            session.commit()
        finally: session.close()

    def process_and_save(self, filepath, file_type, project_id=None):
        session = self.Session()
        try:
            existing = session.query(MediaItem).filter_by(filepath=filepath).first()
            if existing: return existing
            h = get_file_hash(filepath)
            meta, lat, lon, emb, phash = {}, None, None, None, None
            if file_type == 'image': meta, lat, lon, emb, phash = get_image_metadata(filepath)
            elif file_type == 'video': meta, lat, lon, emb, phash = get_video_metadata(filepath)
            elif file_type == 'text': meta, lat, lon, emb, phash = get_text_metadata(filepath)

            item = MediaItem(
                filepath=filepath, filename=os.path.basename(filepath), file_type=file_type,
                file_hash=h, perceptual_hash=phash, file_size=os.path.getsize(filepath),
                latitude=lat, longitude=lon, metadata_json=meta, embedding=emb,
                thumbnail_path=generate_thumbnail(filepath, self.thumb_dir, file_type),
                project_id=project_id
            )
            session.add(item)
            session.commit()
            session.refresh(item)
            self.log_action(item.id, "import", f"Imported from {filepath}")
            return item
        except Exception as e:
            print(f"Error: {e}"); return None
        finally: session.close()

    def search_items(self, query=None, theme=None, collection=None, has_geo=False, rating=None, color=None, folder=None, project_id=None, file_hash=None, theme_name=None, collection_name=None, color_label=None, folder_path=None, query_text=None):
        # Compatibility layer for different callers
        query = query or query_text
        theme = theme or theme_name
        collection = collection or collection_name
        color = color or color_label
        folder = folder or folder_path

        session = self.Session()
        try:
            q = session.query(MediaItem).options(joinedload(MediaItem.themes), joinedload(MediaItem.collections))
            if project_id: q = q.filter(MediaItem.project_id == project_id)
            if theme: q = q.join(MediaItem.themes).filter(Theme.name == theme)
            if collection: q = q.join(MediaItem.collections).filter(Collection.name == collection)
            if has_geo: q = q.filter(MediaItem.latitude.isnot(None))
            if rating is not None: q = q.filter(MediaItem.rating == rating)
            if color: q = q.filter(MediaItem.color_label == color)
            if folder: q = q.filter(MediaItem.filepath.like(f"{folder}%"))
            if file_hash: q = q.filter(MediaItem.file_hash == file_hash)
            if query: q = q.filter(or_(MediaItem.filename.like(f"%{query}%"), MediaItem.filepath.like(f"%{query}%")))
            return q.all()
        finally: session.close()

    def find_duplicates(self, threshold=5):
        session = self.Session()
        try:
            items = session.query(MediaItem).filter(MediaItem.perceptual_hash.isnot(None)).all()
            dupes = []
            seen = set()
            for i in range(len(items)):
                if items[i].id in seen: continue
                group = [items[i]]
                h1 = imagehash.hex_to_hash(items[i].perceptual_hash)
                for j in range(i + 1, len(items)):
                    if items[j].id in seen: continue
                    h2 = imagehash.hex_to_hash(items[j].perceptual_hash)
                    if (h1 - h2) <= threshold:
                        group.append(items[j])
                        seen.add(items[j].id)
                if len(group) > 1: dupes.append(group)
            return dupes
        finally: session.close()

    def find_similar(self, item_id, top_n=10):
        session = self.Session()
        try:
            target = session.query(MediaItem).get(item_id)
            if not target or not target.embedding: return []
            t_emb = np.array(target.embedding)
            others = session.query(MediaItem).filter(MediaItem.id != item_id, MediaItem.embedding.isnot(None)).all()
            sims = []
            for o in others:
                o_emb = np.array(o.embedding)
                s = np.dot(t_emb, o_emb) / (np.linalg.norm(t_emb) * np.linalg.norm(o_emb))
                sims.append((o, s))
            sims.sort(key=lambda x: x[1], reverse=True)
            return sims[:top_n]
        finally: session.close()

    def list_all_items(self):
        session = self.Session()
        try: return session.query(MediaItem).options(joinedload(MediaItem.themes), joinedload(MediaItem.collections)).all()
        finally: session.close()

    def list_projects(self):
        session = self.Session()
        try: return session.query(Project).all()
        finally: session.close()

    def create_project(self, name):
        session = self.Session()
        try:
            p = Project(name=name)
            session.add(p)
            session.commit()
            return p
        finally: session.close()

    def add_theme_to_item(self, item_id, theme_name):
        session = self.Session()
        try:
            item = session.query(MediaItem).get(item_id)
            if not item: return False
            theme = session.query(Theme).filter_by(name=theme_name).first()
            if not theme:
                theme = Theme(name=theme_name)
                session.add(theme)
            if theme not in item.themes: item.themes.append(theme)
            session.commit()
            return True
        except: return False
        finally: session.close()

    def update_item_props(self, item_id, **props):
        session = self.Session()
        try:
            item = session.query(MediaItem).get(item_id)
            if item:
                for k, v in props.items():
                    if hasattr(item, k): setattr(item, k, v)
                session.commit()
                self.log_action(item_id, "update_props", str(props))
                return True
            return False
        finally: session.close()

    def list_collections(self):
        session = self.Session()
        try: return session.query(Collection).all()
        finally: session.close()

    def create_collection(self, name):
        session = self.Session()
        try:
            c = Collection(name=name)
            session.add(c)
            session.commit()
            return c
        finally: session.close()

    def get_all_folders(self):
        session = self.Session()
        try:
            res = session.query(MediaItem.filepath).all()
            return sorted(list(set([os.path.dirname(r[0]) for r in res])))
        finally: session.close()

    def generate_stats_plot(self, output_path):
        session = self.Session()
        try:
            items = session.query(MediaItem.file_type, MediaItem.rating).all()
            if not items: return False
            df = pd.DataFrame(items, columns=['type', 'rating'])
            plt.figure(figsize=(10, 6))
            sns.set_theme(style="darkgrid")
            sns.countplot(data=df, x='type', palette='viridis')
            plt.title("Media Library Composition")
            plt.savefig(output_path)
            plt.close()
            return True
        except: return False
        finally: session.close()
