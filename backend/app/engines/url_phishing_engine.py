import math
import re
from collections import Counter
from typing import Dict, List
from urllib.parse import urlparse

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".click", ".loan", ".work", ".zip", ".vip", ".tk", ".ml",
    ".ga", ".cf", ".gq", ".buzz", ".monster", ".shop", ".club", ".icu", ".support",
    ".verify", ".info", ".live", ".online", ".sbs", ".cfd", ".rest",
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "shorturl.at",
    "cutt.ly", "goo.gl", "ow.ly", "tiny.cc", "rebrand.ly",
}

TRUSTED_DOMAINS = {
    "gov.in", "nic.in", "pib.gov.in", "rbi.org.in", "npci.org.in", "sbi.co.in",
    "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "axisbank.com",
    "pay.google.com", "phonepe.com", "paytm.com", "who.int", "reuters.com",
    "apnews.com", "thehindu.com", "altnews.in", "boomlive.in", "factly.in",
    "cybercrime.gov.in", "cert-in.org.in", "google.com", "microsoft.com",
    "uidai.gov.in", "incometax.gov.in",
}

BRAND_TARGETS = [
    ("sbi", "sbi.co.in"),
    ("onlinesbi", "onlinesbi.sbi"),
    ("hdfc", "hdfcbank.com"),
    ("icici", "icicibank.com"),
    ("axisbank", "axisbank.com"),
    ("paytm", "paytm.com"),
    ("phonepe", "phonepe.com"),
    ("gpay", "pay.google.com"),
    ("googlepay", "pay.google.com"),
    ("uidai", "uidai.gov.in"),
    ("aadhaar", "uidai.gov.in"),
    ("incometax", "incometax.gov.in"),
    ("irctc", "irctc.co.in"),
    ("amazon", "amazon.in"),
    ("flipkart", "flipkart.com"),
    ("whatsapp", "whatsapp.com"),
    ("kbc", "sonyliv.com"),
    ("rbi", "rbi.org.in"),
    ("npci", "npci.org.in"),
    ("cybercrime", "cybercrime.gov.in"),
]

PHISHING_PATH_TOKENS = [
    "login", "verify", "kyc", "update", "reward", "claim", "refund", "cashback",
    "unlock", "suspend", "blocked", "otp", "pin", "bank", "secure", "account",
    "prize", "lottery", "gift", "free", "bonus", "pan-update", "electricity",
]

SCAM_MESSAGE_PATTERNS = [
    (r"\bkyc\b.*(expir|update|suspend|block|pending|link)", "Fake KYC suspension lure", 24),
    (r"\b(otp|cvv|upi pin|mpin|atm pin)\b", "Requests sensitive OTP / PIN / CVV credential", 28),
    (r"\b(lottery|lucky draw|won|winner|jackpot|kbc|prize)\b.*(\d|rs|inr|₹|lakh|crore)", "Lottery / prize money scam pattern", 26),
    (r"\b(electricity|power)\b.*(disconnect|cut|unpaid|tonight|bill)", "Fake electricity disconnection threat", 24),
    (r"\b(part[- ]?time|work from home|daily income|telegram task)\b", "Job / task investment scam pattern", 20),
    (r"\b(arrest|cbi|customs|parcel|drugs|fedex|police)\b.*(pay|transfer|verify|fine)", "Digital arrest / impersonation extortion cue", 28),
    (r"\b(cashback|refund|reward points?)\b.*(claim|click|expire|credit)", "Fake cashback / refund claim lure", 22),
    (r"\b(account|sim|card)\b.*(blocked|deactivated|suspended|frozen)", "Account/SIM blocking urgency threat", 22),
    (r"\b(free|diwali|holi|pongal|festiv(?:e|al)|special|government|govt|pm)\b.{0,55}\b(bonus|subsidy|cash|grant|money|voucher|recharge|laptop|iphone)\b", "Fake government / festive free-money or bonus lure", 26),
    (r"\b(bonus|subsidy|reward|benefit|prize)\b.{0,45}\b(every|all)\s+(citizen|user|indian|student|family|person)s?\b", "Mass free-benefit scam targeting every citizen", 24),
    (r"\b(submit|enter|provide|share|fill|upload)\w*\b.{0,50}\b(aadhaar|aadhar|pan\s*card|bank\s*account|mobile\s*number|card\s*details|kyc\s*details)\b", "Requests sensitive Aadhaar / PAN / personal identity details", 28),
    (r"\b(click(?:ing)?|tap|open)\w*\b.{0,30}\b(registration|claim|verify|bonus|apply|reward|kyc|free)?\s*link\b", "Suspicious registration / claim link lure", 18),
    (r"\b(whatsapp|telegram)\b.{0,40}\b(forward|circulating|share|group|groups|contacts)\b", "Viral WhatsApp / Telegram forward pattern", 14),
    (r"(కేవైసీ|ఖాతా బ్లాక్|ఖాతా బంద్)", "Telugu fake KYC / account block lure", 26),
    (r"(ఓటీపీ|పిన్|సీవీవీ)", "Requests sensitive OTP / PIN in Telugu", 28),
    (r"(ఆధార్|పాన్ కార్డ్|బ్యాంక్ వివరాలు|మొబైల్ నంబర్)", "Requests sensitive Aadhaar / personal details in Telugu", 26),
    (r"(లాటరీ|బహుమతి|గెలుచుకున్నారు|లక్షలు|బోనస్)", "Telugu lottery / bonus / prize scam pattern", 28),
    (r"(ఫ్రీ రీఛార్జ్|క్యాష్‌బ్యాక్|ఉచిత)", "Telugu free recharge / cashback lure", 22),
    (r"(వెంటనే|అర్జెంట్|తక్షణమే|క్లిక్ చేయండి)", "Telugu urgency / click lure", 16),
    (r"(केवाईसी|खाता बंद|खाता ब्लॉक)", "Hindi fake KYC / account block lure", 26),
    (r"(ओटीपी|पिन|सीवीवी)", "Requests sensitive OTP / PIN in Hindi", 28),
    (r"(आधार|पैन कार्ड|बैंक विवरण|मोबाइल नंबर)", "Requests sensitive Aadhaar / personal details in Hindi", 26),
    (r"(लॉटरी|इनाम|जीते|बोनस)", "Hindi lottery / bonus / prize scam pattern", 28),
    (r"(बिजली बिल|बिजली कट|लाइन कट)", "Hindi fake electricity disconnection threat", 28),
    (r"(मुफ्त रिचार्ज|फ्री रिचार्ज|कैशबैक)", "Hindi free recharge / cashback lure", 22),
    (r"(तुरंत|अर्जेंट|अभी क्लिक|जल्दी)", "Hindi urgency / click lure", 16),
    (r"\b(immediately|urgent|today only|last chance|within \d+ ?(hr|hour|min|minute)s?)\b", "Artificial time-pressure urgency tactic", 12),
]

DEFENSIVE_ADVISORY_RE = re.compile(
    r"\b(do not|don't|never|avoid)\b.{0,45}\b(share|disclose|enter|give|reveal|submit)\b.{0,35}\b(otp|pin|cvv|aadhaar|pan)\b",
    re.IGNORECASE,
)

URL_EXTRACT_RE = re.compile(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", re.IGNORECASE)
IPV4_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    total = len(s)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def _is_trusted_host(host: str) -> bool:
    host = host.lower().strip(".")
    return any(host == td or host.endswith("." + td) for td in TRUSTED_DOMAINS)


def extract_urls(text: str) -> List[str]:
    if not text:
        return []
    found = URL_EXTRACT_RE.findall(text)
    cleaned = []
    for u in found:
        u = u.rstrip(".,;:!?)")
        if u.lower().startswith("www."):
            u = "http://" + u
        cleaned.append(u)
    return list(dict.fromkeys(cleaned))


def analyze_url(url: str) -> Dict:
    """Analyze a single URL for phishing, typosquatting, redirects, and lexical risk."""
    raw = (url or "").strip()
    if not raw:
        return {"url": "", "risk_score": 0.0, "risk_level": "LOW", "indicators": [], "is_trusted": False}
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        raw = "http://" + raw

    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    path_q = f"{parsed.path or ''} {parsed.query or ''}".lower()

    score = 0.0
    indicators: List[Dict] = []

    if _is_trusted_host(host):
        # Still check for open-redirect style query
        if re.search(r"(redirect|url|next|goto)=https?://", path_q):
            score += 32
            indicators.append({"severity": "medium", "label": "Open-redirect parameter on domain", "detail": parsed.query[:120]})
        return {
            "url": raw,
            "scheme": scheme,
            "host": host,
            "path": parsed.path or "/",
            "is_trusted": score == 0,
            "risk_score": round(min(100.0, score), 1),
            "risk_level": "MEDIUM" if score >= 30 else "LOW",
            "indicators": indicators or [{"severity": "info", "label": "Recognized official / trusted domain", "detail": f"Domain '{host}' matches trusted reference list."}],
            "entropy": round(_shannon_entropy(host), 2),
        }

    # Non-HTTPS
    if scheme != "https":
        score += 14
        indicators.append({"severity": "medium", "label": "Insecure HTTP connection", "detail": "URL does not use HTTPS encryption."})

    # IP address host
    if IPV4_RE.match(host):
        score += 36
        indicators.append({"severity": "high", "label": "Raw IP address host", "detail": f"Uses numeric IP '{host}' instead of a verified domain."})

    # Punycode / homoglyph
    if "xn--" in host:
        score += 34
        indicators.append({"severity": "high", "label": "Punycode / homoglyph domain", "detail": "Internationalized punycode can visually mimic legitimate brands."})

    # '@' userinfo deception
    if "@" in raw.split("?", 1)[0]:
        score += 30
        indicators.append({"severity": "high", "label": "Deceptive '@' character in URL", "detail": "Browser ignores text before '@' to spoof trusted domains."})

    # Suspicious TLD
    matched_tld = next((t for t in SUSPICIOUS_TLDS if host.endswith(t)), None)
    if matched_tld:
        score += 24
        indicators.append({"severity": "high", "label": f"High-risk TLD ({matched_tld})", "detail": "Frequently abused for disposable phishing campaigns."})

    # URL shortener
    if host in URL_SHORTENERS or any(host.endswith("." + s) for s in URL_SHORTENERS):
        score += 22
        indicators.append({"severity": "medium", "label": "URL shortener masks destination", "detail": f"'{host}' hides the true target domain."})

    # Brand impersonation / typosquatting
    compact_host = host.replace("-", "").replace(".", "")
    for brand, legit in BRAND_TARGETS:
        if brand in compact_host and not _is_trusted_host(host):
            score += 32
            indicators.append({
                "severity": "high",
                "label": f"Possible '{brand.upper()}' impersonation",
                "detail": f"Host '{host}' references '{brand}' but is not official '{legit}'.",
            })
            break

    # Subdomain chaining & hyphens
    subdomains = max(0, len(host.split(".")) - 2)
    if subdomains >= 3:
        score += 18
        indicators.append({"severity": "medium", "label": "Excessive subdomain nesting", "detail": f"Contains {subdomains} subdomain levels."})
    if host.count("-") >= 2:
        score += 14
        indicators.append({"severity": "medium", "label": "Multiple hyphens in hostname", "detail": "Common pattern in lookalike phishing domains."})

    # Path keywords
    kw_hits = [k for k in PHISHING_PATH_TOKENS if k in path_q or k in host]
    if kw_hits:
        pts = min(28, len(kw_hits) * 8)
        score += pts
        indicators.append({
            "severity": "medium" if pts < 16 else "high",
            "label": "Phishing / lure keywords in URL",
            "detail": f"Matched terms: {', '.join(kw_hits[:6])}",
        })

    # URL length & entropy
    entropy = _shannon_entropy(host)
    if len(raw) >= 95:
        score += 10
        indicators.append({"severity": "low", "label": "Unusually long URL", "detail": f"Length is {len(raw)} characters."})
    if entropy >= 3.85:
        score += 12
        indicators.append({"severity": "low", "label": "High domain randomness (entropy)", "detail": f"Shannon entropy {entropy:.2f} suggests auto-generated host."})

    score = round(min(100.0, score), 1)
    level = "CRITICAL" if score >= 78 else "HIGH" if score >= 55 else "MEDIUM" if score >= 28 else "LOW"
    return {
        "url": raw,
        "scheme": scheme,
        "host": host,
        "path": parsed.path or "/",
        "is_trusted": False,
        "risk_score": score,
        "risk_level": level,
        "indicators": indicators,
        "entropy": round(entropy, 2),
    }


def analyze_phishing_submission(url: str = "", message_text: str = "", channel: str = "sms") -> Dict:
    """Analyze standalone URL, SMS/WhatsApp scam message, or combined submission."""
    embedded_urls = extract_urls(message_text)
    all_urls = list(dict.fromkeys(([url.strip()] if url and url.strip() else []) + embedded_urls))

    url_reports = [analyze_url(u) for u in all_urls[:6]]
    max_url_score = max((r["risk_score"] for r in url_reports), default=0.0)

    is_defensive = bool(DEFENSIVE_ADVISORY_RE.search(message_text or "")) and not url_reports
    msg_score = 0.0
    msg_indicators: List[Dict] = []
    if message_text and message_text.strip() and not is_defensive:
        for pattern, label, weight in SCAM_MESSAGE_PATTERNS:
            if re.search(pattern, message_text, re.IGNORECASE):
                msg_score += weight
                msg_indicators.append({"severity": "high" if weight >= 22 else "medium", "label": label, "detail": f"Matched inside {channel.upper()} content."})
    elif is_defensive:
        msg_indicators.append({"severity": "info", "label": "Defensive safety advisory detected", "detail": "Message warns users NOT to share OTP/PIN/CVV."})
    msg_score = round(min(100.0, msg_score), 1)

    if url_reports and message_text.strip():
        combined = min(100.0, max(max_url_score, msg_score) * 0.72 + min(max_url_score, msg_score) * 0.35 + (10.0 if max_url_score >= 40 and msg_score >= 25 else 0.0))
    elif url_reports:
        combined = max_url_score
    else:
        combined = msg_score

    combined = round(combined, 1)
    return {
        "combined_score": combined,
        "url_risk_score": round(max_url_score, 1),
        "message_risk_score": msg_score,
        "channel": channel,
        "urls_analyzed": url_reports,
        "message_indicators": msg_indicators,
        "extracted_url_count": len(all_urls),
    }
