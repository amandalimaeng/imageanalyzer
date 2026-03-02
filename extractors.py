import hashlib
import os
import json
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata
from sentence_transformers import SentenceTransformer
import torch

# Global model for AI similarity (CLIP)
_ai_model = None

def get_ai_model():
    global _ai_model
    if _ai_model is None:
        # clip-ViT-B-32 is good for image similarity
        _ai_model = SentenceTransformer('clip-ViT-B-32')
    return _ai_model

def get_file_hash(filepath):
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def get_geotagging(exif_data):
    if not exif_data:
        return None
    geotagging = {}
    for (idx, tag) in TAGS.items():
        if tag == 'GPSInfo':
            if idx not in exif_data:
                return None
            for (key, val) in GPSTAGS.items():
                if key in exif_data[idx]:
                    geotagging[val] = exif_data[idx][key]
    return geotagging

def get_decimal_from_dms(dms, ref):
    def _convert(val):
        if hasattr(val, 'numerator') and hasattr(val, 'denominator'):
            return float(val.numerator) / float(val.denominator)
        return float(val)

    degrees = _convert(dms[0])
    minutes = _convert(dms[1]) / 60.0
    seconds = _convert(dms[2]) / 3600.0

    if ref in ['S', 'W']:
        degrees = -degrees
        minutes = -minutes
        seconds = -seconds
    return degrees + minutes + seconds

def get_coordinates(geotagging):
    if not geotagging or 'GPSLatitude' not in geotagging or 'GPSLongitude' not in geotagging:
        return None, None
    try:
        lat = get_decimal_from_dms(geotagging['GPSLatitude'], geotagging['GPSLatitudeRef'])
        lon = get_decimal_from_dms(geotagging['GPSLongitude'], geotagging['GPSLongitudeRef'])
        return lat, lon
    except Exception:
        return None, None

def get_image_metadata(filepath):
    try:
        img = Image.open(filepath)
        info = img._getexif()
        metadata = {"width": img.width, "height": img.height, "format": img.format}
        if info:
            for tag, value in info.items():
                decoded = TAGS.get(tag, tag)
                if decoded == 'GPSInfo':
                    continue
                if isinstance(value, bytes):
                    value = value.decode(errors='replace')
                metadata[str(decoded)] = str(value)

        geotags = get_geotagging(info)
        lat, lon = get_coordinates(geotags)

        # AI Embedding
        model = get_ai_model()
        embedding = model.encode(img).tolist()

        return metadata, lat, lon, embedding
    except Exception as e:
        return {"error": str(e)}, None, None, None

def get_video_metadata(filepath):
    try:
        parser = createParser(filepath)
        if not parser:
            return {"error": "Unable to parse video"}, None, None, None

        metadata_obj = extractMetadata(parser)
        if not metadata_obj:
            return {"error": "No metadata found"}, None, None, None

        data = metadata_obj.exportDictionary()
        # Flat dict for easier filtering
        flat_data = {}
        for k, v in data.items():
            if isinstance(v, dict):
                for sk, sv in v.items():
                    flat_data[f"{k}_{sk}"] = str(sv)
            else:
                flat_data[k] = str(v)

        return flat_data, None, None, None
    except Exception as e:
        return {"error": str(e)}, None, None, None

def get_text_metadata(filepath):
    try:
        stats = os.stat(filepath)
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(2000)
            lines = content.count('\n')
            words = len(content.split())

        return {
            "size": stats.st_size,
            "sample": content[:200],
            "lines": lines,
            "words": words
        }, None, None, None
    except Exception as e:
        return {"error": str(e)}, None, None, None
