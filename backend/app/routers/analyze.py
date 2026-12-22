import shutil
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional
from ..config import MAX_UPLOAD_MB, SAMPLE_DIR, UPLOAD_DIR
from ..database import AnalysisRecord, ModerationLog, User, get_db
from ..engines.apk_engine import analyze_apk
from ..engines.audio_engine import analyze_audio
from ..engines.image_engine import analyze_image
from ..engines.payment_engine import analyze_payment_screenshot
from ..engines.qr_engine import analyze_qr_payload, decode_qr_from_image
from ..engines.rag_engine import retrieve_evidence
from ..engines.risk_engine import fuse_risk_assessment
from ..engines.sample_generator import generate_all_samples
from ..engines.text_engine import analyze_text
from ..engines.url_phishing_engine import analyze_phishing_submission
from ..engines.video_engine import analyze_video
from ..schemas import AnalysisOut, QrStringRequest, TextAnalysisRequest, UrlAnalysisRequest

router = APIRouter(prefix="/api/analyze", tags=["analyze"])


def _save_upload(upload: UploadFile, default_ext: str = ".bin") -> Path:
    suffix = Path(upload.filename or "").suffix.lower() or default_ext
    if len(suffix) > 10:
        suffix = default_ext
    dest = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    size = 0
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    with open(dest, "wb") as out:
        while chunk := upload.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail=f"File exceeds {MAX_UPLOAD_MB} MB limit.")
            out.write(chunk)
    return dest


def _persist_record(
    db: Session,
    user: Optional[User],
    module: str,
    title: str,
    language: str,
    input_summary: str,
    module_scores: Dict[str, float],
    findings: List[Dict],
    evidence: List[Dict],
    timeline: List[Dict],
    risk: Dict,
    safeguards: List[str],
    artifacts: List[str],
    raw_details: Dict,
    prepublish: bool = False,
) -> AnalysisRecord:
    decision = risk["decision"]
    published = bool(prepublish and decision in ("ALLOW", "WARN"))
    mod_status = "pending_review" if decision in ("HOLD", "BLOCK") and prepublish else ("approved" if published else "auto")

    rec = AnalysisRecord(
        user_id=user.id if user else None,
        module="prepublish" if prepublish else module,
        title=title[:235],
        language=language,
        input_summary=input_summary[:2000],
        overall_risk_score=risk["overall_risk_score"],
        risk_level=risk["risk_level"],
        verdict=risk["verdict"],
        decision=decision,
        confidence=risk["confidence"],
        uncertainty=risk["uncertainty"],
        module_scores=module_scores,
        findings=findings,
        evidence=evidence,
        timeline=timeline,
        explanation=risk["explanation"],
        safeguards=safeguards,
        artifacts=artifacts,
        raw_details=raw_details,
        published=published,
        moderation_status=mod_status,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    if prepublish:
        db.add(ModerationLog(
            analysis_id=rec.id,
            actor_name="TRUTHLENS Pre-Publication Gate",
            actor_role="system",
            previous_decision=None,
            new_decision=decision,
            reason=f"Automated pre-publication screening ({risk['verdict']}, Risk {risk['overall_risk_score']}/100).",
        ))
        db.commit()
    return rec


def _run_multimodal_pipeline(
    db: Session,
    user: Optional[User],
    text: str,
    headline: str,
    claimed_date: str,
    source_url: str,
    language: str,
    image_path: Optional[Path],
    image_name: str,
    audio_path: Optional[Path],
    audio_name: str,
    video_path: Optional[Path],
    video_name: str,
    prepublish: bool,
) -> AnalysisRecord:
    module_scores: Dict[str, float] = {}
    findings: List[Dict] = []
    evidence: List[Dict] = []
    timeline: List[Dict] = []
    artifacts: List[str] = []
    safeguards: List[str] = []
    raw_details: Dict = {}

    combined_text = f"{headline.strip()} {text.strip()}".strip()
    detected_lang = "en"
    evidence_state = "not_applicable"
    evidence_strength = 0.0
    has_manip = False
    has_threat = False

    if combined_text:
        t_res = analyze_text(text=text or headline, headline=headline, language_hint=language)
        detected_lang = t_res["language"]
        module_scores["text_ml"] = t_res["ml_risk_score"]
        module_scores["sentiment_manipulation"] = t_res["sentiment"]["sentiment_manipulation_score"]
        raw_details["text"] = t_res

        if t_res["sentiment"]["sensational_terms"]:
            findings.append({
                "severity": "medium",
                "label": f"Emotionally charged language ({t_res['sentiment']['dominant_tone']})",
                "detail": f"Matched terms: {', '.join(t_res['sentiment']['sensational_terms'][:6])}",
            })
        if t_res["sentiment"]["urgency_patterns"]:
            findings.append({
                "severity": "high",
                "label": "Urgency / manipulation pattern detected",
                "detail": f"Matched patterns: {', '.join(t_res['sentiment']['urgency_patterns'][:5])}",
            })
            if len(t_res["sentiment"]["urgency_patterns"]) >= 2:
                has_threat = True

        # Check embedded phishing URLs too
        if source_url or "http" in combined_text.lower() or "www." in combined_text.lower():
            p_res = analyze_phishing_submission(url=source_url, message_text=combined_text, channel="post")
            raw_details["embedded_phishing"] = p_res
            if p_res["url_risk_score"] >= 30:
                module_scores["url_security"] = p_res["url_risk_score"]
                if p_res["url_risk_score"] >= 70:
                    has_threat = True
                for ur in p_res["urls_analyzed"]:
                    for ind in ur["indicators"]:
                        if ind["severity"] in ("high", "medium"):
                            findings.append(ind)

        # RAG Evidence Verification
        rag_res = retrieve_evidence(db, text=text or headline, headline=headline, claimed_date=claimed_date)
        module_scores["rag_evidence"] = rag_res["rag_risk_score"]
        evidence = rag_res["evidence"]
        timeline = rag_res["timeline"]
        evidence_state = rag_res["stance_summary"]
        evidence_strength = rag_res["evidence_strength"]
        raw_details["rag"] = {
            "claims": rag_res["claims"],
            "stance_summary": rag_res["stance_summary"],
            "has_sufficient_evidence": rag_res["has_sufficient_evidence"],
            "conflicting_evidence": rag_res["conflicting_evidence"],
            "date_mismatch": rag_res.get("date_mismatch", False),
        }

        if evidence_state == "contradicted":
            findings.append({
                "severity": "high",
                "label": "Claim contradicted by trusted RAG evidence",
                "detail": f"{len(evidence)} source(s) retrieved; highest credibility match contradicts this claim.",
            })
        elif evidence_state == "supported":
            findings.append({
                "severity": "info",
                "label": "Claim supported by retrieved official source",
                "detail": f"{evidence[0]['publisher']} aligns with the submitted information.",
            })
        elif evidence_state == "conflicting":
            findings.append({
                "severity": "medium",
                "label": "Conflicting evidence found across sources",
                "detail": "Some retrieved records support while others contradict this claim — routed for human review.",
            })
        else:
            findings.append({
                "severity": "medium",
                "label": "Insufficient Knowledge-Base Evidence",
                "detail": "Not enough high-relevance trusted evidence to verify this claim with high confidence.",
            })
            safeguards.append("Uncertainty safeguard: insufficient evidence never produces a false high-confidence 'Fake' verdict.")

    if image_path:
        i_res = analyze_image(str(image_path), db=db, caption_text=combined_text, filename=image_name)
        module_scores["image_forensics"] = i_res["image_risk_score"]
        artifacts.extend(i_res["artifacts"])
        raw_details["image"] = i_res
        findings.extend(i_res["indicators"])
        if i_res["image_risk_score"] >= 60 or i_res["reuse_matches"]:
            has_manip = True
        if i_res["reuse_matches"]:
            rm = i_res["reuse_matches"][0]
            timeline.append({
                "date": rm["event_date"],
                "label": f"Archived Image Match ({rm['similarity_pct']}%)",
                "type": "alert",
                "detail": f"Perceptual hash matches '{rm['title']}' ({rm['source']}).",
            })
            timeline.sort(key=lambda t: t["date"])
        safeguards.append("Visual manipulation or editing indicators alone do not prove misinformation without context and evidence.")

    if audio_path:
        a_res = analyze_audio(str(audio_path), filename=audio_name)
        module_scores["audio_forensics"] = a_res["audio_risk_score"]
        raw_details["audio"] = a_res
        findings.extend(a_res["indicators"])
        if a_res["audio_risk_score"] >= 62:
            has_manip = True
        safeguards.append("Audio analysis reports acoustic forensic indicators (baseline before neural AASIST/RawNet2 anti-spoofing).")

    if video_path:
        v_res = analyze_video(str(video_path), filename=video_name)
        module_scores["video_forensics"] = v_res["video_risk_score"]
        artifacts.extend(v_res["artifacts"])
        raw_details["video"] = v_res
        findings.extend(v_res["indicators"])
        if v_res["video_risk_score"] >= 62:
            has_manip = True
        safeguards.append("Video analysis reports frame/temporal & face-region heuristics (baseline before fine-tuned XceptionNet + SyncNet).")

    if prepublish:
        safeguards.append("Pre-publication enforcement applies solely inside TRUTHLENS AI; external social apps require official moderation APIs.")

    if not module_scores:
        raise HTTPException(status_code=400, detail="Please provide at least text, image, audio, or video content to analyze.")

    risk = fuse_risk_assessment(
        module="prepublish" if prepublish else "multimodal",
        module_scores=module_scores,
        evidence_state=evidence_state,
        evidence_strength=evidence_strength,
        has_high_confidence_manipulation=has_manip,
        has_explicit_policy_threat=has_threat,
        language=detected_lang,
    )

    title = (headline.strip() or text.strip()[:72] or image_name or video_name or audio_name or "Multimodal Submission")
    summary = (combined_text or f"Uploaded media: {', '.join(filter(None, [image_name, audio_name, video_name]))}")[:600]

    return _persist_record(
        db=db, user=user, module="multimodal", title=title, language=detected_lang,
        input_summary=summary, module_scores=module_scores, findings=findings,
        evidence=evidence, timeline=timeline, risk=risk, safeguards=list(dict.fromkeys(safeguards)),
        artifacts=artifacts, raw_details=raw_details, prepublish=prepublish,
    )


@router.post("/text", response_model=AnalysisOut)
def analyze_text_route(
    payload: TextAnalysisRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    return _run_multimodal_pipeline(
        db=db, user=user, text=payload.text, headline=payload.headline or "",
        claimed_date=payload.claimed_date or "", source_url=payload.source_url or "",
        language=payload.language or "auto", image_path=None, image_name="",
        audio_path=None, audio_name="", video_path=None, video_name="",
        prepublish=payload.prepublish,
    )


@router.post("/multimodal", response_model=AnalysisOut)
def analyze_multimodal_route(
    text: str = Form(default=""),
    headline: str = Form(default=""),
    claimed_date: str = Form(default=""),
    source_url: str = Form(default=""),
    language: str = Form(default="auto"),
    prepublish: bool = Form(default=False),
    image: Optional[UploadFile] = File(default=None),
    audio: Optional[UploadFile] = File(default=None),
    video: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    img_p = _save_upload(image, ".jpg") if image and image.filename else None
    aud_p = _save_upload(audio, ".wav") if audio and audio.filename else None
    vid_p = _save_upload(video, ".mp4") if video and video.filename else None
    return _run_multimodal_pipeline(
        db=db, user=user, text=text, headline=headline, claimed_date=claimed_date,
        source_url=source_url, language=language,
        image_path=img_p, image_name=(image.filename if image else ""),
        audio_path=aud_p, audio_name=(audio.filename if audio else ""),
        video_path=vid_p, video_name=(video.filename if video else ""),
        prepublish=prepublish,
    )


@router.post("/phishing", response_model=AnalysisOut)
def analyze_phishing_route(
    payload: UrlAnalysisRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    if not (payload.url and payload.url.strip()) and not (payload.message_text and payload.message_text.strip()):
        raise HTTPException(status_code=400, detail="Provide a URL or SMS/WhatsApp message to analyze.")
    res = analyze_phishing_submission(
        url=payload.url or "", message_text=payload.message_text or "", channel=payload.channel or "sms"
    )
    findings: List[Dict] = []
    for ur in res["urls_analyzed"]:
        findings.extend(ur["indicators"])
    findings.extend(res["message_indicators"])
    if not findings:
        findings.append({"severity": "info", "label": "No phishing patterns detected", "detail": "Still avoid sharing OTPs or PINs via unsolicited messages."})

    module_scores = {}
    if res["urls_analyzed"]:
        module_scores["url_security"] = res["url_risk_score"]
    if payload.message_text and payload.message_text.strip():
        module_scores["scam_message"] = res["message_risk_score"]

    risk = fuse_risk_assessment(
        module="phishing",
        module_scores=module_scores,
        has_explicit_policy_threat=(res["combined_score"] >= 72),
    )
    title = payload.url.strip() if (payload.url and payload.url.strip()) else (payload.message_text or "Scam message")[:72]
    summary = f"URL: {payload.url or '—'} | Message ({payload.channel}): {(payload.message_text or '—')[:320]}"
    return _persist_record(
        db=db, user=user, module="phishing", title=title, language="en",
        input_summary=summary, module_scores=module_scores, findings=findings,
        evidence=[], timeline=[], risk=risk,
        safeguards=["Reputation checks run via local lexical/brand-impersonation engine. Configure VirusTotal / Safe Browsing keys for live external lookup."],
        artifacts=[], raw_details=res, prepublish=False,
    )


@router.post("/payment", response_model=AnalysisOut)
def analyze_payment_route(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    saved = _save_upload(file, ".jpg")
    res = analyze_payment_screenshot(str(saved), filename=file.filename or "screenshot.jpg")
    risk = fuse_risk_assessment(
        module="payment",
        module_scores={"ocr_validation": res["payment_risk_score"], "ela_forensics": res["ela"]["ela_score"]},
        has_high_confidence_manipulation=(res["ela"]["ela_score"] >= 58),
    )
    title = f"Payment Screenshot: {res['detected_app']} ({res['extracted_fields']['amount']})"
    summary = f"File: {file.filename} | App: {res['detected_app']} | Amount: {res['extracted_fields']['amount']} | UTR: {res['extracted_fields']['reference_id']}"
    return _persist_record(
        db=db, user=user, module="payment", title=title, language="en",
        input_summary=summary,
        module_scores={"payment_validation": res["payment_risk_score"], "ela_tampering": res["ela"]["ela_score"]},
        findings=res["indicators"], evidence=[], timeline=[], risk=risk,
        safeguards=[res["credit_verification_note"]],
        artifacts=res["artifacts"], raw_details=res, prepublish=False,
    )


@router.post("/qr", response_model=AnalysisOut)
def analyze_qr_image_route(
    file: UploadFile = File(...),
    expected_merchant: str = Form(default=""),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    saved = _save_upload(file, ".png")
    payloads = decode_qr_from_image(str(saved))
    if not payloads:
        res = analyze_qr_payload("", expected_merchant=expected_merchant)
        risk = fuse_risk_assessment(module="qr", module_scores={"qr_security": 18.0})
        return _persist_record(
            db=db, user=user, module="qr", title=f"QR Scan Failed ({file.filename})", language="en",
            input_summary=f"Could not decode QR from {file.filename}",
            module_scores={"qr_security": 18.0}, findings=res["indicators"],
            evidence=[], timeline=[], risk=risk,
            safeguards=["Ensure QR code is sharp, uncropped, and well lit."],
            artifacts=[], raw_details=res, prepublish=False,
        )
    res = analyze_qr_payload(payloads[0], expected_merchant=expected_merchant)
    res["all_payloads"] = payloads
    risk = fuse_risk_assessment(
        module="qr",
        module_scores={"qr_security": res["risk_score"]},
        has_explicit_policy_threat=(res["risk_score"] >= 72),
    )
    return _persist_record(
        db=db, user=user, module="qr", title=f"QR ({res['payload_type']}): {payloads[0][:60]}", language="en",
        input_summary=payloads[0][:500],
        module_scores={"qr_security": res["risk_score"]}, findings=res["indicators"],
        evidence=[], timeline=[], risk=risk,
        safeguards=["Scanning a QR code sends money; never scan a QR or enter UPI PIN to receive refunds or cashback."],
        artifacts=[], raw_details=res, prepublish=False,
    )


@router.post("/qr-string", response_model=AnalysisOut)
def analyze_qr_string_route(
    body: QrStringRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    res = analyze_qr_payload(body.payload, expected_merchant=body.expected_merchant or "")
    risk = fuse_risk_assessment(
        module="qr",
        module_scores={"qr_security": res["risk_score"]},
        has_explicit_policy_threat=(res["risk_score"] >= 72),
    )
    return _persist_record(
        db=db, user=user, module="qr", title=f"QR ({res['payload_type']}): {body.payload[:60]}", language="en",
        input_summary=body.payload[:500],
        module_scores={"qr_security": res["risk_score"]}, findings=res["indicators"],
        evidence=[], timeline=[], risk=risk,
        safeguards=["Always verify payee name and UPI handle inside your official payment app before authorizing PIN."],
        artifacts=[], raw_details=res, prepublish=False,
    )


@router.post("/apk", response_model=AnalysisOut)
def analyze_apk_route(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    saved = _save_upload(file, ".apk")
    res = analyze_apk(str(saved), filename=file.filename or "app.apk")
    risk = fuse_risk_assessment(
        module="apk",
        module_scores={"apk_static": res["apk_risk_score"]},
        has_explicit_policy_threat=(res["apk_risk_score"] >= 72),
    )
    return _persist_record(
        db=db, user=user, module="apk", title=f"APK: {file.filename} ({res['package_name']})", language="en",
        input_summary=f"SHA-256: {res['sha256'][:20]}... | Permissions: {len(res['permissions'])} | Signed: {res['has_signature']}",
        module_scores={"apk_static": res["apk_risk_score"]}, findings=res["indicators"],
        evidence=[], timeline=[], risk=risk,
        safeguards=[res["static_analysis_note"]],
        artifacts=[], raw_details=res, prepublish=False,
    )


@router.post("/sample/{sample_key}", response_model=AnalysisOut)
def run_sample(
    sample_key: str,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    """Run real end-to-end forensic engines on bundled demo sample artifacts."""
    samples = generate_all_samples()
    if sample_key not in samples:
        raise HTTPException(status_code=404, detail=f"Unknown sample '{sample_key}'.")
    path = samples[sample_key]

    if sample_key == "payment_suspicious":
        res = analyze_payment_screenshot(str(path), filename=path.name)
        risk = fuse_risk_assessment("payment", {"payment_validation": res["payment_risk_score"], "ela_tampering": res["ela"]["ela_score"]}, has_high_confidence_manipulation=(res["ela"]["ela_score"] >= 58))
        return _persist_record(db, user, "payment", f"Sample Payment Screenshot ({res['detected_app']})", "en", f"Bundled sample: {path.name}", {"payment_validation": res["payment_risk_score"], "ela_tampering": res["ela"]["ela_score"]}, res["indicators"], [], [], risk, [res["credit_verification_note"]], res["artifacts"], res)

    if sample_key in ("qr_scam", "qr_safe", "qr_phishing_url"):
        payloads = decode_qr_from_image(str(path))
        expected = "Vignan Campus Bookshop" if sample_key == "qr_safe" else "Sri Sai Store"
        res = analyze_qr_payload(payloads[0], expected_merchant=expected)
        risk = fuse_risk_assessment("qr", {"qr_security": res["risk_score"]}, has_explicit_policy_threat=(res["risk_score"] >= 72))
        return _persist_record(db, user, "qr", f"Sample QR ({sample_key})", "en", payloads[0], {"qr_security": res["risk_score"]}, res["indicators"], [], [], risk, ["Scanning a QR code sends money; never scan a QR to receive refunds."], [], res)

    if sample_key in ("apk_suspicious", "apk_benign"):
        res = analyze_apk(str(path), filename=path.name)
        risk = fuse_risk_assessment("apk", {"apk_static": res["apk_risk_score"]}, has_explicit_policy_threat=(res["apk_risk_score"] >= 72))
        return _persist_record(db, user, "apk", f"Sample APK ({path.name})", "en", f"Package: {res['package_name']}", {"apk_static": res["apk_risk_score"]}, res["indicators"], [], [], risk, [res["static_analysis_note"]], [], res)

    if sample_key == "flood_archive":
        return _run_multimodal_pipeline(
            db=db, user=user,
            text="Breaking 2026 massive earthquake and flood disaster reported this morning! Share immediately!",
            headline="BREAKING 2026 Earthquake Flood Emergency",
            claimed_date="2026-12-22", source_url="", language="auto",
            image_path=path, image_name=path.name,
            audio_path=None, audio_name="", video_path=None, video_name="",
            prepublish=False,
        )

    if sample_key == "audio_clip":
        return _run_multimodal_pipeline(
            db=db, user=user, text="Urgent voice memo claiming bank KYC verification required tonight.",
            headline="Sample Audio Forensics Clip", claimed_date="2026-12-22", source_url="",
            language="auto", image_path=None, image_name="", audio_path=path, audio_name=path.name,
            video_path=None, video_name="", prepublish=False,
        )

    if sample_key == "video_clip":
        return _run_multimodal_pipeline(
            db=db, user=user, text="Official coastal rainfall news bulletin update clip.",
            headline="Sample News Video Clip", claimed_date="2026-12-22", source_url="",
            language="auto", image_path=None, image_name="", audio_path=None, audio_name="",
            video_path=path, video_name=path.name, prepublish=False,
        )

    raise HTTPException(status_code=400, detail="Unsupported sample key.")
