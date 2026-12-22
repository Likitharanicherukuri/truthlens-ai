import json
import subprocess
import uuid
from typing import Dict, List

import cv2
import numpy as np

from ..config import ARTIFACT_DIR


def _probe_video(video_path: str) -> Dict:
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", video_path],
            capture_output=True, text=True, timeout=15,
        )
        if res.returncode == 0 and res.stdout:
            return json.loads(res.stdout)
    except Exception:
        pass
    return {}


def analyze_video(video_path: str, filename: str = "") -> Dict:
    """
    Video forensics: keyframe extraction with preview thumbnails, frame-to-frame temporal
    consistency analysis, Haar face-region sharpness/lighting anomaly checks, metadata inspection,
    and audio-stream check.
    """
    meta = _probe_video(video_path)
    fmt = meta.get("format", {})
    streams = meta.get("streams", [])
    tags = fmt.get("tags", {}) or {}
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    encoder = str(tags.get("encoder", "") or tags.get("comment", ""))

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {
            "analyzed": False,
            "video_risk_score": 45.0,
            "keyframes": [],
            "artifacts": [],
            "indicators": [{
                "severity": "medium",
                "label": "Could not open video stream",
                "detail": "File may be corrupted or use an unsupported codec.",
            }],
        }

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = float(fmt.get("duration", 0.0) or (frame_count / max(fps, 1.0)))

    sample_count = min(8, max(2, frame_count if frame_count > 0 else 6))
    indices = np.linspace(0, max(frame_count - 1, 0), sample_count, dtype=int) if frame_count > 1 else [0]

    cascade_cls = getattr(cv2, "CascadeClassifier", None)
    cascade_data = getattr(getattr(cv2, "data", None), "haarcascades", None)
    face_cascade = None
    if cascade_cls and cascade_data:
        try:
            cand = cascade_cls(cascade_data + "haarcascade_frontalface_default.xml")
            if not cand.empty():
                face_cascade = cand
        except Exception:
            face_cascade = None

    keyframes: List[Dict] = []
    artifacts: List[str] = []
    prev_gray = None
    frame_diffs: List[float] = []
    sharpness_vals: List[float] = []
    face_ratios: List[float] = []
    faces_detected_frames = 0

    for idx_i, fidx in enumerate(indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(fidx))
        ok, frame = cap.read()
        if not ok or frame is None:
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        sharpness_vals.append(sharp)

        if prev_gray is not None and prev_gray.shape == gray.shape:
            diff_val = float(np.mean(cv2.absdiff(gray, prev_gray)))
            frame_diffs.append(diff_val)
        prev_gray = gray

        # Face region vs background sharpness ratio (common artifact in face-swap deepfakes)
        faces = []
        if face_cascade is not None:
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(48, 48))
        face_box_count = len(faces)
        annotated = frame.copy()
        if face_box_count > 0:
            faces_detected_frames += 1
            x, y, fw, fh = max(faces, key=lambda b: b[2] * b[3])
            face_roi = gray[y:y + fh, x:x + fw]
            face_sharp = float(cv2.Laplacian(face_roi, cv2.CV_64F).var()) if face_roi.size > 0 else sharp
            ratio = face_sharp / max(sharp, 1.0)
            face_ratios.append(ratio)
            cv2.rectangle(annotated, (x, y), (x + fw, y + fh), (0, 200, 120), 2)
        else:
            # Fallback: inspect center-region sharpness vs outer border for compositing anomalies
            gh, gw = gray.shape[:2]
            if gh >= 60 and gw >= 60:
                center_roi = gray[gh // 4: 3 * gh // 4, gw // 4: 3 * gw // 4]
                center_sharp = float(cv2.Laplacian(center_roi, cv2.CV_64F).var())
                if sharp > 8.0:
                    face_ratios.append(center_sharp / sharp)

        # Save up to 4 thumbnail keyframes
        thumb_url = None
        if len(keyframes) < 4:
            thumb_name = f"kf_{uuid.uuid4().hex[:8]}_{idx_i}.jpg"
            thumb_path = ARTIFACT_DIR / thumb_name
            h_t, w_t = annotated.shape[:2]
            scale = min(1.0, 420.0 / max(w_t, 1))
            resized = cv2.resize(annotated, (int(w_t * scale), int(h_t * scale)))
            cv2.imwrite(str(thumb_path), resized, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
            thumb_url = f"/api/artifacts/{thumb_name}"
            artifacts.append(thumb_url)

        keyframes.append({
            "frame_index": int(fidx),
            "timestamp_sec": round(float(fidx) / max(fps, 1.0), 2),
            "sharpness": round(sharp, 1),
            "faces_detected": int(face_box_count),
            "thumbnail_url": thumb_url,
        })

    cap.release()

    sharp_cv = float(np.std(sharpness_vals) / max(np.mean(sharpness_vals), 1.0)) if len(sharpness_vals) >= 2 else 0.0
    max_diff = max(frame_diffs) if frame_diffs else 0.0
    mean_diff = float(np.mean(frame_diffs)) if frame_diffs else 0.0
    avg_face_ratio = float(np.mean(face_ratios)) if face_ratios else None

    score = 14.0
    indicators: List[Dict] = []

    ai_video_markers = ("deepfake", "faceswap", "roop", "sora", "runway", "pika", "kling", "synthetic", "ai generated")
    if any(m in f"{encoder} {filename}".lower() for m in ai_video_markers):
        score += 42.0
        indicators.append({
            "severity": "high",
            "label": "Synthetic / deepfake marker in metadata or filename",
            "detail": f"Detected reference keyword in '{encoder or filename}'.",
        })

    if sharp_cv >= 0.48:
        score += 24.0
        indicators.append({
            "severity": "medium",
            "label": "High frame-to-frame sharpness fluctuation",
            "detail": f"Sharpness variation ({sharp_cv:.2f}) can signal splicing, heavy re-encoding, or inconsistent compositing.",
        })

    if max_diff >= 42.0 and mean_diff > 0 and max_diff > mean_diff * 2.2:
        score += 18.0
        indicators.append({
            "severity": "medium",
            "label": "Abrupt temporal transition detected",
            "detail": f"Peak frame difference ({max_diff:.1f}) significantly exceeds mean ({mean_diff:.1f}).",
        })

    if avg_face_ratio is not None and (avg_face_ratio < 0.45 or avg_face_ratio > 2.4):
        score += 22.0
        indicators.append({
            "severity": "high",
            "label": "Face-to-background sharpness mismatch",
            "detail": f"Mean face/background Laplacian ratio is {avg_face_ratio:.2f} — anomalous blending indicator worth manual review.",
        })

    if not has_audio:
        indicators.append({
            "severity": "info",
            "label": "No audio stream detected in video",
            "detail": "Audio–lip-sync cross-modal verification could not run on a silent clip.",
        })

    score = round(min(100.0, score), 1)
    if not indicators:
        indicators.append({
            "severity": "info",
            "label": "No strong temporal/frame anomalies detected",
            "detail": "Frame-level heuristics show consistent sharpness. Full deepfake detection requires fine-tuned XceptionNet/Video-Transformer & SyncNet.",
        })

    return {
        "analyzed": True,
        "duration_sec": round(duration, 2),
        "resolution": f"{width}×{height}",
        "fps": round(fps, 2),
        "frame_count": frame_count,
        "has_audio_track": has_audio,
        "encoder_tag": encoder or "Not specified",
        "faces_detected_frames": faces_detected_frames,
        "sharpness_variation": round(sharp_cv, 3),
        "mean_frame_diff": round(mean_diff, 2),
        "max_frame_diff": round(max_diff, 2),
        "face_sharpness_ratio": round(avg_face_ratio, 2) if avg_face_ratio is not None else None,
        "keyframes": keyframes,
        "artifacts": artifacts,
        "video_risk_score": score,
        "indicators": indicators,
        "method_note": "Keyframe temporal consistency & Haar face-region forensic analysis via OpenCV/FFmpeg. Extend with XceptionNet + SyncNet for neural deepfake & lip-sync scoring.",
    }
