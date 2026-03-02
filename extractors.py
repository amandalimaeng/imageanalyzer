import hashlib
import os
import cv2
import imagehash
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata
from sentence_transformers import SentenceTransformer
import torch

_ai_model = None

def get_ai_model():
    global _ai_model
    if _ai_model is None:
        _ai_model = SentenceTransformer('clip-ViT-B-32')
    return _ai_model

def get_file_hash(filepath):
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        for b in iter(lambda: f.read(8192), b""): sha.update(b)
    return sha.hexdigest()

def get_perceptual_hash(filepath):
    try:
        return str(imagehash.phash(Image.open(filepath)))
    except: return None

def get_image_metadata(filepath):
    try:
        img = Image.open(filepath)
        info = img._getexif()
        metadata = {"width": img.width, "height": img.height, "mode": img.mode}
        if info:
            for tag, val in info.items():
                decoded = TAGS.get(tag, tag)
                if decoded != 'GPSInfo': metadata[str(decoded)] = str(val)

        # GPS
        lat, lon = None, None
        if info:
            for (idx, tag) in TAGS.items():
                if tag == 'GPSInfo' and idx in info:
                    gps = {GPSTAGS.get(k, k): v for k, v in info[idx].items()}
                    try:
                        def dms(v, ref):
                            d = float(v[0]); m = float(v[1]); s = float(v[2])
                            res = d + (m/60) + (s/3600)
                            return -res if ref in ['S', 'W'] else res
                        lat = dms(gps['GPSLatitude'], gps['GPSLatitudeRef'])
                        lon = dms(gps['GPSLongitude'], gps['GPSLongitudeRef'])
                    except: pass

        phash = str(imagehash.phash(img))
        emb = get_ai_model().encode(img).tolist()
        return metadata, lat, lon, emb, phash
    except Exception as e:
        return {"error": str(e)}, None, None, None, None

def get_video_metadata(filepath):
    try:
        parser = createParser(filepath)
        meta_obj = extractMetadata(parser)
        data = meta_obj.exportDictionary() if meta_obj else {}
        flat = {}
        for k, v in data.items():
            if isinstance(v, dict):
                for sk, sv in v.items(): flat[f"{k}_{sk}"] = str(sv)
            else: flat[k] = str(v)
        return flat, None, None, None, None
    except: return {}, None, None, None, None

def get_text_metadata(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(2000)
        return {"size": os.path.getsize(filepath), "sample": content[:200]}, None, None, None, None
    except: return {}, None, None, None, None

def generate_thumbnail(filepath, output_dir, file_type):
    if not os.path.exists(output_dir): os.makedirs(output_dir)
    h = get_file_hash(filepath)
    tp = os.path.join(output_dir, f"{h}.jpg")
    if os.path.exists(tp): return tp
    try:
        if file_type == 'image':
            img = Image.open(filepath)
            img.thumbnail((300, 300))
            img.convert("RGB").save(tp, "JPEG")
            return tp
        elif file_type == 'video':
            cap = cv2.VideoCapture(filepath)
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) // 2)
            ret, frame = cap.read()
            if ret:
                frame = cv2.resize(frame, (300, 300))
                cv2.imwrite(tp, frame)
                return tp
            cap.release()
    except: pass
    return None
