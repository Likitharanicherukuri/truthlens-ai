# TRUTHLENS AI
**Intelligent Multimodal Fraud and Misinformation Detection Platform**

TRUTHLENS AI is a full-stack, public-ready web and mobile Progressive Web App (PWA) for verifying digital content, detecting online fraud, and screening submissions before publication across **English, Telugu (`తెలుగు`), and Hindi (`हिन्दी`)**.

## Core Modules
1. **Multimodal Misinformation Lab** — Multilingual text classification (`Char-Ngram TF-IDF + LogisticRegression`), sentiment manipulation & uncertainty estimation, local hybrid RAG verification (PIB Fact Check, RBI, NPCI, IMD, CERT-In, AltNews, Factly, WHO, BOOM Live) with evidence citations & timeline, ELA image forensics with heatmap output, perceptual hash (`pHash`/`dHash`) old-media reuse detection, audio signal forensics (`FFmpeg`), and video keyframe/temporal forensics (`OpenCV`).
2. **Pre-Publication Verification Gate** — Screens drafts *before* publication (`ALLOW`, `WARN`, `HOLD`, `BLOCK`) with a verified published feed, moderator review queue, override controls, user appeal submission/resolution, and full audit log.
3. **Digital Payment Screenshot Forensics** — Tesseract OCR extraction (`PhonePe`, `Google Pay`, `Paytm`) of amount, UTR/reference ID, UPI ID, date, and status + ELA tampering heatmap. Always notes that screenshots **cannot** independently prove bank credit.
4. **QR Code Security Inspector** — Real `pyzbar` + `OpenCV` decoding, UPI payment-intent parsing (`pa`, `pn`, `am`, `mc`, `tn`), refund-scam & merchant sticker-swap mismatch checks, URL phishing checks, and direct mobile camera capture.
5. **Phishing URL & Scam Message Detector** — Lexical/domain heuristics (raw IP, punycode, suspicious TLD, brand impersonation, entropy, shorteners) + EN/TE/HI SMS & WhatsApp scam lures (fake KYC, OTP theft, lottery, electricity bill).
6. **Malicious APK Static Analyzer** — Real ZIP + `AndroidManifest.xml` (plain & binary AXML) inspection, dangerous permission matrix (`BIND_ACCESSIBILITY_SERVICE`, `READ_SMS`, `RECEIVE_SMS`, `REQUEST_INSTALL_PACKAGES`, `SYSTEM_ALERT_WINDOW`), `META-INF` signing cert checks, and embedded URL/IP extraction.

## Features for Public Desktop & Mobile Use
- Installable **Progressive Web App (PWA)** for Android, iOS, and Desktop (`manifest.json`, `icon.svg`, `sw.js`).
- Mobile bottom navigation bar (`Home`, `Verify`, `Gate`, `QR`, `More`) + slide-out drawer.
- Direct mobile camera capture (`capture="environment"`) for QR codes and payment receipts.
- **Live Sync** real-time refresh toggle and shareable report links (`/?report=<id>`).
- Standard **Sign In / Create Account** authentication with role-based moderator controls.

## Quick Start (Local)
```bash
chmod +x start.sh
./start.sh
```
Or run manually:
- Backend: `cd backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Frontend: `cd frontend && npm run dev`
- Tests: `cd backend && PYTHONPATH=. .venv/bin/pytest -v tests/test_engines.py`

## Public Real-Time Deployment
TRUTHLENS AI is packaged as a **single-URL production container** serving both the API and React PWA:
- **Render.com:** Connect this repository as a Blueprint — automatically uses [`render.yaml`](render.yaml) and [`Dockerfile`](Dockerfile).
- **Google Cloud Run:** `gcloud run deploy truthlens-ai --source . --allow-unauthenticated`
- **Install on Phone / Desktop:** Open the live HTTPS URL in Chrome/Safari/Edge and tap **Install App** (or **Add to Home Screen**).

## Optional Environment Variables
Everything runs locally out of the box. Set `DATABASE_URL` for PostgreSQL (see [`docker-compose.yml`](docker-compose.yml)), `JWT_SECRET` for production token signing, and optionally `VIRUSTOTAL_API_KEY`, `SAFE_BROWSING_API_KEY`, or `LLM_API_KEY`.

## Credibility Safeguards
- **Payment safeguard:** Screenshot forensics flags tampering/inconsistency indicators only; it cannot verify actual bank settlement.
- **Media safeguard:** Editing/ELA indicators alone do not prove misinformation without context and evidence.
- **Uncertainty safeguard:** Insufficient or conflicting evidence routes to `HOLD` / human review rather than blind automatic blocking.
