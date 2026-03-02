from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table, JSON, DateTime
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

media_theme_association = Table(
    'media_theme',
    Base.metadata,
    Column('media_id', Integer, ForeignKey('media_items.id')),
    Column('theme_id', Integer, ForeignKey('themes.id'))
)

media_collection_association = Table(
    'media_collection',
    Base.metadata,
    Column('media_id', Integer, ForeignKey('media_items.id')),
    Column('collection_id', Integer, ForeignKey('collections.id'))
)

class MediaItem(Base):
    __tablename__ = 'media_items'

    id = Column(Integer, primary_key=True)
    filepath = Column(String, unique=True, nullable=False)
    filename = Column(String, nullable=False)
    file_type = Column(String)  # image, video, text
    file_hash = Column(String, index=True)
    file_size = Column(Integer)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    metadata_json = Column(JSON)
    embedding = Column(JSON, nullable=True)
    thumbnail_path = Column(String, nullable=True)
    rating = Column(Integer, default=0) # 0-5 stars
    color_label = Column(String, nullable=True) # Red, Green, Blue, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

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
