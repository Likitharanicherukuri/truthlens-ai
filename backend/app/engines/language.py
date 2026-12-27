import re
from typing import Dict, List, Tuple

TELUGU_RANGE = re.compile(r"[\u0C00-\u0C7F]")
DEVANAGARI_RANGE = re.compile(r"[\u0900-\u097F]")

# Common romanized Telugu / Hindi tokens (Tenglish / Hinglish)
TENGLISH_MARKERS = {
    "meeru", "cheyandi", "chepandi", "undi", "ledu", "vundi", "kadu", "kaadu",
    "nijayama", "nizam", "abaddham", "dabbulu", "pampandi", "tvaraga", "ipude",
    "prabhutvam", "uchitam", "vidyarthulu", "manam", "meeku", "ee", "oka",
    "chudandi", "pampinchandi", "kotteyandi", "nammakandi", "mosam", "fake",
}

HINGLISH_MARKERS = {
    "aapka", "aapko", "jaldi", "turant", "paise", "bhejo", "sarkar", "muft",
    "karo", "nahi", "khabar", "sach", "jhooth", "bhai", "doston", "share",
    "band", "hojayega", "khata", "namaste", "kripya", "bhejdo", "dhokha",
}

SENSATIONAL_WORDS = {
    "en": [
        "breaking", "shocking", "urgent", "immediately", "exposed", "banned",
        "secret", "miracle", "100% free", "forwarded many times", "share fast",
        "alert", "warning", "conspiracy", "viral", "guaranteed", "limited time",
        "act now", "last chance", "don't ignore", "before it gets deleted",
        "unbelievable", "secretly", "free money", "lottery", "winner", "jackpot",
        "arrested", "died", "collapse", "disaster", "emergency",
    ],
    "te": [
        "బ్రేకింగ్", "షాకింగ్", "అర్జెంట్", "తక్షణమే", "ఉచితం", "వెంటనే",
        "షేర్ చేయండి", "వైరల్", "హెచ్చరిక", "రహస్యం", "నిషేధం", "మోసం",
        "లాటరీ", "బహుమతి", "భూకంపం", "వరద", "ఉచితంగా", "అందరికీ",
        "తప్పక", "డిలీట్ అవుతుంది", "గెలుచుకున్నారు", "ఖాతా బ్లాక్",
    ],
    "hi": [
        "ब्रेकिंग", "चौंकाने", "तुरंत", "मुफ्त", "फ्री", "शेयर करें", "वायरल",
        "चेतावनी", "अर्जेंट", "रहस्य", "प्रतिबंध", "बंद", "लॉटरी", "इनाम",
        "जीते", "खाता ब्लॉक", "जल्दी", "आखिरी मौका", "डिलीट", "असली सच",
    ],
}

MANIPULATION_PHRASES = [
    r"\bshare (with|to) \d+\s*(friends|groups|contacts)\b",
    r"\bforward (this|immediately|to all)\b",
    r"\bwithin \d+\s*(hours?|minutes?|mins?)\b",
    r"\baccount (will be )?(blocked|suspended|closed|deactivated)\b",
    r"\bclick (the )?link (below|now|immediately)\b",
    r"\bverify (your )?(kyc|pan|aadhaar|bank|upi|account)\b",
    r"\b(otp|pin|cvv)\b",
    r"\bfree (laptop|iphone|recharge|money|scheme|subsidy)\b",
    r"\b100%\s*(real|true|confirmed|guaranteed|genuine)\b",
    r"\bmedia (won't|will not) show\b",
]


def detect_language(text: str) -> Tuple[str, str, Dict[str, float]]:
    """Return (code, label, script_ratios) for English / Telugu / Hindi."""
    if not text or not text.strip():
        return "en", "English", {"en": 1.0, "te": 0.0, "hi": 0.0}

    total_alpha = sum(1 for c in text if c.isalpha() or TELUGU_RANGE.match(c) or DEVANAGARI_RANGE.match(c))
    te_count = len(TELUGU_RANGE.findall(text))
    hi_count = len(DEVANAGARI_RANGE.findall(text))
    denom = max(total_alpha, 1)

    te_ratio = te_count / denom
    hi_ratio = hi_count / denom
    en_ratio = max(0.0, 1.0 - te_ratio - hi_ratio)

    if te_ratio >= 0.12:
        return "te", "Telugu (తెలుగు)", {"en": round(en_ratio, 3), "te": round(te_ratio, 3), "hi": round(hi_ratio, 3)}
    if hi_ratio >= 0.12:
        return "hi", "Hindi (हिन्दी)", {"en": round(en_ratio, 3), "te": round(te_ratio, 3), "hi": round(hi_ratio, 3)}

    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if len(words & TENGLISH_MARKERS) >= 2:
        return "te", "Telugu / Tenglish", {"en": round(en_ratio, 3), "te": round(te_ratio, 3), "hi": round(hi_ratio, 3)}
    if len(words & HINGLISH_MARKERS) >= 2:
        return "hi", "Hindi / Hinglish", {"en": round(en_ratio, 3), "te": round(te_ratio, 3), "hi": round(hi_ratio, 3)}

    return "en", "English", {"en": round(en_ratio, 3), "te": round(te_ratio, 3), "hi": round(hi_ratio, 3)}


def analyze_sentiment_manipulation(text: str, lang: str = "en") -> Dict:
    """FSDUF-inspired sentiment manipulation & urgency cue analyzer."""
    lower = text.lower()
    hits: List[str] = []

    for code in ("en", "te", "hi"):
        for kw in SENSATIONAL_WORDS[code]:
            if kw.lower() in lower:
                hits.append(kw)

    advisory_negation = bool(re.search(r"\b(never|do not|don't|avoid|warn(?:s|ed|ing)?|remind(?:s|ed|ing)?|should not|must not)\b.{0,45}\b(share|enter|send|disclose|give|scan)\b", lower))
    pattern_hits = []
    for pat in MANIPULATION_PHRASES:
        m = re.search(pat, lower, re.IGNORECASE)
        if m:
            matched_text = m.group(0)
            if advisory_negation and re.search(r"(otp|pin|cvv|kyc|aadhaar|upi|bank)", matched_text, re.I):
                continue
            pattern_hits.append(matched_text)

    exclamations = text.count("!")
    question_bursts = text.count("?")
    letters = [c for c in text if "A" <= c <= "Z" or "a" <= c <= "z"]
    upper_ratio = (sum(1 for c in letters if c.isupper()) / len(letters)) if len(letters) >= 12 else 0.0

    raw_score = (
        len(hits) * 11.5
        + len(pattern_hits) * 15.0
        + min(exclamations, 6) * 4.5
        + min(question_bursts, 4) * 2.5
        + (16.0 if upper_ratio > 0.45 else 7.0 if upper_ratio > 0.25 else 0.0)
    )
    score = round(min(100.0, raw_score), 1)

    return {
        "sentiment_manipulation_score": score,
        "sensational_terms": list(dict.fromkeys(hits))[:10],
        "urgency_patterns": list(dict.fromkeys(pattern_hits))[:8],
        "exclamation_count": exclamations,
        "uppercase_ratio": round(upper_ratio, 3),
        "dominant_tone": (
            "Highly Alarmist / Manipulative" if score >= 60
            else "Emotionally Charged" if score >= 30
            else "Neutral / Informational"
        ),
    }
