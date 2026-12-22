import re
from typing import Dict, List
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np
from PIL import Image

from .url_phishing_engine import analyze_url

try:
    from pyzbar.pyzbar import decode as zbar_decode
    HAS_PYZBAR = True
except Exception:
    HAS_PYZBAR = False

UPI_VPA_RE = re.compile(r"^[a-zA-Z0-9._-]{2,256}@[a-zA-Z][a-zA-Z0-9.-]{1,64}$")
KNOWN_PSP_HANDLES = {
    "okhdfcbank", "okicici", "okaxis", "oksbi", "ybl", "ibl", "axl",
    "paytm", "upi", "apl", "waaxis", "wahdfcbank", "wasbi", "waicici",
    "airtel", "freecharge", "ikwik", "kotak", "barodampay", "sbi", "postbank",
}
SUSPICIOUS_PAYEE_TERMS = {
    "refund", "cashback", "lottery", "reward", "verify", "kyc", "claim",
    "prize", "support", "helpdesk", "customercare", "urgent", "free",
}


def decode_qr_from_image(image_path: str) -> List[str]:
    """Decode QR code payloads using pyzbar first, with OpenCV QRCodeDetector fallback."""
    payloads: List[str] = []
    try:
        pil_img = Image.open(image_path).convert("RGB")
        if HAS_PYZBAR:
            for obj in zbar_decode(pil_img):
                data = obj.data.decode("utf-8", errors="ignore").strip()
                if data:
                    payloads.append(data)
    except Exception:
        pass

    if not payloads:
        try:
            cv_img = cv2.imread(image_path)
            if cv_img is not None:
                detector = cv2.QRCodeDetector()
                val, _, _ = detector.detectAndDecode(cv_img)
                if val and val.strip():
                    payloads.append(val.strip())
                else:
                    ok, decoded_info, _, _ = detector.detectAndDecodeMulti(cv_img)
                    if ok and decoded_info:
                        payloads.extend([d.strip() for d in decoded_info if d and d.strip()])
                    # Retry with grayscale adaptive threshold
                    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
                    th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 7)
                    val2, _, _ = detector.detectAndDecode(th)
                    if val2 and val2.strip():
                        payloads.append(val2.strip())
        except Exception:
            pass

    return list(dict.fromkeys(payloads))


def analyze_qr_payload(payload: str, expected_merchant: str = "") -> Dict:
    """Parse and assess security risk of a decoded QR payload (UPI intent, URL, or raw text)."""
    raw = (payload or "").strip()
    if not raw:
        return {
            "detected": False,
            "payload_type": "none",
            "payload": "",
            "risk_score": 0.0,
            "indicators": [{"severity": "info", "label": "No QR code detected", "detail": "Try a clearer, well-lit QR image."}],
            "parsed": {},
        }

    indicators: List[Dict] = []
    score = 0.0

    # UPI Payment Intent
    if raw.lower().startswith("upi://pay"):
        parsed_url = urlparse(raw)
        params = {k.lower(): v[0] for k, v in parse_qs(parsed_url.query).items() if v}
        pa = params.get("pa", "")
        pn = params.get("pn", "")
        am = params.get("am", "")
        cu = params.get("cu", "INR")
        tn = params.get("tn", "")
        mc = params.get("mc", "")

        if not pa or not UPI_VPA_RE.match(pa):
            score += 42
            indicators.append({"severity": "high", "label": "Malformed UPI VPA", "detail": f"Payee address '{pa or 'missing'}' is invalid."})
        else:
            handle = pa.split("@", 1)[1].lower()
            if handle not in KNOWN_PSP_HANDLES:
                score += 18
                indicators.append({"severity": "medium", "label": "Uncommon UPI PSP handle", "detail": f"Handle '@{handle}' is not in the common Indian PSP registry — verify carefully."})

        # Merchant mismatch check
        if expected_merchant and expected_merchant.strip():
            exp_clean = re.sub(r"[^a-z0-9]", "", expected_merchant.lower())
            pn_clean = re.sub(r"[^a-z0-9]", "", pn.lower())
            pa_clean = re.sub(r"[^a-z0-9]", "", pa.split("@")[0].lower())
            if exp_clean and (exp_clean not in pn_clean and pn_clean not in exp_clean and exp_clean not in pa_clean):
                score += 45
                indicators.append({
                    "severity": "high",
                    "label": "Merchant identity mismatch",
                    "detail": f"Expected '{expected_merchant}', but QR pays '{pn or pa}'. Possible QR sticker swap attack.",
                })
            else:
                indicators.append({"severity": "info", "label": "Merchant name matches expectation", "detail": f"Payee '{pn or pa}' aligns with '{expected_merchant}'."})

        # Suspicious refund/cashback lure in note or name
        blob = f"{pa} {pn} {tn}".lower()
        lure_hits = [t for t in SUSPICIOUS_PAYEE_TERMS if t in blob]
        if lure_hits:
            score += min(32, len(lure_hits) * 16)
            indicators.append({
                "severity": "high",
                "label": "Suspicious refund/lure terms in UPI QR",
                "detail": f"Scanning a QR code sends money — it NEVER receives refunds/cashback. Terms: {', '.join(lure_hits)}",
            })

        # Pre-filled high amount
        if am:
            try:
                amt_val = float(am)
                if amt_val >= 10000:
                    score += 24
                    indicators.append({"severity": "medium", "label": f"High pre-filled payment amount ({cu} {amt_val:,.2f})", "detail": "Verify the amount before authorizing UPI PIN."})
                else:
                    indicators.append({"severity": "info", "label": f"Pre-filled amount: {cu} {amt_val:,.2f}", "detail": "Confirm before entering your UPI PIN."})
            except ValueError:
                score += 20
                indicators.append({"severity": "medium", "label": "Malformed amount parameter", "detail": f"Invalid amount field '{am}'."})

        if not mc:
            score += 8
            indicators.append({"severity": "low", "label": "Personal / unverified merchant category", "detail": "No merchant category code (mc) present; may be an individual account."})

        score = round(min(100.0, score), 1)
        return {
            "detected": True,
            "payload_type": "upi_payment",
            "payload": raw,
            "risk_score": score,
            "parsed": {
                "payee_vpa": pa,
                "payee_name": pn or "(not provided)",
                "amount": am or "(user entered)",
                "currency": cu,
                "note": tn or "(none)",
                "merchant_code": mc or "(none)",
            },
            "indicators": indicators,
            "url_analysis": None,
        }

    # URL QR Code
    if re.match(r"^(https?://|www\.)", raw, re.IGNORECASE):
        url_report = analyze_url(raw)
        return {
            "detected": True,
            "payload_type": "url",
            "payload": raw,
            "risk_score": url_report["risk_score"],
            "parsed": {
                "host": url_report["host"],
                "scheme": url_report["scheme"],
                "path": url_report["path"],
                "is_trusted": url_report["is_trusted"],
            },
            "indicators": url_report["indicators"],
            "url_analysis": url_report,
        }

    # Generic / command / smsto / tel QR
    if raw.lower().startswith(("smsto:", "sms:", "tel:", "wifi:", "javascript:", "data:")):
        is_exec = raw.lower().startswith(("javascript:", "data:"))
        score = 88.0 if is_exec else 38.0
        indicators.append({
            "severity": "high" if is_exec else "medium",
            "label": "Potentially risky QR action scheme",
            "detail": f"QR triggers '{raw.split(':', 1)[0]}:' action directly.",
        })
        return {
            "detected": True,
            "payload_type": "action_uri",
            "payload": raw,
            "risk_score": score,
            "parsed": {"scheme": raw.split(":", 1)[0]},
            "indicators": indicators,
            "url_analysis": None,
        }

    return {
        "detected": True,
        "payload_type": "text",
        "payload": raw,
        "risk_score": 12.0,
        "parsed": {"length": len(raw)},
        "indicators": [{"severity": "info", "label": "Plain text QR payload", "detail": "No executable URL or UPI payment intent detected."}],
        "url_analysis": None,
    }
