from typing import Dict, List


def risk_level_from_score(score: float) -> str:
    if score >= 76:
        return "CRITICAL"
    if score >= 56:
        return "HIGH"
    if score >= 32:
        return "MEDIUM"
    return "LOW"


def fuse_risk_assessment(
    module: str,
    module_scores: Dict[str, float],
    evidence_state: str = "not_applicable",  # supported | contradicted | conflicting | insufficient | not_applicable
    evidence_strength: float = 0.0,
    has_high_confidence_manipulation: bool = False,
    has_explicit_policy_threat: bool = False,
    extra_findings: List[Dict] = None,
    language: str = "en",
) -> Dict:
    """
    Calibrated Risk Fusion & Uncertainty-Aware Pre-Publication Decision Engine.
    Never naively averages incompatible module scores. Applies FSDUF-inspired
    uncertainty gating so insufficient or conflicting evidence routes to HOLD
    rather than falsely declaring content Fake/Block.
    """
    # When RAG has no relevant match ("insufficient"), do not let the neutral 50.0 prior drag calm everyday news into HOLD
    scoring_map = dict(module_scores)
    if evidence_state == "insufficient" and len(scoring_map) >= 2 and "rag_evidence" in scoring_map:
        scoring_map.pop("rag_evidence", None)
    valid_scores = [float(v) for v in scoring_map.values() if v is not None]
    if not valid_scores:
        overall = 0.0
    elif len(valid_scores) == 1:
        overall = valid_scores[0]
    else:
        # Calibrated max-anchored weighted fusion (a strong threat signal isn't diluted by benign channels)
        sorted_desc = sorted(valid_scores, reverse=True)
        peak = sorted_desc[0]
        rest_avg = sum(sorted_desc[1:]) / len(sorted_desc[1:])
        overall = min(100.0, peak * 0.68 + rest_avg * 0.32)

    # Adjust gently using RAG evidence strength
    if evidence_state == "contradicted":
        overall = max(overall, 68.0 + evidence_strength * 20.0)
    elif evidence_state == "supported" and not has_high_confidence_manipulation and not has_explicit_policy_threat:
        overall = min(overall, 28.0)
    elif evidence_state == "conflicting":
        overall = max(48.0, min(68.0, overall))

    overall = round(min(100.0, max(0.0, overall)), 1)
    level = risk_level_from_score(overall)

    # Estimate confidence & uncertainty
    spread = (max(valid_scores) - min(valid_scores)) / 100.0 if len(valid_scores) >= 2 else 0.15
    uncertainty = 0.22 + spread * 0.35
    if evidence_state == "insufficient":
        uncertainty += 0.24
    elif evidence_state == "conflicting":
        uncertainty += 0.34
    elif evidence_state in ("supported", "contradicted"):
        uncertainty -= min(0.18, evidence_strength * 0.22)

    uncertainty = round(min(0.92, max(0.08, uncertainty)), 2)
    confidence = round(1.0 - uncertainty, 2)

    # Determine Verdict & Pre-Publication Decision (Allow / Warn / Hold / Block)
    if module in ("payment", "qr", "phishing", "apk"):
        if overall >= 72 or has_explicit_policy_threat:
            verdict = "HIGH_RISK_FRAUD"
            decision = "BLOCK"
        elif overall >= 48:
            verdict = "SUSPICIOUS"
            decision = "HOLD"
        elif overall >= 26:
            verdict = "CAUTION_ADVISED"
            decision = "WARN"
        else:
            verdict = "LOW_RISK"
            decision = "ALLOW"
    else:
        # Misinformation / Multimodal / Pre-publication safeguard logic
        if evidence_state == "conflicting":
            verdict = "CONFLICTING_EVIDENCE"
            decision = "HOLD"
        elif evidence_state == "contradicted" and overall >= 70:
            verdict = "FAKE / CONTRADICTED"
            decision = "BLOCK" if confidence >= 0.60 else "HOLD"
        elif has_explicit_policy_threat and overall >= 74:
            verdict = "HIGH_RISK_SCAM"
            decision = "BLOCK"
        elif evidence_state == "insufficient" and overall < 68 and not has_explicit_policy_threat:
            verdict = "INSUFFICIENT_EVIDENCE"
            if overall >= 52:
                decision = "HOLD"
            elif overall >= 36:
                decision = "WARN"
            else:
                decision = "ALLOW"
        elif has_high_confidence_manipulation and overall >= 62:
            # Safeguard: Manipulation alone triggers HOLD/WARN for context verification unless corroborated
            verdict = "MANIPULATED_MEDIA_SUSPECTED"
            decision = "HOLD"
        elif overall >= 60:
            verdict = "MISLEADING"
            decision = "WARN" if confidence < 0.65 else "HOLD"
        elif overall >= 32:
            verdict = "POTENTIALLY_MISLEADING"
            decision = "WARN"
        else:
            verdict = "REAL / SUPPORTED" if evidence_state == "supported" else "LIKELY_AUTHENTIC"
            decision = "ALLOW"

    explanation = build_multilingual_explanation(
        module=module,
        overall=overall,
        level=level,
        verdict=verdict,
        decision=decision,
        confidence=confidence,
        evidence_state=evidence_state,
    )

    return {
        "overall_risk_score": overall,
        "risk_level": level,
        "verdict": verdict,
        "decision": decision,
        "confidence": confidence,
        "uncertainty": uncertainty,
        "explanation": explanation,
    }


def build_multilingual_explanation(
    module: str,
    overall: float,
    level: str,
    verdict: str,
    decision: str,
    confidence: float,
    evidence_state: str,
) -> Dict[str, str]:
    conf_pct = int(round(confidence * 100))
    mod_labels = {
        "multimodal": ("multimodal misinformation analysis", "మల్టీమోడల్ తప్పుడు సమాచార విశ్లేషణ", "मल्टीमॉडल गलत सूचना विश्लेषण"),
        "prepublish": ("pre-publication moderation gate", "ప్రచురణకు ముందు తనిఖీ గేట్", "प्रकाशन-पूर्व मॉडरेशन गेट"),
        "payment": ("digital payment screenshot forensics", "డిజిటల్ పేమెంట్ స్క్రీన్‌షాట్ ఫోరెన్సిక్స్", "डिजिटल भुगतान स्क्रीनशॉट फॉरेंसिक्स"),
        "qr": ("QR code security inspection", "క్యూఆర్ కోడ్ భద్రతా తనిఖీ", "क्यूआर कोड सुरक्षा जांच"),
        "phishing": ("phishing URL and scam message analysis", "ఫిషింగ్ URL మరియు స్కామ్ సందేశ విశ్లేషణ", "फ़िशिंग URL और स्कैम संदेश विश्लेषण"),
        "apk": ("APK static security analysis", "APK స్టాటిక్ భద్రతా విశ్లేషణ", "APK स्टैटिक सुरक्षा विश्लेषण"),
    }
    m_en, m_te, m_hi = mod_labels.get(module, mod_labels["multimodal"])

    ev_note_en = {
        "contradicted": " Retrieved sources contradict the submitted claim.",
        "supported": " Retrieved trusted sources align with the submitted claim.",
        "conflicting": " Retrieved sources contain conflicting findings, so human review is recommended.",
        "insufficient": " Available knowledge-base evidence is insufficient to issue a high-confidence factual verdict.",
    }.get(evidence_state, "")

    action_en = {
        "ALLOW": "No critical risk indicators found. Eligible to proceed with standard platform rules.",
        "WARN": "Publish or proceed only with a clear caution label and independent verification.",
        "HOLD": "Held for human moderator review due to ambiguity, conflicting evidence, or medium-high risk.",
        "BLOCK": "Blocked automatically due to high-confidence manipulation, fraud, or policy threat indicators.",
    }[decision]

    action_te = {
        "ALLOW": "ప్రమాదకర సంకేతాలు కనిపించలేదు. సాధారణ నియమాలతో కొనసాగవచ్చు.",
        "WARN": "హెచ్చరిక సూచనతో మాత్రమే ముందుకు వెళ్లండి మరియు స్వతంత్రంగా ధృవీకరించండి.",
        "HOLD": "అస్పష్టత లేదా పరస్పర విరుద్ధ ఆధారాల కారణంగా మానవ మోడరేటర్ సమీక్షకు నిలిపివేయబడింది.",
        "BLOCK": "అధిక ప్రమాద/మోసం సంకేతాల కారణంగా ఈ కంటెంట్ ప్రచురణ నిరోధించబడింది.",
    }[decision]

    action_hi = {
        "ALLOW": "कोई गंभीर जोखिम संकेत नहीं मिला। मानक नियमों के साथ आगे बढ़ सकते हैं।",
        "WARN": "चेतावनी लेबल और स्वतंत्र सत्यापन के साथ ही आगे बढ़ें।",
        "HOLD": "अनिश्चितता या परस्पर विरोधी साक्ष्यों के कारण मानव मॉडरेटर समीक्षा के लिए रोका गया।",
        "BLOCK": "उच्च-विश्वास धोखाधड़ी या छेड़छाड़ संकेतों के कारण प्रकाशन अवरुद्ध किया गया।",
    }[decision]

    return {
        "en": f"TRUTHLENS AI completed {m_en}: Risk score {overall}/100 ({level}), verdict '{verdict}' with {conf_pct}% confidence.{ev_note_en} Decision: {decision} — {action_en}",
        "te": f"TRUTHLENS AI {m_te} పూర్తి చేసింది: రిస్క్ స్కోర్ {overall}/100 ({level}), ఫలితం '{verdict}' ({conf_pct}% నమ్మకం). నిర్ణయం: {decision} — {action_te}",
        "hi": f"TRUTHLENS AI ने {m_hi} पूरा किया: जोखिम स्कोर {overall}/100 ({level}), परिणाम '{verdict}' ({conf_pct}% विश्वास)। निर्णय: {decision} — {action_hi}",
    }
