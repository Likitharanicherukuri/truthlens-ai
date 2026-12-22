import re
from typing import Dict, List

import cv2
import numpy as np
from PIL import Image

from .image_engine import analyze_image

try:
    import pytesseract
    HAS_TESSERACT = True
except Exception:
    HAS_TESSERACT = False

AMOUNT_RE = re.compile(r"(?:₹|rs\.?|inr)\s*([0-9][0-9,]*(?:\.\d{1,2})?)", re.IGNORECASE)
UPI_ID_RE = re.compile(r"\b([a-zA-Z0-9._-]{2,64}@[a-zA-Z]{2,32})\b")
UTR_RE = re.compile(r"(?:utr|ref(?:erence)?(?:\s*no|\s*id)?|txn(?:\s*id)?|upi\s*transaction\s*id)[:\s#-]*([A-Z0-9]{10,24})", re.IGNORECASE)
TWELVE_DIGIT_UTR_RE = re.compile(r"\b(\d{12})\b")
DATE_RE = re.compile(r"\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+20\d{2}|\d{1,2}[/-]\d{1,2}[/-]20\d{2}|20\d{2}-\d{2}-\d{2})\b", re.IGNORECASE)


def _extract_ocr_text(image_path: str) -> str:
    if not HAS_TESSERACT:
        return ""
    try:
        img = cv2.imread(image_path)
        if img is None:
            return ""
        # Upscale small screenshots for sharper OCR
        h, w = img.shape[:2]
        if w < 900:
            scale = 900 / max(w, 1)
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        text = pytesseract.image_to_string(gray, lang="eng")
        return text.strip()
    except Exception:
        return ""


def _detect_app_brand(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("phonepe", "powered by yes bank", "utr")):
        return "PhonePe"
    if any(k in t for k in ("google pay", "gpay", "paid to", "upi transaction id")):
        return "Google Pay"
    if any(k in t for k in ("paytm", "paid successfully", "paytm upi")):
        return "Paytm"
    if "bhim" in t:
        return "BHIM UPI"
    return "Unknown / Generic"


def analyze_payment_screenshot(image_path: str, filename: str = "") -> Dict:
    """
    Analyze UPI payment screenshots (GPay / PhonePe / Paytm) using Tesseract OCR +
    field validation + ELA tampering forensics.
    Never claims bank credit is verified.
    """
    ocr_text = _extract_ocr_text(image_path)
    img_forensics = analyze_image(image_path, db=None, caption_text=ocr_text, filename=filename)

    app_name = _detect_app_brand(ocr_text)
    amounts = AMOUNT_RE.findall(ocr_text)
    # Fallback plain decimal currency pattern near "paid"
    if not amounts:
        m_plain = re.search(r"(?:paid|sent|amount|total)[^\d]{0,12}([0-9][0-9,]*(?:\.\d{2})?)", ocr_text, re.IGNORECASE)
        if m_plain:
            amounts = [m_plain.group(1)]

    upi_ids = list(dict.fromkeys(UPI_ID_RE.findall(ocr_text)))
    utr_matches = UTR_RE.findall(ocr_text)
    utr_12 = TWELVE_DIGIT_UTR_RE.findall(ocr_text)
    ref_id = utr_matches[0] if utr_matches else (utr_12[0] if utr_12 else "")
    dates = DATE_RE.findall(ocr_text)

    status_match = re.search(r"\b(completed|success(?:ful)?|paid|pending|failed|processing)\b", ocr_text, re.IGNORECASE)
    txn_status = status_match.group(1).title() if status_match else "Not detected"

    indicators: List[Dict] = []
    score = img_forensics["ela"]["ela_score"] * 0.55

    # Check editing software
    sw = img_forensics["exif"].get("Software", "")
    if any(t in sw.lower() for t in ("photoshop", "canva", "gimp", "picsart", "snapseed", "figma", "pixlr")):
        score += 36.0
        indicators.append({
            "severity": "high",
            "label": f"Editing software metadata found ({sw})",
            "detail": "Screenshot appears saved/exported from an image editor — strong tampering risk.",
        })

    # Missing essential transaction fields
    missing = []
    if not amounts:
        missing.append("Transaction Amount")
    if not ref_id:
        missing.append("12-digit UTR / UPI Reference ID")
    if not dates:
        missing.append("Transaction Date")
    if not upi_ids:
        missing.append("UPI ID (VPA)")

    if len(missing) >= 3:
        score += 32.0
        indicators.append({
            "severity": "high",
            "label": "Multiple core UPI fields missing",
            "detail": f"Could not extract: {', '.join(missing)}. Screenshot may be cropped, low-res, or fabricated.",
        })
    elif missing:
        score += len(missing) * 8.0
        indicators.append({
            "severity": "medium",
            "label": "Incomplete transaction details",
            "detail": f"Missing fields: {', '.join(missing)}. Verify directly in your bank app.",
        })

    # Check suspicious UTR format (real IMPS/UPI UTRs are typically 12 digits)
    if ref_id and re.match(r"^(0{6,}|123456|999999|111111|000000)", ref_id):
        score += 30.0
        indicators.append({
            "severity": "high",
            "label": "Placeholder / synthetic-looking UTR reference",
            "detail": f"Extracted reference '{ref_id}' matches known placeholder digit patterns.",
        })

    # ELA anomaly
    if img_forensics["ela"]["ela_score"] >= 45:
        indicators.append({
            "severity": "high",
            "label": "Possible digital alteration on screenshot (ELA)",
            "detail": f"Detected {img_forensics['ela']['anomaly_blocks']} localized compression-anomaly blocks (amount/status regions should be inspected closely).",
        })

    # Low OCR text count check
    if len(ocr_text) < 25:
        score += 14.0
        indicators.append({
            "severity": "medium",
            "label": "Very little readable text extracted",
            "detail": "OCR could not reliably read transaction text. Upload an uncropped screenshot.",
        })

    # Check status contradiction ("completed" + "failed/pending")
    if re.search(r"\b(completed|success)\b", ocr_text, re.I) and re.search(r"\b(failed|pending|declined)\b", ocr_text, re.I):
        score += 38.0
        indicators.append({
            "severity": "high",
            "label": "Conflicting payment status words detected",
            "detail": "Both success and failure/pending terms appear in the same screenshot.",
        })

    score = round(min(100.0, score), 1)
    return {
        "detected_app": app_name,
        "extracted_fields": {
            "amount": f"₹{amounts[0]}" if amounts else "Not found",
            "upi_ids": upi_ids[:4],
            "reference_id": ref_id or "Not found",
            "date": dates[0] if dates else "Not found",
            "status": txn_status,
        },
        "ocr_preview": ocr_text[:900],
        "ocr_engine": "Tesseract OCR (eng)" if HAS_TESSERACT else "Unavailable",
        "ela": img_forensics["ela"],
        "exif": img_forensics["exif"],
        "dimensions": img_forensics["dimensions"],
        "payment_risk_score": score,
        "indicators": indicators,
        "artifacts": img_forensics["artifacts"],
        "credit_verification_note": (
            "IMPORTANT SAFEGUARD: Screenshot forensics can only flag editing or inconsistency indicators. "
            "It CANNOT independently confirm whether money was credited to your bank account. Always verify "
            "inside your official bank/UPI app or authorized merchant settlement dashboard."
        ),
    }
