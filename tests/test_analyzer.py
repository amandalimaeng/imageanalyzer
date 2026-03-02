import os
import pytest
from extractors import get_file_hash, get_text_metadata

def test_get_file_hash(tmp_path):
    d = tmp_path / "test.txt"
    d.write_text("hello world")
    expected_hash = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
    assert get_file_hash(str(d)) == expected_hash

def test_get_text_metadata(tmp_path):
    d = tmp_path / "test_meta.txt"
    content = "Line 1\nLine 2\nLine 3"
    d.write_text(content)
    metadata, lat, lon = get_text_metadata(str(d))
    assert metadata['estimated_lines'] == 2 # "Line 1\nLine 2\nLine 3" has 2 \n
    assert metadata['size'] == len(content)
    assert lat is None
    assert lon is None

from analyzer import MediaAnalyzer
from models import MediaItem, Theme

def test_media_analyzer_db_ops(tmp_path):
    db_file = tmp_path / "test.db"
    analyzer = MediaAnalyzer(db_url=f"sqlite:///{db_file}")

    # Create a dummy file
    test_file = tmp_path / "dummy.txt"
    test_file.write_text("dummy content")

    # Process and save
    item = analyzer.process_and_save(str(test_file), 'text')
    assert item is not None
    assert item.filename == "dummy.txt"

    # Add theme
    success = analyzer.add_theme_to_item(item.id, "TestTheme")
    assert success is True

    # Search by theme
    results = analyzer.search_items(theme_name="TestTheme")
    assert len(results) == 1
    assert results[0].filename == "dummy.txt"

    # Search by hash
    file_hash = get_file_hash(str(test_file))
    results = analyzer.search_items(file_hash=file_hash)
    assert len(results) == 1
    assert results[0].id == item.id
