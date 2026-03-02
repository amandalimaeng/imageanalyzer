import os
import json
import numpy as np
from sqlalchemy.orm import sessionmaker, joinedload
from sqlalchemy import create_engine, or_, and_, inspect, text
from models import Base, MediaItem, Theme, Collection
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
        """Simple migration logic to add missing columns to existing DB."""
        inspector = inspect(self.engine)
        cols = [c['name'] for c in inspector.get_columns('media_items')]

        needed = {
            'embedding': 'JSON',
            'thumbnail_path': 'VARCHAR',
            'rating': 'INTEGER DEFAULT 0',
            'color_label': 'VARCHAR'
        }

        with self.engine.connect() as conn:
            for col, type_info in needed.items():
                if col not in cols:
                    try:
                        conn.execute(text(f"ALTER TABLE media_items ADD COLUMN {col} {type_info}"))
                        conn.commit()
                        print(f"Migration: Added column {col}")
                    except Exception as e:
                        print(f"Migration error for {col}: {e}")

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

    def process_and_save(self, filepath, file_type):
        session = self.Session()
        try:
            existing = session.query(MediaItem).filter_by(filepath=filepath).first()
            if existing: return existing

            file_hash = get_file_hash(filepath)
            file_size = os.path.getsize(filepath)
            filename = os.path.basename(filepath)

            metadata, lat, lon, embedding = {}, None, None, None
            if file_type == 'image': metadata, lat, lon, embedding = get_image_metadata(filepath)
            elif file_type == 'video': metadata, lat, lon, embedding = get_video_metadata(filepath)
            elif file_type == 'text': metadata, lat, lon, embedding = get_text_metadata(filepath)

            thumb_path = generate_thumbnail(filepath, self.thumb_dir, file_type)

            item = MediaItem(
                filepath=filepath, filename=filename, file_type=file_type,
                file_hash=file_hash, file_size=file_size, latitude=lat, longitude=lon,
                metadata_json=metadata, embedding=embedding, thumbnail_path=thumb_path
            )
            session.add(item)
            session.commit()
            session.refresh(item)
            return item
        except Exception as e:
            session.rollback()
            print(f"Error processing {filepath}: {e}")
            return None
        finally: session.close()

    def search_items(self, query_text=None, theme_name=None, collection_name=None, has_geo=False, file_hash=None, rating=None, color_label=None, folder_path=None):
        session = self.Session()
        try:
            query = session.query(MediaItem).options(joinedload(MediaItem.themes), joinedload(MediaItem.collections))
            if theme_name: query = query.join(MediaItem.themes).filter(Theme.name == theme_name)
            if collection_name: query = query.join(MediaItem.collections).filter(Collection.name == collection_name)
            if has_geo: query = query.filter(MediaItem.latitude.isnot(None))
            if file_hash: query = query.filter(MediaItem.file_hash == file_hash)
            if rating is not None: query = query.filter(MediaItem.rating == rating)
            if color_label: query = query.filter(MediaItem.color_label == color_label)
            if folder_path: query = query.filter(MediaItem.filepath.like(f"{folder_path}%"))
            if query_text:
                query = query.filter(or_(MediaItem.filename.like(f"%{query_text}%"), MediaItem.filepath.like(f"%{query_text}%")))
            return query.all()
        finally: session.close()

    def update_item_properties(self, item_id, rating=None, color_label=None):
        session = self.Session()
        try:
            item = session.query(MediaItem).get(item_id)
            if item:
                if rating is not None: item.rating = rating
                if color_label is not None: item.color_label = color_label
                session.commit()
                return True
            return False
        finally: session.close()

    def get_all_folders(self):
        session = self.Session()
        try:
            paths = session.query(MediaItem.filepath).all()
            folders = set()
            for p in paths:
                folders.add(os.path.dirname(p[0]))
            return sorted(list(folders))
        finally: session.close()

    def list_all_items(self):
        session = self.Session()
        try: return session.query(MediaItem).options(joinedload(MediaItem.themes), joinedload(MediaItem.collections)).all()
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
        except Exception:
            session.rollback()
            return False
        finally: session.close()

    def create_collection(self, name, description=None):
        session = self.Session()
        try:
            col = session.query(Collection).filter_by(name=name).first()
            if not col:
                col = Collection(name=name, description=description)
                session.add(col)
                session.commit()
            return col
        finally: session.close()

    def add_item_to_collection(self, item_id, collection_id):
        session = self.Session()
        try:
            item = session.query(MediaItem).get(item_id)
            col = session.query(Collection).get(collection_id)
            if item and col and col not in item.collections:
                item.collections.append(col)
                session.commit()
                return True
            return False
        finally: session.close()

    def list_collections(self):
        session = self.Session()
        try: return session.query(Collection).all()
        finally: session.close()

    def find_similar(self, item_id, top_n=10):
        session = self.Session()
        try:
            target = session.query(MediaItem).get(item_id)
            if not target or not target.embedding: return []
            target_emb = np.array(target.embedding)
            all_items = session.query(MediaItem).filter(MediaItem.id != item_id, MediaItem.embedding.isnot(None)).all()
            sims = []
            for item in all_items:
                item_emb = np.array(item.embedding)
                sim = np.dot(target_emb, item_emb) / (np.linalg.norm(target_emb) * np.linalg.norm(item_emb))
                sims.append((item, sim))
            sims.sort(key=lambda x: x[1], reverse=True)
            return sims[:top_n]
        finally: session.close()
