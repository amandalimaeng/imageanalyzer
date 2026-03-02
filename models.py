from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table, JSON, DateTime, Boolean
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

media_theme_association = Table(
    'media_theme', Base.metadata,
    Column('media_id', Integer, ForeignKey('media_items.id')),
    Column('theme_id', Integer, ForeignKey('themes.id'))
)

media_collection_association = Table(
    'media_collection', Base.metadata,
    Column('media_id', Integer, ForeignKey('media_items.id')),
    Column('collection_id', Integer, ForeignKey('collections.id'))
)

class Project(Base):
    __tablename__ = 'projects'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    media_items = relationship('MediaItem', back_populates='project')

class MediaItem(Base):
    __tablename__ = 'media_items'
    id = Column(Integer, primary_key=True)
    filepath = Column(String, unique=True, nullable=False)
    filename = Column(String, nullable=False)
    file_type = Column(String)
    file_hash = Column(String, index=True)
    perceptual_hash = Column(String, index=True) # phash for duplicates
    file_size = Column(Integer)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    metadata_json = Column(JSON)
    embedding = Column(JSON, nullable=True)
    thumbnail_path = Column(String, nullable=True)
    rating = Column(Integer, default=0)
    color_label = Column(String, nullable=True)
    is_favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    project_id = Column(Integer, ForeignKey('projects.id'))
    project = relationship('Project', back_populates='media_items')
    themes = relationship('Theme', secondary=media_theme_association, back_populates='media_items')
    collections = relationship('Collection', secondary=media_collection_association, back_populates='media_items')

class Theme(Base):
    __tablename__ = 'themes'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    media_items = relationship('MediaItem', secondary=media_theme_association, back_populates='themes')

class Collection(Base):
    __tablename__ = 'collections'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=True)
    media_items = relationship('MediaItem', secondary=media_collection_association, back_populates='collections')

class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id = Column(Integer, primary_key=True)
    media_id = Column(Integer, ForeignKey('media_items.id'))
    action = Column(String) # e.g. "update_metadata", "add_theme"
    details = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
