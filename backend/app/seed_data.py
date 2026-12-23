from datetime import datetime, timedelta, timezone
from PIL import Image
from sqlalchemy.orm import Session

from .auth import hash_password
from .database import (
    AnalysisRecord,
    Appeal,
    MediaHashRecord,
    ModerationLog,
    RagSource,
    User,
)
from .engines.image_engine import compute_dhash, compute_phash
from .engines.sample_generator import generate_all_samples


def seed_database(db: Session):
    """Idempotently seed demo accounts, RAG knowledge base, historical media hashes, and initial records."""
    samples = generate_all_samples()

    # 1. Default seeded accounts (override password or create accounts via /api/auth/register)
    if db.query(User).count() == 0:
        default_user = User(
            email="user@truthlens.ai",
            full_name="TRUTHLENS Member",
            password_hash=hash_password("truthlens123"),
            role="user",
            preferred_language="en",
        )
        default_mod = User(
            email="moderator@truthlens.ai",
            full_name="TRUTHLENS Moderator",
            password_hash=hash_password("moderator123"),
            role="moderator",
            preferred_language="en",
        )
        db.add_all([default_user, default_mod])
        db.commit()

    # 2. RAG Knowledge Base (Curated Official & Fact-Check Sources: EN / TE / HI)
    if db.query(RagSource).count() == 0:
        rag_items = [
            RagSource(
                title="PIB Fact Check: Viral claim of free laptops for all engineering students is false",
                publisher="PIB Fact Check (Govt. of India)",
                url="https://factcheck.pib.gov.in",
                language="en",
                category="fact_check",
                stance="contradicts",
                credibility_score=0.96,
                published_date="2025-11-12",
                summary="No nationwide scheme announcing free laptops for all engineering students via WhatsApp links has been issued. Official scholarships are published strictly on scholarships.gov.in.",
                claim_keywords="free laptop engineering students government scheme whatsapp link scholarship ఉచిత ల్యాప్‌టాప్ విద్యార్థులు मुफ्त लैपटॉप छात्र",
            ),
            RagSource(
                title="RBI Advisory: Rs 500 currency notes remain legal tender; ignore ban rumours",
                publisher="Reserve Bank of India (RBI)",
                url="https://www.rbi.org.in",
                language="en",
                category="official",
                stance="contradicts",
                credibility_score=0.99,
                published_date="2026-02-18",
                summary="The Reserve Bank of India has not banned or withdrawn Rs 500 banknotes. Citizens are advised to verify monetary notifications solely on rbi.org.in.",
                claim_keywords="rbi banned 500 rupee notes currency legal tender tonight forward నోట్లు నిషేధం 500 नोट बंद",
            ),
            RagSource(
                title="NPCI Safety Notice: Never scan QR code or enter UPI PIN to receive cashback or refunds",
                publisher="National Payments Corporation of India (NPCI)",
                url="https://www.npci.org.in",
                language="en",
                category="official_guidance",
                stance="official_guidance",
                credibility_score=0.99,
                published_date="2026-05-04",
                summary="UPI PIN and QR scanning are strictly for debiting/sending money. Any message asking you to scan a QR code or approve a collect request to receive money, refunds, or cashback is a scam.",
                claim_keywords="upi qr code scan cashback refund pin phonepe gpay paytm క్యూఆర్ క్యాష్‌బ్యాక్ రీఫండ్ क्यूआर कैशबैक रिफंड",
            ),
            RagSource(
                title="CERT-In Advisory on Fake KYC SMS, Electricity Disconnection & Malicious APK Trojans",
                publisher="CERT-In / National Cyber Crime Portal",
                url="https://cybercrime.gov.in",
                language="en",
                category="official_guidance",
                stance="official_guidance",
                credibility_score=0.98,
                published_date="2026-08-22",
                summary="Attackers send urgent KYC expiry or electricity bill disconnection SMS messages containing lookalike domains and sideloaded APKs abusing Accessibility and READ_SMS permissions to steal OTPs. Report fraud at 1930.",
                claim_keywords="kyc expired sbi bank account blocked electricity bill otp apk trojan phishing కేవైసీ ఖాతా బ్లాక్ ఓటీపీ केवाईसी खाता बंद ओटीपी",
            ),
            RagSource(
                title="AltNews Fact Check: 2022 coastal flood image falsely recirculated as 2026 disaster",
                publisher="AltNews",
                url="https://www.altnews.in",
                language="en",
                category="fact_check",
                stance="contradicts",
                credibility_score=0.92,
                published_date="2022-08-19",
                summary="The viral flood photograph originates from August 2022 coastal flooding and has been repeatedly recirculated with fabricated dates and false earthquake/disaster captions.",
                claim_keywords="flood earthquake disaster viral image 2022 2026 old photo reused వరద భూకంపం పాత ఫోటో बाढ़ भूकंप",
            ),
            RagSource(
                title="IMD Forecast Bulletin: Moderate coastal rainfall alert issued for next 48 hours",
                publisher="India Meteorological Department (IMD)",
                url="https://mausam.imd.gov.in",
                language="en",
                category="official",
                stance="supports",
                credibility_score=0.97,
                published_date="2026-12-20",
                summary="Official yellow alert indicates moderate rainfall across coastal districts over the next 48 hours due to a low-pressure system. Routine precautions advised; no extreme tsunami warning active.",
                claim_keywords="imd yellow alert moderate coastal rainfall 48 hours monsoon వర్షాలు వాతావరణ శాఖ मौसम विभाग बारिश",
            ),
            RagSource(
                title="Factly Telugu Check: నాసా భారీ భూకంపం ప్రకటించిందన్న వార్త అబద్ధం",
                publisher="Factly (Telugu)",
                url="https://factly.in",
                language="te",
                category="fact_check",
                stance="contradicts",
                credibility_score=0.93,
                published_date="2025-09-14",
                summary="భూకంపాలు ఖచ్చితమైన తేదీ, సమయానికి ముందే అంచనా వేయలేమని USGS మరియు IMD స్పష్టం చేశాయి. నాసా పేరుతో ప్రచారమవుతున్న వార్తలు నకిలీవి.",
                claim_keywords="భూకంపం నాసా రేపు ఉదయం earthquake nasa prediction predicted tomorrow morning भूकंप नासा",
            ),
            RagSource(
                title="WHO Mythbusters: Garlic water does not cure viral infections or chronic diseases",
                publisher="World Health Organization (WHO)",
                url="https://www.who.int",
                language="en",
                category="fact_check",
                stance="contradicts",
                credibility_score=0.98,
                published_date="2025-04-02",
                summary="While garlic is a healthy food, there is no scientific evidence that boiled garlic water or home remedies guarantee cures for serious viral or chronic diseases.",
                claim_keywords="garlic water cure diseases miracle remedy secret doctors salt water",
            ),
            RagSource(
                title="BOOM Live: Conflicting early social reports on local transport strike require official confirmation",
                publisher="BOOM Live",
                url="https://www.boomlive.in",
                language="en",
                category="fact_check",
                stance="supports",
                credibility_score=0.84,
                published_date="2026-12-10",
                summary="Preliminary union notices confirm partial route schedule talks are ongoing; however, viral screenshots claiming total nationwide rail shutdown remain unverified.",
                claim_keywords="transport strike rail shutdown bus union schedule partial route",
            ),
            RagSource(
                title="Ministry of Railways Clarification: No nationwide rail shutdown; check NTES",
                publisher="Ministry of Railways",
                url="https://indianrailways.gov.in",
                language="en",
                category="official",
                stance="contradicts",
                credibility_score=0.96,
                published_date="2026-12-11",
                summary="Train services continue operating normally nationwide aside from scheduled maintenance blocks published on NTES.",
                claim_keywords="transport strike rail shutdown nationwide railway trains cancelled",
            ),
            RagSource(
                title="NPCI UPI Merchant Settlement Guidance: Screenshot is not proof of payment credit",
                publisher="NPCI Merchant Safety Desk",
                url="https://www.npci.org.in/what-we-do/upi",
                language="en",
                category="official_guidance",
                stance="official_guidance",
                credibility_score=0.98,
                published_date="2026-07-01",
                summary="Merchants must never release goods based solely on a customer's payment success screenshot or SMS alert. Always confirm credit via the bank statement, soundbox, or official merchant app.",
                claim_keywords="payment screenshot fake phonepe gpay paytm utr credited merchant proof",
            ),
            RagSource(
                title="Hindi Fact Check: फ्री 5G रिचार्ज लिंक व्हाट्सएप फॉरवर्ड एक फ़िशिंग स्कैम है",
                publisher="PIB Fact Check (Hindi)",
                url="https://factcheck.pib.gov.in",
                language="hi",
                category="fact_check",
                stance="contradicts",
                credibility_score=0.96,
                published_date="2026-01-25",
                summary="किसी भी टेलीकॉम कंपनी या सरकार ने व्हाट्सएप लिंक के जरिए मुफ्त 5G रिचार्ज योजना शुरू नहीं की है। ऐसे लिंक व्यक्तिगत डेटा चोरी करते हैं।",
                claim_keywords="free 5g recharge 799 whatsapp forward फ्री रिचार्ज मुफ्त रिचार्ज ఫ్రీ రీఛార్జ్",
            ),
        ]
        db.add_all(rag_items)
        db.commit()

    # 3. Historical Media Hashes (real pHash/dHash computed from generated archive flood image)
    if db.query(MediaHashRecord).count() == 0:
        flood_path = samples["flood_archive"]
        img = Image.open(flood_path).convert("RGB")
        db.add(MediaHashRecord(
            title="Coastal Flooding Archive Photo (August 2022)",
            event_date="2022-08-19",
            source="AltNews / Archive Registry",
            context="Original 2022 flood image repeatedly reused with misleading 2026 breaking news captions.",
            phash=compute_phash(img),
            dhash=compute_dhash(img),
            category="disaster_archive",
        ))
        db.commit()

    # 4. Seed realistic demo analysis history + moderation queue + open appeal
    if db.query(AnalysisRecord).count() == 0:
        user = db.query(User).filter(User.role == "user").first()
        mod = db.query(User).filter(User.role == "moderator").first()
        now = datetime.now(timezone.utc)

        r1 = AnalysisRecord(
            user_id=user.id,
            module="prepublish",
            title="URGENT: Free laptops for all engineering students...",
            language="en",
            input_summary="URGENT! Government announced free laptops for all engineering students click link immediately and share to 10 groups!",
            overall_risk_score=86.4,
            risk_level="CRITICAL",
            verdict="FAKE / CONTRADICTED",
            decision="BLOCK",
            confidence=0.84,
            uncertainty=0.16,
            module_scores={"text_ml": 91.2, "sentiment_manipulation": 76.5, "rag_evidence": 88.0},
            findings=[
                {"severity": "high", "label": "Contradicted by PIB Fact Check", "detail": "No free laptop WhatsApp scheme announced by Govt. of India."},
                {"severity": "high", "label": "Alarmist & chain-forward language", "detail": "Contains urgency cues ('URGENT', 'share to 10 groups')."},
            ],
            evidence=[{
                "title": "PIB Fact Check: Viral claim of free laptops for all engineering students is false",
                "publisher": "PIB Fact Check (Govt. of India)",
                "url": "https://factcheck.pib.gov.in",
                "published_date": "2025-11-12",
                "stance": "contradicts",
                "credibility_score": 0.96,
                "relevance_score": 0.78,
                "summary": "Official scholarships are published strictly on scholarships.gov.in.",
            }],
            timeline=[
                {"date": "2025-11-12", "label": "PIB Fact Check", "type": "evidence_contradict", "detail": "Official debunk published."},
                {"date": "2026-12-22", "label": "Submitted Draft", "type": "claim", "detail": "Blocked at pre-publication gate."},
            ],
            explanation={
                "en": "TRUTHLENS AI blocked this draft before publication (Risk 86.4/100, CRITICAL). Claim is contradicted by PIB Fact Check and exhibits strong chain-forward manipulation cues.",
                "te": "TRUTHLENS AI ఈ పోస్ట్‌ను ప్రచురణకు ముందే నిరోధించింది (రిస్క్ 86.4/100, CRITICAL). PIB ఫ్యాక్ట్ చెక్ దీనిని అబద్ధమని నిర్ధారించింది.",
                "hi": "TRUTHLENS AI ने इस पोस्ट को प्रकाशन से पहले अवरुद्ध किया (जोखिम 86.4/100, CRITICAL)। PIB फैक्ट चेक ने इस दावे का खंडन किया है।",
            },
            safeguards=["Pre-publication blocking applies only inside the TRUTHLENS platform; external platforms require official APIs."],
            artifacts=[],
            raw_details={"channel": "web_compose"},
            published=False,
            moderation_status="pending_review",
            created_at=now - timedelta(hours=3),
        )

        r2 = AnalysisRecord(
            user_id=user.id,
            module="phishing",
            title="Fake SBI KYC SMS with lookalike .xyz URL",
            language="en",
            input_summary="Your SBI bank account KYC expired today! Update PAN immediately at http://sbi-kyc-verify-account.xyz/login",
            overall_risk_score=91.5,
            risk_level="CRITICAL",
            verdict="HIGH_RISK_FRAUD",
            decision="BLOCK",
            confidence=0.90,
            uncertainty=0.10,
            module_scores={"url_risk": 94.0, "message_scam": 86.0},
            findings=[
                {"severity": "high", "label": "Possible 'SBI' impersonation", "detail": "Host 'sbi-kyc-verify-account.xyz' is not official 'sbi.co.in'."},
                {"severity": "high", "label": "High-risk TLD (.xyz)", "detail": "Common disposable phishing domain extension."},
                {"severity": "high", "label": "Fake KYC suspension lure", "detail": "Matched urgency SMS phishing pattern."},
            ],
            evidence=[],
            timeline=[],
            explanation={
                "en": "High-risk SMS phishing detected (Risk 91.5/100). Lookalike domain impersonates SBI with insecure HTTP and .xyz TLD.",
                "te": "అధిక ప్రమాదకర SMS ఫిషింగ్ గుర్తించబడింది (91.5/100). నకిలీ డొమైన్ SBI ను అనుకరిస్తోంది.",
                "hi": "उच्च-जोखिम वाला SMS फ़िशिंग पकड़ा गया (91.5/100)। नकली डोमेन SBI की नकल करता है।",
            },
            safeguards=["Never enter OTP, UPI PIN, or netbanking passwords from SMS links."],
            artifacts=[],
            raw_details={"channel": "sms"},
            published=False,
            moderation_status="auto",
            created_at=now - timedelta(hours=7),
        )

        r3 = AnalysisRecord(
            user_id=user.id,
            module="multimodal",
            title="Regional Telugu Weather Update (Coastal Rainfall)",
            language="te",
            input_summary="భారత వాతావరణ శాఖ రాబోయే 48 గంటల్లో తేలికపాటి వర్షాలు కురిసే అవకాశం ఉందని తెలిపింది.",
            overall_risk_score=14.2,
            risk_level="LOW",
            verdict="REAL / SUPPORTED",
            decision="ALLOW",
            confidence=0.81,
            uncertainty=0.19,
            module_scores={"text_ml": 16.0, "sentiment_manipulation": 4.0, "rag_evidence": 15.0},
            findings=[
                {"severity": "info", "label": "Neutral informational tone", "detail": "No alarmist manipulation keywords detected."},
                {"severity": "info", "label": "Supported by IMD Forecast Bulletin", "detail": "Matches official 48-hour coastal yellow alert."},
            ],
            evidence=[{
                "title": "IMD Forecast Bulletin: Moderate coastal rainfall alert issued for next 48 hours",
                "publisher": "India Meteorological Department (IMD)",
                "url": "https://mausam.imd.gov.in",
                "published_date": "2026-12-20",
                "stance": "supports",
                "credibility_score": 0.97,
                "relevance_score": 0.64,
                "summary": "Official yellow alert indicates moderate rainfall across coastal districts.",
            }],
            timeline=[{"date": "2026-12-20", "label": "IMD Bulletin", "type": "evidence_support", "detail": "Official rainfall alert issued."}],
            explanation={
                "en": "Supported regional update (Risk 14.2/100, LOW). Aligns with official IMD coastal forecast bulletin. Cleared to publish.",
                "te": "అధికారిక IMD ప్రకటనతో ఈ తెలుగు వార్త సరిపోలింది (రిస్క్ 14.2/100, LOW). ప్రచురణకు అనుమతి ఉంది.",
                "hi": "यह क्षेत्रीय समाचार IMD बुलेटिन से मेल खाता है (जोखिम 14.2/100, LOW)। प्रकाशन की अनुमति।",
            },
            safeguards=[],
            artifacts=[],
            raw_details={"language_label": "Telugu (తెలుగు)"},
            published=True,
            moderation_status="approved",
            reviewed_by=mod.full_name,
            reviewed_at=now - timedelta(hours=11),
            created_at=now - timedelta(hours=12),
        )

        r4 = AnalysisRecord(
            user_id=user.id,
            module="prepublish",
            title="Conflicting reports on nationwide transport strike",
            language="en",
            input_summary="Breaking reports claim transport strike will trigger nationwide rail shutdown tomorrow morning.",
            overall_risk_score=58.0,
            risk_level="MEDIUM",
            verdict="CONFLICTING_EVIDENCE",
            decision="HOLD",
            confidence=0.41,
            uncertainty=0.59,
            module_scores={"text_ml": 54.0, "sentiment_manipulation": 32.0, "rag_evidence": 58.0},
            findings=[
                {"severity": "medium", "label": "Conflicting sources retrieved", "detail": "Partial route notice exists, but Ministry of Railways denies nationwide shutdown."},
                {"severity": "medium", "label": "High uncertainty — routed to moderator", "detail": "System avoids blind blocking when evidence conflicts."},
            ],
            evidence=[
                {
                    "title": "BOOM Live: Conflicting early social reports on local transport strike require official confirmation",
                    "publisher": "BOOM Live",
                    "url": "https://www.boomlive.in",
                    "published_date": "2026-12-10",
                    "stance": "supports",
                    "credibility_score": 0.84,
                    "relevance_score": 0.62,
                    "summary": "Preliminary union notices confirm partial route talks.",
                },
                {
                    "title": "Ministry of Railways Clarification: No nationwide rail shutdown; check NTES",
                    "publisher": "Ministry of Railways",
                    "url": "https://indianrailways.gov.in",
                    "published_date": "2026-12-11",
                    "stance": "contradicts",
                    "credibility_score": 0.96,
                    "relevance_score": 0.71,
                    "summary": "Train services continue operating normally nationwide.",
                },
            ],
            timeline=[
                {"date": "2026-12-10", "label": "BOOM Live", "type": "evidence_support", "detail": "Local route talks reported."},
                {"date": "2026-12-11", "label": "Ministry of Railways", "type": "evidence_contradict", "detail": "Nationwide shutdown denied."},
            ],
            explanation={
                "en": "Held for human review (Risk 58.0/100, Uncertainty 59%). Retrieved sources show conflicting information; moderator verification required before publication.",
                "te": "పరస్పర విరుద్ధ ఆధారాల కారణంగా మానవ మోడరేటర్ సమీక్ష కోసం నిలిపివేయబడింది (రిస్క్ 58.0/100).",
                "hi": "परस्पर विरोधी साक्ष्यों के कारण मानव मॉडरेटर समीक्षा के लिए रोका गया (जोखिम 58.0/100)।",
            },
            safeguards=["Uncertainty safeguard active: conflicting evidence never triggers automatic unreviewed deletion."],
            artifacts=[],
            raw_details={"channel": "web_compose"},
            published=False,
            moderation_status="pending_review",
            created_at=now - timedelta(hours=1),
        )

        db.add_all([r1, r2, r3, r4])
        db.commit()

        db.add(ModerationLog(
            analysis_id=r3.id,
            actor_name=mod.full_name,
            actor_role="moderator",
            previous_decision="ALLOW",
            new_decision="ALLOW",
            reason="Verified against official IMD yellow alert bulletin.",
        ))
        db.add(Appeal(
            analysis_id=r4.id,
            user_id=user.id,
            appellant_name=user.full_name,
            reason="My post refers to local bus union schedule talks only, not nationwide trains. Please review and publish with clarification.",
            status="open",
        ))
        db.commit()
