import io
import math
import subprocess
import wave
import zipfile
from pathlib import Path
from typing import Dict

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont

from ..config import SAMPLE_DIR


def _get_font(size: int):
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _get_regular_font(size: int):
    candidate = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if Path(candidate).exists():
        return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def generate_all_samples() -> Dict[str, Path]:
    """Generate real downloadable sample artifacts for live evaluation across all modules."""
    paths: Dict[str, Path] = {}

    # 1. Sample Fake PhonePe Payment Screenshot (tampered high-quality amount block + placeholder UTR)
    pay_path = SAMPLE_DIR / "sample_payment_suspicious.jpg"
    if not pay_path.exists():
        img = Image.new("RGB", (720, 1060), (245, 246, 250))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 720, 250], fill=(95, 37, 159))
        d.text((40, 48), "PhonePe", fill=(255, 255, 255), font=_get_font(44))
        d.text((40, 118), "Transaction Successful", fill=(235, 224, 255), font=_get_font(30))
        d.text((40, 168), "22 Dec 2026 at 10:15 AM", fill=(220, 210, 245), font=_get_regular_font(24))

        d.rounded_rectangle([32, 285, 688, 760], radius=18, fill=(255, 255, 255), outline=(224, 226, 235), width=2)
        d.text((64, 322), "Paid to", fill=(100, 110, 128), font=_get_regular_font(24))
        d.text((64, 362), "Sri Sai Electronics Store", fill=(22, 28, 40), font=_get_font(32))
        d.text((64, 406), "srisai.store@ybl", fill=(90, 98, 116), font=_get_regular_font(24))
        d.line([64, 462, 656, 462], fill=(235, 238, 245), width=2)
        d.text((64, 492), "Amount Paid", fill=(100, 110, 128), font=_get_regular_font(24))
        d.text((64, 590), "UTR: 123456000000", fill=(40, 46, 62), font=_get_font(28))
        d.text((64, 646), "Status: Completed (Pending verification)", fill=(28, 128, 72), font=_get_regular_font(23))
        d.text((64, 696), "Debited from XXXXXX4821", fill=(100, 110, 128), font=_get_regular_font(22))

        # Compress background heavily first, then splice edited amount region sharply to trigger real ELA!
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=32)
        buf.seek(0)
        reloaded = Image.open(buf).convert("RGB")
        d2 = ImageDraw.Draw(reloaded)
        d2.rectangle([60, 526, 360, 582], fill=(255, 255, 255))
        d2.text((64, 528), "Rs. 45,000.00", fill=(15, 22, 36), font=_get_font(40))
        reloaded.save(pay_path, format="JPEG", quality=98)
    paths["payment_suspicious"] = pay_path

    # 2. Sample Suspicious Refund UPI QR
    qr_scam_path = SAMPLE_DIR / "sample_qr_refund_scam.png"
    if not qr_scam_path.exists():
        payload = "upi://pay?pa=instant.refund-helpdesk@fastpay&pn=Instant%20Cashback%20Refund&am=14999&cu=INR&tn=Scan%20to%20receive%20refund"
        qr = qrcode.make(payload)
        qr.save(qr_scam_path)
    paths["qr_scam"] = qr_scam_path

    # 3. Sample Safe Merchant UPI QR
    qr_safe_path = SAMPLE_DIR / "sample_qr_safe_merchant.png"
    if not qr_safe_path.exists():
        payload = "upi://pay?pa=campusbookshop@oksbi&pn=Vignan%20Campus%20Bookshop&cu=INR&mc=5942&tn=Textbook%20Payment"
        qr = qrcode.make(payload)
        qr.save(qr_safe_path)
    paths["qr_safe"] = qr_safe_path

    # 4. Sample Suspicious Phishing URL QR
    qr_url_path = SAMPLE_DIR / "sample_qr_phishing_url.png"
    if not qr_url_path.exists():
        qr = qrcode.make("http://sbi-kyc-verify-account.xyz/login?update=pan&ref=urgent")
        qr.save(qr_url_path)
    paths["qr_phishing_url"] = qr_url_path

    # 5. Sample Suspicious Banking Trojan APK (static manifest with high-risk permissions & embedded C2 URL)
    apk_bad_path = SAMPLE_DIR / "sample_sbi_kyc_update.apk"
    if not apk_bad_path.exists():
        manifest = """<?xml version="1.0" encoding="utf-8"?>
<manifest package="com.urgent.sbi.kyc.reward.updater" versionCode="12">
    <uses-permission android:name="android.permission.BIND_ACCESSIBILITY_SERVICE" />
    <uses-permission android:name="android.permission.READ_SMS" />
    <uses-permission android:name="android.permission.RECEIVE_SMS" />
    <uses-permission android:name="android.permission.SEND_SMS" />
    <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.READ_CONTACTS" />
    <uses-permission android:name="android.permission.INTERNET" />
    <application android:label="SBI KYC Update" />
</manifest>
"""
        cfg = "endpoint=http://sbi-otp-collector.xyz/api/collect\nbackup=http://198.51.100.42:8080/gate\n"
        with zipfile.ZipFile(apk_bad_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("AndroidManifest.xml", manifest)
            zf.writestr("classes.dex", b"dex\n035\x00demo_static_sample_only_non_executable_http://198.51.100.42:8080/drop")
            zf.writestr("res/values/config.properties", cfg)
    paths["apk_suspicious"] = apk_bad_path

    # 6. Sample Benign Utility APK (signed placeholder, normal permissions only)
    apk_ok_path = SAMPLE_DIR / "sample_campus_timetable.apk"
    if not apk_ok_path.exists():
        manifest = """<?xml version="1.0" encoding="utf-8"?>
<manifest package="in.edu.vignan.timetable" versionCode="3">
    <uses-permission android:name="android.permission.INTERNET" />
    <application android:label="Campus Timetable" />
</manifest>
"""
        with zipfile.ZipFile(apk_ok_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("AndroidManifest.xml", manifest)
            zf.writestr("classes.dex", b"dex\n035\x00benign_demo_sample")
            zf.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
            zf.writestr("META-INF/CERT.SF", "Signature-Version: 1.0\n")
            zf.writestr("META-INF/CERT.RSA", b"DEMO_SIGNATURE_PLACEHOLDER_NOT_PROD_KEY")
    paths["apk_benign"] = apk_ok_path

    # 7. Sample Archived Flood Image (also registered in MediaHashRecord for old-media reuse detection!)
    flood_path = SAMPLE_DIR / "sample_flood_2022_archive.jpg"
    if not flood_path.exists():
        w, h = 640, 420
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        for y in range(h):
            if y < 190:
                arr[y, :] = [180 - y // 3, 200 - y // 4, 232]  # overcast sky
            else:
                wave_shift = int(12 * math.sin(y / 14.0))
                arr[y, :] = [48 + wave_shift, 95 + wave_shift // 2, 168 + (y - 190) // 6]  # flood water
        img = Image.fromarray(arr)
        d = ImageDraw.Draw(img)
        d.rectangle([70, 145, 220, 210], fill=(120, 108, 98))
        d.rectangle([280, 128, 430, 212], fill=(95, 92, 88))
        d.rectangle([470, 152, 585, 205], fill=(138, 122, 105))
        d.rectangle([0, 360, w, h], fill=(22, 42, 76))
        d.text((22, 376), "ARCHIVE PHOTO - COASTAL FLOODING (AUG 2022)", fill=(235, 245, 255), font=_get_font(19))
        img.save(flood_path, format="JPEG", quality=88)
    paths["flood_archive"] = flood_path

    # 8. Sample Audio WAV (synthesized tone-modulated waveform for forensic demo)
    wav_path = SAMPLE_DIR / "sample_audio_clip.wav"
    if not wav_path.exists():
        sr = 16000
        dur = 3.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        sig = 0.25 * np.sin(2 * np.pi * 220 * t) + 0.12 * np.sin(2 * np.pi * 440 * t)
        sig = sig * (0.65 + 0.35 * np.sin(2 * np.pi * 2.5 * t))
        pcm = np.clip(sig * 32767, -32768, 32767).astype(np.int16)
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())
    paths["audio_clip"] = wav_path

    # 9. Sample Short Test Video MP4 (generated with OpenCV so real keyframe & temporal engine runs)
    vid_path = SAMPLE_DIR / "sample_news_clip.mp4"
    if not vid_path.exists():
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        vw = cv2.VideoWriter(str(vid_path), fourcc, 12.0, (480, 270))
        for i in range(36):
            frame = np.full((270, 480, 3), (38, 60, 108), dtype=np.uint8)
            cv2.rectangle(frame, (0, 210), (480, 270), (20, 32, 62), -1)
            cv2.circle(frame, (90 + i * 8, 120), 28, (215, 230, 250), -1)
            cv2.putText(frame, f"TRUTHLENS DEMO CLIP  F{i+1:02d}", (24, 246), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)
            vw.write(frame)
        vw.release()
    paths["video_clip"] = vid_path

    return paths
