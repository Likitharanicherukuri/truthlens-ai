from fastapi.testclient import TestClient

from app.main import app


def test_full_api_and_engines():
    with TestClient(app) as client:
        # Health
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        # Dashboard stats
        st = client.get("/api/dashboard/stats")
        assert st.status_code == 200
        data = st.json()
        assert data["total_scans"] >= 4
        assert data["rag_sources_count"] >= 10
        assert data["model_metrics"]["accuracy"] > 0.7

        # Multilingual Text (English fake news contradicted by PIB Fact Check)
        t_fake = client.post("/api/analyze/text", json={
            "headline": "Free Laptops for Engineering Students",
            "text": "URGENT! Government announced free laptops for all engineering students click link immediately and share to 10 groups!",
            "prepublish": True,
        })
        assert t_fake.status_code == 200
        tf = t_fake.json()
        assert tf["decision"] == "BLOCK"
        assert tf["overall_risk_score"] >= 70
        assert len(tf["evidence"]) >= 1

        # Telugu credible news
        t_te = client.post("/api/analyze/text", json={
            "text": "భారత వాతావరణ శాఖ రాబోయే 48 గంటల్లో తేలికపాటి వర్షాలు కురిసే అవకాశం ఉందని తెలిపింది.",
            "prepublish": True,
        })
        assert t_te.status_code == 200
        te = t_te.json()
        assert te["language"] == "te"
        assert te["decision"] == "ALLOW"

        # Insufficient evidence uncertainty safeguard
        t_unc = client.post("/api/analyze/text", json={
            "text": "A neighborhood library hosted a quiet reading afternoon for volunteers on Maple Street.",
            "prepublish": False,
        })
        assert t_unc.status_code == 200
        tu = t_unc.json()
        assert tu["decision"] in ("ALLOW", "WARN", "HOLD")
        assert tu["decision"] != "BLOCK"

        # Phishing URL + SMS
        ph = client.post("/api/analyze/phishing", json={
            "url": "http://sbi-kyc-verify-account.xyz/login?otp=true",
            "message_text": "Your SBI KYC expired! Account blocked in 2 hours. Share OTP immediately.",
            "channel": "sms",
        })
        assert ph.status_code == 200
        assert ph.json()["decision"] == "BLOCK"
        assert ph.json()["overall_risk_score"] >= 75

        # Sample runners: payment, QR safe/scam, APK benign/suspicious, flood archive reuse, audio, video
        pay = client.post("/api/analyze/sample/payment_suspicious")
        assert pay.status_code == 200
        assert pay.json()["raw_details"]["detected_app"] == "PhonePe"
        assert "CANNOT independently confirm" in pay.json()["safeguards"][0]
        assert len(pay.json()["artifacts"]) >= 1

        qr_bad = client.post("/api/analyze/sample/qr_scam")
        assert qr_bad.status_code == 200
        assert qr_bad.json()["overall_risk_score"] >= 60

        qr_ok = client.post("/api/analyze/sample/qr_safe")
        assert qr_ok.status_code == 200
        assert qr_ok.json()["overall_risk_score"] < 30

        apk_bad = client.post("/api/analyze/sample/apk_suspicious")
        assert apk_bad.status_code == 200
        assert apk_bad.json()["decision"] == "BLOCK"
        assert len(apk_bad.json()["raw_details"]["permissions"]) >= 5

        apk_ok = client.post("/api/analyze/sample/apk_benign")
        assert apk_ok.status_code == 200
        assert apk_ok.json()["decision"] == "ALLOW"

        flood = client.post("/api/analyze/sample/flood_archive")
        assert flood.status_code == 200
        assert len(flood.json()["raw_details"]["image"]["reuse_matches"]) >= 1

        aud = client.post("/api/analyze/sample/audio_clip")
        assert aud.status_code == 200
        assert aud.json()["raw_details"]["audio"]["analyzed"] is True

        vid = client.post("/api/analyze/sample/video_clip")
        assert vid.status_code == 200
        assert vid.json()["raw_details"]["video"]["analyzed"] is True
        assert len(vid.json()["raw_details"]["video"]["keyframes"]) >= 2

        # Auth + Appeal + Moderator override
        login_mod = client.post("/api/auth/login", json={
            "email": "moderator@truthlens.ai",
            "password": "moderator123",
        })
        assert login_mod.status_code == 200
        mod_token = login_mod.json()["access_token"]

        appeal_res = client.post("/api/appeals", json={
            "analysis_id": tf["id"],
            "reason": "Testing appeal workflow from automated suite.",
        })
        assert appeal_res.status_code == 200

        override = client.post(
            f"/api/moderation/{tf['id']}/decision",
            json={"decision": "WARN", "note": "Reviewed by moderator during test."},
            headers={"Authorization": f"Bearer {mod_token}"},
        )
        assert override.status_code == 200
        assert override.json()["decision"] == "WARN"
