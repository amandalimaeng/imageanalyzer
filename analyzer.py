import os
import json
import numpy as np
from sqlalchemy.orm import sessionmaker, joinedload
from sqlalchemy import create_engine, or_, and_
from models import Base, MediaItem, Theme
from extractors import get_file_hash, get_image_metadata, get_video_metadata, get_text_metadata

class MediaAnalyzer:
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.flv', '.wmv'}
    TEXT_EXTENSIONS = {'.txt', '.md', '.csv', '.log'}

    def __init__(self, db_url='sqlite:///media_analyzer.db'):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)

    def get_file_type(self, extension):
        ext = extension.lower()
        if ext in self.IMAGE_EXTENSIONS:
            return 'image'
        elif ext in self.VIDEO_EXTENSIONS:
            return 'video'
        elif ext in self.TEXT_EXTENSIONS:
            return 'text'
        return 'unknown'

    def scan_directory(self, directory_path):
        results = []
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                filepath = os.path.abspath(os.path.join(root, file))
                ext = os.path.splitext(file)[1]
                file_type = self.get_file_type(ext)
                if file_type != 'unknown':
                    results.append((filepath, file_type))
        return results

    def process_and_save(self, filepath, file_type):
        session = self.Session()
        try:
            existing = session.query(MediaItem).filter_by(filepath=filepath).first()
            if existing:
                return existing

            file_hash = get_file_hash(filepath)
            file_size = os.path.getsize(filepath)
            filename = os.path.basename(filepath)

            metadata, lat, lon, embedding = {}, None, None, None
            if file_type == 'image':
                metadata, lat, lon, embedding = get_image_metadata(filepath)
            elif file_type == 'video':
                metadata, lat, lon, embedding = get_video_metadata(filepath)
            elif file_type == 'text':
                metadata, lat, lon, embedding = get_text_metadata(filepath)

            item = MediaItem(
                filepath=filepath,
                filename=filename,
                file_type=file_type,
                file_hash=file_hash,
                file_size=file_size,
                latitude=lat,
                longitude=lon,
                metadata_json=metadata,
                embedding=embedding
            )
            session.add(item)
            session.commit()
            session.refresh(item)
            return item
        except Exception as e:
            session.rollback()
            print(f"Error processing {filepath}: {e}")
            return None
        finally:
            session.close()

    def search_items(self, file_hash=None, theme_name=None, has_geo=False, query_text=None, metadata_filters=None):
        session = self.Session()
        try:
            query = session.query(MediaItem).options(joinedload(MediaItem.themes))
            if file_hash:
                query = query.filter(MediaItem.file_hash == file_hash)
            if theme_name:
                query = query.join(MediaItem.themes).filter(Theme.name == theme_name)
            if has_geo:
                query = query.filter(MediaItem.latitude.isnot(None), MediaItem.longitude.isnot(None))
            if query_text:
                query = query.filter(or_(
                    MediaItem.filename.like(f"%{query_text}%"),
                    MediaItem.filepath.like(f"%{query_text}%")
                ))

            items = query.all()

            # Application side filtering for detailed metadata
            if metadata_filters:
                filtered_items = []
                for item in items:
                    match = True
                    meta = item.metadata_json or {}
                    for k, v in metadata_filters.items():
                        if k in meta:
                            if str(v).lower() not in str(meta[k]).lower():
                                match = False
                                break
                        else:
                            match = False
                            break
                    if match:
                        filtered_items.append(item)
                return filtered_items

            return items
        finally:
            session.close()

    def list_all_items(self):
        session = self.Session()
        try:
            return session.query(MediaItem).options(joinedload(MediaItem.themes)).all()
        finally:
            session.close()

    def add_theme_to_item(self, item_id, theme_name):
        session = self.Session()
        try:
            item = session.query(MediaItem).get(item_id)
            if not item: return False
            theme = session.query(Theme).filter_by(name=theme_name).first()
            if not theme:
                theme = Theme(name=theme_name)
                session.add(theme)
            if theme not in item.themes:
                item.themes.append(theme)
            session.commit()
            return True
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()

    def find_similar(self, item_id, top_n=5):
        session = self.Session()
        try:
            target = session.query(MediaItem).get(item_id)
            if not target or not target.embedding:
                return []

            target_emb = np.array(target.embedding)
            all_items = session.query(MediaItem).filter(MediaItem.id != item_id, MediaItem.embedding.isnot(None)).all()

            similarities = []
            for item in all_items:
                item_emb = np.array(item.embedding)
                # Cosine similarity
                sim = np.dot(target_emb, item_emb) / (np.linalg.norm(target_emb) * np.linalg.norm(item_emb))
                similarities.append((item, sim))

            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_n]
        finally:
            session.close()
