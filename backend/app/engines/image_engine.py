import io
import os
import re
import uuid
from typing import Dict, List, Optional

import cv2
import numpy as np
from PIL import ExifTags, Image, ImageChops, ImageEnhance
from sqlalchemy.orm import Session

from ..config import ARTIFACT_DIR
from ..database import MediaHashRecord


def compute_dhash(image: Image.Image, hash_size: int = 8) -> str:
    """Compute 64-bit difference hash (dHash) as hex string."""
    img = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):016x}"


def compute_phash(image: Image.Image) -> str:
    """Compute 64-bit DCT perceptual hash (pHash) as hex string."""
    img = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32)
    dct = cv2.dct(arr)
    low = dct[:8, :8]
    med = np.median(low.flatten()[1:])
    diff = low > med
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):016x}"


def hamming_distance_hex(h1: str, h2: str) -> int:
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except Exception:
        return 64


def extract_exif(image: Image.Image) -> Dict[str, str]:
    exif_out: Dict[str, str] = {}
    try:
        raw = image.getexif()
        if raw:
            for tag_id, value in raw.items():
                tag = ExifTags.TAGS.get(tag_id, str(tag_id))
                if tag in ("Make", "Model", "Software", "DateTime", "DateTimeOriginal", "Artist", "ImageDescription"):
                    exif_out[tag] = str(value)[:120]
    except Exception:
        pass
    return exif_out


def generate_ela_heatmap(image_path: str, quality: int = 90) -> Dict:
    """Compute Error Level Analysis (ELA) and save a colorized heatmap artifact."""
    img = Image.open(image_path).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    resaved = Image.open(buf).convert("RGB")

    diff = ImageChops.difference(img, resaved)
    diff_arr = np.asarray(diff, dtype=np.float32)
    mean_err = float(np.mean(diff_arr))
    std_err = float(np.std(diff_arr))
    p95_err = float(np.percentile(diff_arr, 95))
    max_err = float(np.max(diff_arr))

    # Block-level variance detects localized splicing/text edits
    h, w, _ = diff_arr.shape
    bh, bw = max(16, h // 12), max(16, w // 12)
    block_means = []
    for y in range(0, h - bh + 1, bh):
        for x in range(0, w - bw + 1, bw):
            block_means.append(float(np.mean(diff_arr[y:y + bh, x:x + bw])))
    block_cv = (float(np.std(block_means)) / max(float(np.mean(block_means)), 0.5)) if block_means else 0.0
    high_anomaly_blocks = sum(1 for bm in block_means if bm > mean_err + 2.4 * max(std_err, 1.0))

    # Colorize heatmap for visual inspection
    gray_diff = np.mean(diff_arr, axis=2)
    norm = np.clip((gray_diff / max(p95_err, 8.0)) * 255.0, 0, 255).astype(np.uint8)
    heat = cv2.applyColorMap(norm, cv2.COLORMAP_INFERNO)
    out_name = f"ela_{uuid.uuid4().hex[:10]}.png"
    out_path = ARTIFACT_DIR / out_name
    cv2.imwrite(str(out_path), heat)

    ela_score = min(100.0, max(0.0, (block_cv * 38.0) + (high_anomaly_blocks * 4.2) + max(0.0, (p95_err - 14.0) * 1.4)))

    return {
        "ela_score": round(ela_score, 1),
        "mean_error": round(mean_err, 2),
        "p95_error": round(p95_err, 2),
        "max_error": round(max_err, 2),
        "block_variation": round(block_cv, 2),
        "anomaly_blocks": int(high_anomaly_blocks),
        "artifact_url": f"/api/artifacts/{out_name}",
    }


def _estimate_visual_scene_tags(image: Image.Image) -> List[str]:
    """Lightweight color/texture heuristic tags for offline image-text cross-modal mismatch checks."""
    arr = np.asarray(image.convert("RGB").resize((128, 128)), dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    tags: List[str] = []

    bright_ratio = float(np.mean((r + g + b) / 3.0 > 225))
    dark_ratio = float(np.mean((r + g + b) / 3.0 < 50))
    blue_dom = float(np.mean((b > r + 18) & (b > g + 8)))
    red_dom = float(np.mean((r > g + 35) & (r > b + 35)))
    green_dom = float(np.mean((g > r + 18) & (g > b + 18)))

    if bright_ratio > 0.52:
        tags.extend(["document", "screenshot", "white_background"])
    if blue_dom > 0.22:
        tags.extend(["water", "sky", "flood"])
    if red_dom > 0.16:
        tags.extend(["fire", "alert", "warning"])
    if green_dom > 0.22:
        tags.extend(["outdoor", "vegetation", "nature"])
    if dark_ratio > 0.45:
        tags.extend(["night", "low_light"])
    return list(dict.fromkeys(tags))


def check_image_text_consistency(caption_text: str, scene_tags: List[str], filename: str = "") -> Dict:
    """Heuristic cross-modal consistency check (explicitly framed as indicator, not neural CLIP)."""
    text = f"{caption_text or ''} {filename or ''}".lower()
    if not text.strip():
        return {"checked": False, "mismatch_score": 0.0, "status": "not_provided", "detail": "No accompanying caption text supplied."}

    conflicts = []
    # Check obvious scenario mismatches (e.g., flood/water vs fire/explosion)
    mentions_fire = bool(re.search(r"\b(fire|wildfire|blaze|explosion|bomb|volcano|అగ్ని|आग)\b", text))
    mentions_flood = bool(re.search(r"\b(flood|tsunami|heavy rain|cyclone|river overflow|వరద|बाढ़)\b", text))
    mentions_quake = bool(re.search(r"\b(earthquake|quake|collapsed building|rubble|భూకంపం|भूकंप)\b", text))

    if mentions_fire and "flood" in scene_tags and "fire" not in scene_tags:
        conflicts.append("Caption describes fire/explosion, but image visual profile is predominantly blue/water-toned.")
    if mentions_flood and "fire" in scene_tags and "flood" not in scene_tags:
        conflicts.append("Caption describes flooding, but image visual profile is predominantly red/orange-toned.")
    if mentions_quake and "document" in scene_tags:
        conflicts.append("Caption describes an earthquake incident, but attached image appears to be a bright document/screenshot graphic.")

    if conflicts:
        return {
            "checked": True,
            "mismatch_score": 72.0,
            "status": "potential_mismatch",
            "detail": " ".join(conflicts),
            "scene_tags": scene_tags,
        }
    return {
        "checked": True,
        "mismatch_score": 16.0,
        "status": "no_obvious_conflict",
        "detail": "No strong color/scene-level contradiction found. Deeper semantic verification requires VLM/CLIP and external evidence.",
        "scene_tags": scene_tags,
    }


def analyze_image(
    image_path: str,
    db: Optional[Session] = None,
    caption_text: str = "",
    filename: str = "",
) -> Dict:
    """Full image forensics: ELA heatmap, EXIF metadata, noise/sharpness, pHash/dHash reuse check, cross-modal hint."""
    pil_img = Image.open(image_path).convert("RGB")
    width, height = pil_img.size
    file_size_kb = round(os.path.getsize(image_path) / 1024.0, 1)

    exif = extract_exif(Image.open(image_path))
    software = exif.get("Software", "")
    editing_tools = ("photoshop", "gimp", "canva", "picsart", "snapseed", "lightroom", "affinity", "pixlr", "figma")
    edited_software_hit = next((t for t in editing_tools if t in software.lower()), None)

    ela = generate_ela_heatmap(image_path)
    phash = compute_phash(pil_img)
    dhash = compute_dhash(pil_img)

    # Blur / sharpness metric (Laplacian variance)
    gray = cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Historical media reuse check against MediaHashRecord DB
    reuse_matches: List[Dict] = []
    if db is not None:
        records = db.query(MediaHashRecord).all()
        for rec in records:
            dist_p = hamming_distance_hex(phash, rec.phash)
            dist_d = hamming_distance_hex(dhash, rec.dhash)
            best_dist = min(dist_p, dist_d)
            if best_dist <= 12:
                similarity = round(max(0.0, (1.0 - best_dist / 64.0)) * 100.0, 1)
                reuse_matches.append({
                    "title": rec.title,
                    "event_date": rec.event_date,
                    "source": rec.source,
                    "context": rec.context,
                    "hamming_distance": best_dist,
                    "similarity_pct": similarity,
                })
        reuse_matches.sort(key=lambda m: m["hamming_distance"])

    scene_tags = _estimate_visual_scene_tags(pil_img)
    cross_modal = check_image_text_consistency(caption_text, scene_tags, filename)

    indicators: List[Dict] = []
    score = ela["ela_score"] * 0.55

    if edited_software_hit:
        score += 28.0
        indicators.append({
            "severity": "high",
            "label": f"Image editing software detected in EXIF ({software})",
            "detail": "EXIF metadata indicates post-processing; editing alone does not prove deception without context.",
        })
    elif not exif:
        score += 8.0
        indicators.append({
            "severity": "low",
            "label": "EXIF metadata stripped or absent",
            "detail": "Social media apps routinely strip EXIF metadata, so absence alone is weak evidence.",
        })

    if ela["ela_score"] >= 55:
        indicators.append({
            "severity": "high",
            "label": "Elevated Error Level Analysis (ELA) inconsistency",
            "detail": f"Detected {ela['anomaly_blocks']} localized compression-anomaly blocks (variation {ela['block_variation']}).",
        })
    elif ela["ela_score"] >= 32:
        indicators.append({
            "severity": "medium",
            "label": "Moderate compression variation detected",
            "detail": "Some regions show different JPEG re-compression levels; inspect ELA heatmap.",
        })

    if reuse_matches:
        score = max(score, 74.0)
        top_m = reuse_matches[0]
        indicators.append({
            "severity": "high",
            "label": "Possible historical media reuse detected",
            "detail": f"Matches archived media '{top_m['title']}' dated {top_m['event_date']} ({top_m['similarity_pct']}% perceptual match).",
        })

    if cross_modal["status"] == "potential_mismatch":
        score = min(100.0, score + 24.0)
        indicators.append({
            "severity": "high",
            "label": "Potential image–caption mismatch",
            "detail": cross_modal["detail"],
        })

    if sharpness < 35:
        indicators.append({
            "severity": "low",
            "label": "Low sharpness / heavy smoothing",
            "detail": f"Laplacian sharpness score is {sharpness:.1f}; heavy compression may obscure forensic traces.",
        })

    return {
        "dimensions": f"{width}×{height}",
        "file_size_kb": file_size_kb,
        "exif": exif,
        "phash": phash,
        "dhash": dhash,
        "sharpness": round(sharpness, 1),
        "ela": ela,
        "reuse_matches": reuse_matches,
        "scene_tags": scene_tags,
        "cross_modal": cross_modal,
        "image_risk_score": round(min(100.0, score), 1),
        "indicators": indicators,
        "artifacts": [ela["artifact_url"]],
    }
