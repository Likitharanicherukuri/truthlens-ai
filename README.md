# TRUTHLENS AI
**Intelligent Multimodal Fraud and Misinformation Detection System**

- **Institution:** Vignan's Institute of Engineering for Women (A)
- **Department:** Advanced Computer Science Engineering
- **Project Batch:** 17
- **Students:** Palla Revathi (23NM1A4439), Cherukuri Likitha Rani (23NM1A4407)
- **Supervisor:** Ms. J. Harini Nayana, Associate Professor
- **Project Type:** Application-Based (40%)
- **Mapped SDGs:** SDG 4 (Quality Education), SDG 8 (Decent Work and Economic Growth)

## Modules Implemented
1. **Multimodal Misinformation Lab** — English, Telugu (`తెలుగు`), Hindi (`हिन्दी`) + Tenglish/Hinglish text ML (`Char-Ngram TF-IDF + LogisticRegression`), FSDUF-inspired sentiment manipulation & uncertainty scoring, local hybrid RAG verification (PIB Fact Check, RBI, NPCI, IMD, CERT-In, AltNews, Factly, WHO, BOOM Live) with evidence citations & timeline, ELA image forensics with heatmap output, perceptual hash (`pHash`/`dHash`) old-media reuse detection, audio signal forensics (`FFmpeg`), and video keyframe/temporal forensics (`OpenCV`).
2. **Pre-Publication Moderation Gate** — Screens drafts *before* publication inside the platform (`ALLOW`, `WARN`, `HOLD`, `BLOCK`) with a verified published feed, moderator review queue, override controls, user appeal submission/resolution, and audit trail.
3. **Digital Payment Screenshot Forensics** — Tesseract OCR extraction (`PhonePe`, `Google Pay`, `Paytm`) of amount, UTR/reference ID, UPI ID, date, status + ELA tampering heatmap. Enforces explicit safeguard that screenshots **cannot** independently prove bank credit.
4. **QR Code Security Inspector** — Real `pyzbar` + `OpenCV` decoding, UPI payment-intent parsing (`pa`, `pn`, `am`, `mc`, `tn`), refund-scam & merchant sticker-swap mismatch checks, and URL phishing checks.
5. **Phishing URL & Scam Message Detector** — Lexical/domain heuristics (raw IP, punycode, suspicious TLD, brand impersonation, entropy, shorteners) + EN/TE/HI SMS & WhatsApp scam lures (fake KYC, OTP theft, lottery, electricity bill).
6. **Malicious APK Static Analyzer** — Real ZIP + `AndroidManifest.xml` (plain & binary AXML) inspection, dangerous permission matrix (`BIND_ACCESSIBILITY_SERVICE`, `READ_SMS`, `RECEIVE_SMS`, `REQUEST_INSTALL_PACKAGES`, `SYSTEM_ALERT_WINDOW`), `META-INF` signing cert checks, and embedded URL/IP extraction.

## Demo Accounts
- **Student User:** `student@truthlens.ai` / `truthlens123`
- **Moderator:** `moderator@truthlens.ai` / `moderator123`

## Quick Start (Local)
```bash
chmod +x start.sh
./start.sh
```
Or run manually:
- Backend: `cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Frontend: `cd frontend && npm run dev`
- Tests: `cd backend && PYTHONPATH=. .venv/bin/pytest -v tests/test_engines.py`

## Optional Environment Variables
Everything runs **100% offline locally**. Set `DATABASE_URL` for PostgreSQL (see `docker-compose.yml`), and optionally `VIRUSTOTAL_API_KEY`, `SAFE_BROWSING_API_KEY`, or `LLM_API_KEY` if extending with external cloud APIs.

## Public Real-Time Deployment (Desktop & Mobile PWA)
TRUTHLENS AI is packaged as a **single-URL installable Progressive Web App (PWA)** with mobile bottom navigation, camera QR/receipt capture, live 8-second dashboard sync, and shareable report deep links (`/?report=<id>`):

- **Option 1 — Render.com (Free HTTPS URL):** Push this repository to GitHub, connect it on Render, and it automatically detects [`render.yaml`](render.yaml) + [`Dockerfile`](Dockerfile) to serve both the API and React PWA on one public HTTPS URL.
- **Option 2 — Google Cloud Run:** Run `gcloud run deploy truthlens-ai --source . --allow-unauthenticated` inside this project folder.
- **Install on Phone / Desktop:** Once opened over HTTPS in Chrome/Safari/Edge, tap **Install App** (or **Add to Home Screen**) to use TRUTHLENS AI like a native mobile app.

## Research & Credibility Safeguards
- **Payment safeguard:** Screenshot forensics flags tampering/inconsistency indicators only; it cannot verify actual bank settlement.
- **Media safeguard:** Editing/ELA indicators alone do not prove misinformation without context and evidence.
- **Uncertainty safeguard:** Insufficient or conflicting evidence routes to `HOLD` / human review rather than blind automatic blocking.
