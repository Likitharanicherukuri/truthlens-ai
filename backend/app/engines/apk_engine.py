import hashlib
import re
import zipfile
from typing import Dict, List

from .url_phishing_engine import analyze_url

# Android dangerous / high-risk permissions mapped with risk weights & rationale
PERMISSION_RISKS = {
    "android.permission.BIND_ACCESSIBILITY_SERVICE": (28, "critical", "Can read screen contents, intercept OTPs, and perform taps autonomously (major banking trojan indicator)."),
    "android.permission.RECEIVE_SMS": (20, "high", "Can silently read incoming OTP and bank transaction SMS messages."),
    "android.permission.READ_SMS": (20, "high", "Can read stored SMS history including bank alerts and OTP codes."),
    "android.permission.SEND_SMS": (16, "high", "Can send premium-rate or phishing SMS without explicit user approval."),
    "android.permission.REQUEST_INSTALL_PACKAGES": (20, "high", "Dropper capability: can silently install additional malicious APKs."),
    "android.permission.SYSTEM_ALERT_WINDOW": (16, "high", "Can draw fake overlay windows over banking/UPI apps to steal PINs."),
    "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE": (18, "high", "Can read all notifications including OTPs, WhatsApp, and payment alerts."),
    "android.permission.READ_CALL_LOG": (12, "medium", "Accesses incoming/outgoing call history for targeted social engineering."),
    "android.permission.RECORD_AUDIO": (10, "medium", "Can record microphone audio."),
    "android.permission.CAMERA": (8, "medium", "Can access camera hardware."),
    "android.permission.READ_CONTACTS": (10, "medium", "Can harvest user contacts for worm-like scam spreading."),
    "android.permission.READ_PHONE_STATE": (8, "medium", "Reads device IMEI, phone number, and carrier state."),
    "android.permission.RECEIVE_BOOT_COMPLETED": (6, "low", "Auto-starts automatically whenever the phone reboots."),
    "android.permission.WRITE_EXTERNAL_STORAGE": (5, "low", "Can write files to shared storage."),
    "android.permission.INTERNET": (2, "info", "Standard internet access."),
}

PERM_RE = re.compile(r"android\.permission\.[A-Z0-9_]+")
PKG_RE = re.compile(r'package\s*=\s*"([a-zA-Z0-9._-]+)"')
URL_BYTES_RE = re.compile(rb"https?://[a-zA-Z0-9./?=&_%:-]{6,160}")
IP_BYTES_RE = re.compile(rb"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d{2,5})?\b")


def _extract_printable_strings(data: bytes) -> str:
    """Extract ASCII + UTF-16LE strings (works on both plain XML and binary AXML manifests)."""
    ascii_hits = re.findall(rb"[ -~]{4,120}", data)
    utf16_hits = re.findall(rb"(?:[ -~]\x00){4,120}", data)
    parts = [b.decode("ascii", errors="ignore") for b in ascii_hits]
    parts.extend([b.decode("utf-16le", errors="ignore") for b in utf16_hits])
    return "\n".join(parts)


def analyze_apk(apk_path: str, filename: str = "") -> Dict:
    """
    Perform static security analysis on an uploaded APK archive.
    Inspects ZIP entries, AndroidManifest.xml (plain or binary AXML), META-INF signature files,
    risky permission combinations, and embedded URLs/IPs.
    """
    with open(apk_path, "rb") as f:
        raw_bytes = f.read()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    file_size_kb = round(len(raw_bytes) / 1024.0, 1)

    if not zipfile.is_zipfile(apk_path):
        return {
            "valid_apk": False,
            "filename": filename,
            "sha256": sha256,
            "file_size_kb": file_size_kb,
            "apk_risk_score": 68.0,
            "package_name": "Invalid archive",
            "permissions": [],
            "cert_files": [],
            "embedded_urls": [],
            "indicators": [{
                "severity": "high",
                "label": "File is not a valid APK / ZIP archive",
                "detail": "Uploaded file lacks a valid ZIP structure. It may be corrupted or disguised.",
            }],
        }

    entries: List[str] = []
    manifest_text = ""
    cert_files: List[str] = []
    has_dex = False
    embedded_urls_raw: List[str] = []
    embedded_ips: List[str] = []

    with zipfile.ZipFile(apk_path, "r") as zf:
        entries = zf.namelist()
        for name in entries:
            lower = name.lower()
            if lower.endswith(".dex"):
                has_dex = True
            if lower.startswith("meta-inf/") and lower.endswith((".rsa", ".dsa", ".ec", ".sf", "manifest.mf")):
                cert_files.append(name)

        if "AndroidManifest.xml" in entries:
            m_data = zf.read("AndroidManifest.xml")
            try:
                decoded = m_data.decode("utf-8")
                if "android.permission" in decoded or "<manifest" in decoded:
                    manifest_text = decoded
                else:
                    manifest_text = _extract_printable_strings(m_data)
            except Exception:
                manifest_text = _extract_printable_strings(m_data)

        # Scan small code/config entries for embedded URLs & IPs
        scanned_bytes = 0
        for name in entries:
            if name.lower().endswith((".xml", ".txt", ".json", ".properties", ".dex")) and scanned_bytes < 5_000_000:
                try:
                    info = zf.getinfo(name)
                    if info.file_size <= 2_000_000:
                        data = zf.read(name)
                        scanned_bytes += len(data)
                        for u in URL_BYTES_RE.findall(data):
                            us = u.decode("ascii", errors="ignore")
                            if "schemas.android.com" not in us and "www.w3.org" not in us:
                                embedded_urls_raw.append(us)
                        for ip in IP_BYTES_RE.findall(data):
                            ips = ip.decode("ascii", errors="ignore")
                            if not ips.startswith(("0.", "127.", "255.")):
                                embedded_ips.append(ips)
                except Exception:
                    continue

    # Package name detection
    pkg_match = PKG_RE.search(manifest_text)
    package_name = pkg_match.group(1) if pkg_match else "Not extracted (binary manifest)"

    found_perms = sorted(set(PERM_RE.findall(manifest_text)))
    perm_details: List[Dict] = []
    perm_score = 0.0
    for p in found_perms:
        weight, sev, desc = PERMISSION_RISKS.get(p, (3, "info", "Non-standard or normal permission."))
        perm_score += weight
        perm_details.append({
            "permission": p,
            "short_name": p.split(".")[-1],
            "weight": weight,
            "severity": sev,
            "description": desc,
        })
    perm_details.sort(key=lambda x: x["weight"], reverse=True)

    indicators: List[Dict] = []
    score = min(75.0, perm_score)

    # Check high-risk banking trojan combo
    perm_set = set(found_perms)
    if (
        "android.permission.BIND_ACCESSIBILITY_SERVICE" in perm_set
        and ({"android.permission.READ_SMS", "android.permission.RECEIVE_SMS"} & perm_set)
    ):
        score += 22.0
        indicators.append({
            "severity": "high",
            "label": "High-risk OTP interception combo detected",
            "detail": "Combines Accessibility Service + SMS access — signature pattern of Indian banking/UPI trojan APKs.",
        })

    if "android.permission.REQUEST_INSTALL_PACKAGES" in perm_set and "android.permission.SYSTEM_ALERT_WINDOW" in perm_set:
        score += 14.0
        indicators.append({
            "severity": "high",
            "label": "Dropper + screen overlay combination",
            "detail": "Can install secondary payloads and overlay fake login screens.",
        })

    # Signing certificate check
    has_sig = any(c.lower().endswith((".rsa", ".dsa", ".ec")) for c in cert_files)
    if not has_sig:
        score += 18.0
        indicators.append({
            "severity": "medium",
            "label": "No v1 signing certificate (.RSA/.DSA/.EC) found",
            "detail": "Unsigned or missing legacy META-INF signature (verify v2/v3 APK signature before installing).",
        })

    if "AndroidManifest.xml" not in entries:
        score += 25.0
        indicators.append({
            "severity": "high",
            "label": "Missing AndroidManifest.xml",
            "detail": "Archive does not contain a standard Android manifest.",
        })

    # Impersonation keyword check in filename/package
    lower_id = f"{filename} {package_name}".lower()
    if any(k in lower_id for k in ("kyc", "sbi", "hdfc", "paytm", "phonepe", "gpay", "challan", "reward", "update", "loan")):
        if any(p in perm_set for p in ("android.permission.READ_SMS", "android.permission.RECEIVE_SMS", "android.permission.BIND_ACCESSIBILITY_SERVICE")):
            score += 14.0
            indicators.append({
                "severity": "high",
                "label": "Possible bank/govt impersonation APK",
                "detail": f"Financial/lure naming ('{filename}') paired with sensitive SMS/Accessibility permissions.",
            })

    # URL analysis
    unique_urls = list(dict.fromkeys(embedded_urls_raw))[:8]
    url_reports = [analyze_url(u) for u in unique_urls]
    risky_urls = [u for u in url_reports if u["risk_score"] >= 40]
    if risky_urls:
        score += min(20.0, len(risky_urls) * 10.0)
        indicators.append({
            "severity": "high",
            "label": f"{len(risky_urls)} suspicious embedded URL(s) found",
            "detail": f"Example: {risky_urls[0]['url']}",
        })

    if embedded_ips:
        score += 8.0
        indicators.append({
            "severity": "medium",
            "label": "Hardcoded IP address references found",
            "detail": f"Found IPs: {', '.join(list(dict.fromkeys(embedded_ips))[:4])}",
        })

    score = round(min(100.0, score), 1)
    if not indicators:
        indicators.append({
            "severity": "info",
            "label": "No critical static malware indicators triggered",
            "detail": "Static checks alone do not guarantee an APK is safe. Prefer official app stores.",
        })

    return {
        "valid_apk": "AndroidManifest.xml" in entries,
        "filename": filename,
        "sha256": sha256,
        "file_size_kb": file_size_kb,
        "package_name": package_name,
        "entry_count": len(entries),
        "has_dex": has_dex,
        "has_signature": has_sig,
        "cert_files": cert_files[:6],
        "permissions": perm_details,
        "embedded_urls": url_reports,
        "embedded_ips": list(dict.fromkeys(embedded_ips))[:6],
        "apk_risk_score": score,
        "indicators": indicators,
        "static_analysis_note": (
            "Scope safeguard: This performs static analysis on the uploaded APK archive only. "
            "It does not scan installed device apps or execute dynamic sandbox detonation."
        ),
    }
