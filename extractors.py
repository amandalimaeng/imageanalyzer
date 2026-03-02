import hashlib
import os
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata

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
    degrees = dms[0]
    minutes = dms[1] / 60.0
    seconds = dms[2] / 3600.0

    if ref in ['S', 'W']:
        degrees = -degrees
        minutes = -minutes
        seconds = -seconds

    return degrees + minutes + seconds

def get_coordinates(geotagging):
    if not geotagging:
        return None, None

    lat = get_decimal_from_dms(geotagging['GPSLatitude'], geotagging['GPSLatitudeRef'])
    lon = get_decimal_from_dms(geotagging['GPSLongitude'], geotagging['GPSLongitudeRef'])

    return lat, lon

def get_image_metadata(filepath):
    try:
        img = Image.open(filepath)
        info = img._getexif()
        metadata = {}
        if info:
            for tag, value in info.items():
                decoded = TAGS.get(tag, tag)
                if decoded == 'GPSInfo':
                    continue
                if isinstance(value, bytes):
                    value = value.decode(errors='replace')
                metadata[decoded] = str(value)

        geotags = get_geotagging(info)
        lat, lon = None, None
        if geotags:
            try:
                lat, lon = get_coordinates(geotags)
            except Exception:
                pass

        return metadata, lat, lon
    except Exception as e:
        return {"error": str(e)}, None, None

def get_video_metadata(filepath):
    try:
        parser = createParser(filepath)
        if not parser:
            return {"error": "Unable to parse video"}, None, None

        metadata = extractMetadata(parser)
        if not metadata:
            return {"error": "No metadata found"}, None, None

        data = metadata.exportDictionary()
        return data, None, None
    except Exception as e:
        return {"error": str(e)}, None, None

def get_text_metadata(filepath):
    try:
        stats = os.stat(filepath)
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(1000) # read first 1000 chars
            lines = content.count('\n')
            words = len(content.split())

        return {
            "size": stats.st_size,
            "sample": content[:200],
            "estimated_lines": lines,
            "estimated_words": words
        }, None, None
    except Exception as e:
        return {"error": str(e)}, None, None
