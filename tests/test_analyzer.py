import os
import pytest
import numpy as np
from extractors import get_file_hash, get_text_metadata
from analyzer import MediaAnalyzer
from models import MediaItem, Theme

def test_get_file_hash(tmp_path):
    d = tmp_path / "test.txt"
    d.write_text("hello world")
    expected_hash = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
    assert get_file_hash(str(d)) == expected_hash

def test_get_text_metadata(tmp_path):
    d = tmp_path / "test_meta.txt"
    content = "Line 1\nLine 2\nLine 3"
    d.write_text(content)
    metadata, lat, lon, emb = get_text_metadata(str(d))
    assert metadata['lines'] == 2
    assert metadata['size'] == len(content)
    assert lat is None
    assert lon is None
    assert emb is None

def test_media_analyzer_db_ops(tmp_path):
    db_file = tmp_path / "test.db"
    analyzer = MediaAnalyzer(db_url=f"sqlite:///{db_file}")

    test_file = tmp_path / "dummy.txt"
    test_file.write_text("dummy content")

    item = analyzer.process_and_save(str(test_file), 'text')
    assert item is not None
    assert item.filename == "dummy.txt"

    success = analyzer.add_theme_to_item(item.id, "TestTheme")
    assert success is True

    results = analyzer.search_items(theme_name="TestTheme")
    assert len(results) == 1
    assert results[0].filename == "dummy.txt"

def test_similarity_search(tmp_path):
    db_file = tmp_path / "test_sim.db"
    analyzer = MediaAnalyzer(db_url=f"sqlite:///{db_file}")

    # Mock items with manual embeddings
    session = analyzer.Session()
    item1 = MediaItem(filepath="f1", filename="f1", embedding=[1.0, 0.0, 0.0])
    item2 = MediaItem(filepath="f2", filename="f2", embedding=[0.9, 0.1, 0.0])
    item3 = MediaItem(filepath="f3", filename="f3", embedding=[0.0, 1.0, 0.0])
    session.add_all([item1, item2, item3])
    session.commit()

    similar = analyzer.find_similar(item1.id)
    assert len(similar) == 2
    assert similar[0][0].filename == "f2" # f2 is more similar to f1 than f3 is
    assert similar[0][1] > 0.8
    session.close()

def test_advanced_filtering(tmp_path):
    db_file = tmp_path / "test_filt.db"
    analyzer = MediaAnalyzer(db_url=f"sqlite:///{db_file}")

    session = analyzer.Session()
    item1 = MediaItem(filepath="f1", filename="f1", metadata_json={"res": "1080p", "fps": "60"})
    item2 = MediaItem(filepath="f2", filename="f2", metadata_json={"res": "720p", "fps": "30"})
    session.add_all([item1, item2])
    session.commit()
    session.close()

    results = analyzer.search_items(metadata_filters={"res": "1080p"})
    assert len(results) == 1
    assert results[0].filename == "f1"

    results = analyzer.search_items(metadata_filters={"fps": "30"})
    assert len(results) == 1
    assert results[0].filename == "f2"
