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
    embedding = Column(JSON, nullable=True)  # Store list of floats
    created_at = Column(DateTime, default=datetime.utcnow)

    themes = relationship('Theme', secondary=media_theme_association, back_populates='media_items')

class Theme(Base):
    __tablename__ = 'themes'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    media_items = relationship('MediaItem', secondary=media_theme_association, back_populates='themes')
