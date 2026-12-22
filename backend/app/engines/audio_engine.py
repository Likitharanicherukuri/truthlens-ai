import json
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Dict, List

import numpy as np


def _probe_media_metadata(media_path: str) -> Dict:
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", media_path],
            capture_output=True, text=True, timeout=15,
        )
        if res.returncode == 0 and res.stdout:
            return json.loads(res.stdout)
    except Exception:
        pass
    return {}


def _load_wav_mono(media_path: str) -> tuple:
    """Convert any audio format to 16kHz mono PCM WAV via ffmpeg and return (samples, sample_rate)."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
        res = subprocess.run(
            ["ffmpeg", "-y", "-i", media_path, "-ac", "1", "-ar", "16000", "-f", "wav", tmp.name],
            capture_output=True, timeout=20,
        )
        if res.returncode == 0 and Path(tmp.name).stat().st_size > 44:
            with wave.open(tmp.name, "rb") as wf:
                sr = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
                samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
                return samples, sr
    return np.array([], dtype=np.float32), 16000


def analyze_audio(audio_path: str, filename: str = "") -> Dict:
    """
    Audio signal & metadata forensics for synthetic/cloned voice indicators.
    Clearly labels indicators as acoustic forensic heuristics (baseline before AASIST/RawNet2 neural scoring).
    """
    meta = _probe_media_metadata(audio_path)
    fmt = meta.get("format", {})
    tags = fmt.get("tags", {}) or {}
    duration = float(fmt.get("duration", 0.0) or 0.0)
    bit_rate = int(fmt.get("bit_rate", 0) or 0)
    encoder = str(tags.get("encoder", "") or tags.get("software", "") or tags.get("comment", ""))

    samples, sr = _load_wav_mono(audio_path)
    if len(samples) < 400:
        return {
            "analyzed": False,
            "duration_sec": round(duration, 2),
            "sample_rate": sr,
            "audio_risk_score": 45.0,
            "metrics": {},
            "indicators": [{
                "severity": "medium",
                "label": "Could not decode sufficient audio waveform",
                "detail": "File may be empty, corrupted, or contain no audio stream.",
            }],
        }

    if duration == 0.0:
        duration = len(samples) / float(sr)

    # Frame-level acoustic features (25ms frames)
    win = int(sr * 0.025)
    hop = win
    energies = []
    flatness_vals = []
    zcrs = []
    for i in range(0, len(samples) - win, hop):
        frame = samples[i:i + win]
        rms = float(np.sqrt(np.mean(frame ** 2) + 1e-12))
        energies.append(rms)
        zcr = float(np.mean(np.abs(np.diff(np.sign(frame)))) * 0.5)
        zcrs.append(zcr)
        spec = np.abs(np.fft.rfft(frame * np.hanning(win))) + 1e-10
        geo_mean = float(np.exp(np.mean(np.log(spec))))
        arith_mean = float(np.mean(spec))
        flatness_vals.append(geo_mean / arith_mean)

    e_arr = np.array(energies)
    f_arr = np.array(flatness_vals)
    z_arr = np.array(zcrs)

    silence_ratio = float(np.mean(e_arr < 0.012))
    energy_cv = float(np.std(e_arr) / max(np.mean(e_arr), 1e-5))
    mean_flatness = float(np.mean(f_arr))
    flatness_std = float(np.std(f_arr))
    clipping_ratio = float(np.mean(np.abs(samples) > 0.985))

    # Detect abrupt splice / edit jumps in energy
    energy_jumps = np.abs(np.diff(e_arr))
    splice_events = int(np.sum(energy_jumps > (np.mean(energy_jumps) + 4.5 * max(np.std(energy_jumps), 1e-4))))

    score = 12.0
    indicators: List[Dict] = []

    ai_tts_markers = ("elevenlabs", "openai", "bark", "coqui", "xtts", "murf", "synthes", "tts", "voice clone", "edge-tts")
    if any(m in f"{encoder} {filename}".lower() for m in ai_tts_markers):
        score += 46.0
        indicators.append({
            "severity": "high",
            "label": "Synthetic / TTS metadata signature detected",
            "detail": f"Metadata/filename references AI speech generator ({encoder or filename}).",
        })

    if flatness_std < 0.045 and duration >= 1.5:
        score += 24.0
        indicators.append({
            "severity": "medium",
            "label": "Unusually uniform spectral flatness",
            "detail": f"Spectral flatness variance ({flatness_std:.3f}) is low — can occur with vocoded TTS audio or heavy noise suppression.",
        })

    if energy_cv < 0.25 and duration >= 2.0:
        score += 18.0
        indicators.append({
            "severity": "medium",
            "label": "Flat dynamic range / prosody variance",
            "detail": f"Energy variation coefficient ({energy_cv:.2f}) is lower than typical spontaneous human speech.",
        })

    if splice_events >= 3:
        score += min(24.0, splice_events * 5.0)
        indicators.append({
            "severity": "medium",
            "label": f"{splice_events} abrupt acoustic splice jump(s) detected",
            "detail": "Sudden energy discontinuities may indicate audio cutting or splicing.",
        })

    if clipping_ratio > 0.02:
        score += 10.0
        indicators.append({
            "severity": "low",
            "label": "Audio clipping / distortion present",
            "detail": f"{clipping_ratio * 100:.1f}% of samples clip near maximum amplitude.",
        })

    if silence_ratio < 0.02 and duration >= 4.0:
        score += 12.0
        indicators.append({
            "severity": "low",
            "label": "Minimal natural breathing / pause silence",
            "detail": f"Only {silence_ratio * 100:.1f}% near-silent frames detected.",
        })

    score = round(min(100.0, score), 1)
    if not indicators:
        indicators.append({
            "severity": "info",
            "label": "No strong acoustic manipulation indicators",
            "detail": "Signal variance appears within normal bounds. Acoustic heuristics cannot replace full neural anti-spoofing (AASIST/RawNet2).",
        })

    return {
        "analyzed": True,
        "duration_sec": round(duration, 2),
        "sample_rate": sr,
        "bit_rate_kbps": round(bit_rate / 1000.0, 1) if bit_rate else 0,
        "encoder_tag": encoder or "Not specified",
        "metrics": {
            "silence_ratio": round(silence_ratio, 3),
            "energy_variation": round(energy_cv, 3),
            "spectral_flatness_mean": round(mean_flatness, 3),
            "spectral_flatness_std": round(flatness_std, 3),
            "mean_zcr": round(float(np.mean(z_arr)), 3),
            "splice_events": splice_events,
            "clipping_ratio": round(clipping_ratio, 4),
        },
        "audio_risk_score": score,
        "indicators": indicators,
        "method_note": "Forensic acoustic signal analysis (spectral flatness, prosody energy variance, splice detection, metadata). Extend with AASIST/RawNet2 for neural voice-clone detection.",
    }
