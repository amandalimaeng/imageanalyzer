import hashlib
import os
import json
import cv2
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
        _ai_model = SentenceTransformer('clip-ViT-B-32')
    return _ai_model

def get_file_hash(filepath):
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def get_decimal_from_dms(dms, ref):
    def _convert(val):
        if hasattr(val, 'numerator') and hasattr(val, 'denominator'):
            return float(val.numerator) / float(val.denominator)
        return float(val)
    degrees = _convert(dms[0])
    minutes = _convert(dms[1]) / 60.0
    seconds = _convert(dms[2]) / 3600.0
    if ref in ['S', 'W']:
        degrees, minutes, seconds = -degrees, -minutes, -seconds
    return degrees + minutes + seconds

def get_coordinates(geotagging):
    if not geotagging or 'GPSLatitude' not in geotagging:
        return None, None
    try:
        lat = get_decimal_from_dms(geotagging['GPSLatitude'], geotagging['GPSLatitudeRef'])
        lon = get_decimal_from_dms(geotagging['GPSLongitude'], geotagging['GPSLongitudeRef'])
        return lat, lon
    except Exception: return None, None

def generate_thumbnail(filepath, output_dir, file_type, size=(200, 200)):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    file_hash = get_file_hash(filepath)
    thumb_name = f"{file_hash}.jpg"
    thumb_path = os.path.join(output_dir, thumb_name)

    if os.path.exists(thumb_path):
        return thumb_path

    try:
        if file_type == 'image':
            img = Image.open(filepath)
            img.thumbnail(size)
            img.convert("RGB").save(thumb_path, "JPEG")
            return thumb_path
        elif file_type == 'video':
            cap = cv2.VideoCapture(filepath)
            success, frame = cap.read()
            if success:
                # Save a frame from the middle of the video
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames // 2)
                success, frame = cap.read()
                if success:
                    frame = cv2.resize(frame, size)
                    cv2.imwrite(thumb_path, frame)
                    return thumb_path
            cap.release()
    except Exception as e:
        print(f"Thumbnail error: {e}")
    return None

def get_image_metadata(filepath):
    try:
        img = Image.open(filepath)
        info = img._getexif()
        metadata = {"width": img.width, "height": img.height, "format": img.format}
        if info:
            for tag, value in info.items():
                decoded = TAGS.get(tag, tag)
                if decoded != 'GPSInfo':
                    metadata[str(decoded)] = str(value)

        geotags = {}
        if info:
            for (idx, tag) in TAGS.items():
                if tag == 'GPSInfo' and idx in info:
                    for (key, val) in GPSTAGS.items():
                        if key in info[idx]: geotags[val] = info[idx][key]

        lat, lon = get_coordinates(geotags)
        model = get_ai_model()
        embedding = model.encode(img).tolist()
        return metadata, lat, lon, embedding
    except Exception as e:
        return {"error": str(e)}, None, None, None

def get_video_metadata(filepath):
    try:
        parser = createParser(filepath)
        metadata_obj = extractMetadata(parser)
        data = metadata_obj.exportDictionary() if metadata_obj else {}
        flat_data = {}
        for k, v in data.items():
            if isinstance(v, dict):
                for sk, sv in v.items(): flat_data[f"{k}_{sk}"] = str(sv)
            else: flat_data[k] = str(v)
        return flat_data, None, None, None
    except Exception as e:
        return {"error": str(e)}, None, None, None

def get_text_metadata(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(2000)
        return {"size": os.path.getsize(filepath), "sample": content[:200]}, None, None, None
    except Exception as e:
        return {"error": str(e)}, None, None, None
