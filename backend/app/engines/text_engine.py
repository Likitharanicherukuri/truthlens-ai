import json
import pickle
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.pipeline import Pipeline

from ..config import MODEL_DIR
from .language import analyze_sentiment_manipulation, detect_language

# Balanced curated training corpus (EN / TE / HI) — 0 = credible/authentic, 1 = fake/scam/misleading
TRAINING_SAMPLES = [
    # Credible / Real (0)
    ("The Reserve Bank of India kept the repo rate unchanged following the monetary policy committee review meeting.", 0),
    ("According to the official press release, ISRO completed the satellite deployment sequence successfully on schedule.", 0),
    ("The India Meteorological Department issued a yellow alert for moderate coastal rainfall over the next 48 hours.", 0),
    ("Vignan University announced semester examination schedules on its official academic portal for registered students.", 0),
    ("NPCI reiterated in an advisory that users never need to enter their UPI PIN to receive money into their bank account.", 0),
    ("The Ministry of Health published annual vaccination coverage statistics verified by state health departments.", 0),
    ("Scientists reported peer-reviewed observations on urban heat island mitigation using reflective roof coatings.", 0),
    ("Local municipal authorities completed drainage maintenance ahead of the monsoon season in two wards.", 0),
    ("Cybercrime portal guidelines advise citizens to report suspected financial fraud promptly via helpline 1930.", 0),
    ("The state education board confirmed that results will be accessible only through its authorized website.", 0),
    ("Research teams evaluated multimodal transformers on public benchmark datasets using macro F1 and accuracy.", 0),
    ("Your scheduled library book return date is Friday; please visit the desk during regular working hours.", 0),
    ("Public transit services will operate on revised morning timings due to scheduled track maintenance work.", 0),
    ("Official railway notice states platform changes will be displayed live on station indicator boards.", 0),
    ("Agricultural officers recommended soil moisture testing before applying fertilizer during the kharif cycle.", 0),
    ("भारतीय रिजर्व बैंक ने आधिकारिक बयान जारी कर कहा कि नागरिक किसी से अपना ओटीपी या यूपीआई पिन साझा न करें।", 0),
    ("मौसम विभाग ने अगले दो दिनों में तटीय क्षेत्रों में मध्यम बारिश का अनुमान जताया है।", 0),
    ("విద్యార్థుల పరీక్షల తేదీలు విశ్వవిద్యాలయం అధికారిక వెబ్‌సైట్‌లో మాత్రమే విడుదల చేయబడ్డాయి.", 0),
    ("ఆర్బీఐ అధికారిక ప్రకటన ప్రకారం డబ్బు స్వీకరించడానికి యూపీఐ పిన్ ఎంటర్ చేయాల్సిన అవసరం లేదు.", 0),
    ("ప్రభుత్వ పాఠశాలల్లో మధ్యాహ్న భోజన పథకం వివరాలు జిల్లా విద్యా శాఖ నివేదికలో ప్రచురించబడ్డాయి.", 0),
    ("The hospital published revised outpatient timings and emergency contact numbers for weekend services.", 0),
    ("University researchers presented reproducible evaluation metrics comparing baseline classifiers across three splits.", 0),
    ("The telecom regulator issued a consultation paper inviting public feedback on spam call filtering standards.", 0),
    ("Meteorological satellite imagery shows a low-pressure system moving gradually eastward across the bay.", 0),
    ("State power utility clarified billing updates are sent only through registered consumer portal notifications.", 0),
    ("Digital literacy workshops help students inspect image provenance and verify claims with reliable references.", 0),
    ("The central bank reminded merchants to reconcile incoming UPI credits directly inside their bank statement.", 0),
    ("National highway maintenance teams announced partial lane diversions for bridge inspection next Tuesday.", 0),
    ("భారత వాతావరణ శాఖ రాబోయే 48 గంటల్లో తేలికపాటి వర్షాలు కురిసే అవకాశం ఉందని తెలిపింది.", 0),
    ("आधिकारिक प्रेस विज्ञप्ति के अनुसार परीक्षा परिणाम केवल निर्धारित सरकारी पोर्टल पर उपलब्ध होंगे।", 0),

    # Fake / Misleading / Scam (1)
    ("URGENT! Government announced free laptops for all engineering students click link immediately and share to 10 groups!", 1),
    ("BREAKING SHOCKING: RBI banned all 500 rupee notes starting tonight forward this to everyone before it gets deleted!", 1),
    ("Congratulations! You won Rs 25,00,000 in KBC lucky draw lottery. Send OTP and processing fee to claim prize now.", 1),
    ("Your SBI bank account KYC expired today! Account will be blocked within 2 hours update PAN link immediately.", 1),
    ("Drink boiled garlic water twice daily to cure all diseases 100% guaranteed secret doctors won't tell you!", 1),
    ("Massive earthquake predicted tomorrow morning at 4 AM confirmed by NASA share fast to save your family!", 1),
    ("Your electricity power will be disconnected tonight at 9 PM because previous bill unpaid call officer immediately.", 1),
    ("Scan this QR code right now to receive instant Rs 5000 cashback refund directly into your PhonePe account!", 1),
    ("Part-time work from home Telegram task earn Rs 8000 daily guaranteed double your investment in 24 hours.", 1),
    ("ALERT: CBI customs seized illegal parcel with your Aadhaar pay fine immediately to avoid digital arrest!", 1),
    ("Free 5G recharge worth Rs 799 for every Indian user claim before midnight by forwarding to 15 WhatsApp contacts!", 1),
    ("Secret leaked video shows celebrity secretly arrested media won't show this click now before deleted!", 1),
    ("UNBELIEVABLE miracle pill melts 20 kg in 7 days 100% real doctors shocked limited time offer!", 1),
    ("Verify your Paytm UPI PIN immediately on this link to prevent permanent wallet suspension today.", 1),
    ("Breaking news all banks closing permanently for 10 days withdraw all cash immediately viral warning!", 1),
    ("బ్రేకింగ్! ఇంజనీరింగ్ విద్యార్థులందరికీ ప్రభుత్వం ఉచిత ల్యాప్‌టాప్ ఇస్తోంది వెంటనే లింక్ క్లిక్ చేసి 10 గ్రూపులకు షేర్ చేయండి!", 1),
    ("అర్జెంట్ హెచ్చరిక: మీ బ్యాంక్ ఖాతా కేవైసీ గడువు ముగిసింది వెంటనే ఓటీపీ పంపకపోతే ఖాతా బ్లాక్ అవుతుంది!", 1),
    ("కంగ్రాట్స్! మీరు లాటరీలో 25 లక్షలు గెలుచుకున్నారు బహుమతి పొందడానికి వెంటనే ఈ క్యూఆర్ కోడ్ స్కాన్ చేయండి!", 1),
    ("వెంటనే షేర్ చేయండి: రేపు ఉదయం భారీ భూకంపం వస్తుందని నాసా ప్రకటించింది!", 1),
    ("ఫ్రీ రీఛార్జ్ ఆఫర్ అందరికీ రూ.799 ఉచితం ఇప్పుడే ఈ లింక్ క్లిక్ చేయండి!", 1),
    ("ब्रेकिंग न्यूज! सरकार सभी छात्रों को मुफ्त लैपटॉप दे रही है तुरंत लिंक क्लिक करें और 10 ग्रुप में शेयर करें!", 1),
    ("अर्जेंट चेतावनी: आपका बैंक खाता केवाईसी बिना आज बंद हो जाएगा तुरंत ओटीपी और लिंक पर अपडेट करें!", 1),
    ("बधाई हो आप लॉटरी में 25 लाख जीते हैं इनाम पाने के लिए अभी फीस ट्रांसफर करें!", 1),
    ("आपका बिजली बिल बकाया है आज रात लाइन कट जाएगी तुरंत नीचे दिए नंबर पर कॉल करें!", 1),
    ("इस क्यूआर कोड को स्कैन करते ही आपके खाते में 5000 रुपये कैशबैक रिफंड आ जाएगा!", 1),
    ("Share fast! Drinking salt water cures viral infection 100% confirmed secret WhatsApp forward!", 1),
    ("URGENT: All UPI payments will be charged 18% GST from tomorrow forward immediately!", 1),
    ("Claim your Rs 10000 PM free subsidy scheme today enter Aadhaar OTP on this portal!", 1),
    ("Exclusive viral shock: bridge collapsed today using old flood video caption fake emergency alert!", 1),
    ("Download this updated bank reward APK file now to unlock instant Rs 15000 bonus!", 1),
]

MODEL_PATH = MODEL_DIR / "multilingual_text_clf.pkl"
METRICS_PATH = MODEL_DIR / "multilingual_text_metrics.json"


def _train_or_load() -> Tuple[Pipeline, Dict]:
    if MODEL_PATH.exists() and METRICS_PATH.exists():
        try:
            with open(MODEL_PATH, "rb") as f:
                model = pickle.load(f)
            with open(METRICS_PATH, "r", encoding="utf-8") as f:
                metrics = json.load(f)
            return model, metrics
        except Exception:
            pass

    texts = [t for t, _ in TRAINING_SAMPLES]
    labels = np.array([y for _, y in TRAINING_SAMPLES])

    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            max_features=12000,
        )),
        ("clf", LogisticRegression(C=2.2, max_iter=1000, class_weight="balanced")),
    ])

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    preds = cross_val_predict(pipe, texts, labels, cv=cv)
    metrics = {
        "model": "Char-Ngram TF-IDF + LogisticRegression (EN/TE/HI)",
        "samples": int(len(texts)),
        "cv_folds": 5,
        "accuracy": round(float(accuracy_score(labels, preds)), 4),
        "macro_f1": round(float(f1_score(labels, preds, average="macro")), 4),
        "note": "Baseline academic classifier trained on curated EN/TE/HI demo corpus; extend with LIAR/Weibo/IndicFake for full benchmark evaluation.",
    }

    pipe.fit(texts, labels)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(pipe, f)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    return pipe, metrics


_MODEL, _METRICS = _train_or_load()


def get_model_metrics() -> Dict:
    return _METRICS


def analyze_text(text: str, headline: str = "", language_hint: str = "auto") -> Dict:
    """Analyze text for misinformation / scam probability, language, and sentiment manipulation."""
    combined = f"{headline.strip()}. {text.strip()}" if headline and headline.strip() else text.strip()
    detected_code, detected_label, script_ratios = detect_language(combined)
    lang_code = detected_code if (not language_hint or language_hint == "auto") else language_hint

    proba = _MODEL.predict_proba([combined])[0]
    ml_fake_prob = float(proba[1])  # 0..1
    ml_risk_score = round(ml_fake_prob * 100.0, 1)

    sentiment = analyze_sentiment_manipulation(combined, lang_code)
    sent_score = sentiment["sentiment_manipulation_score"]

    # FSDUF-inspired combined linguistic score (factual/ML signal + sentiment manipulation)
    text_risk = round(min(100.0, ml_risk_score * 0.68 + sent_score * 0.32), 1)

    return {
        "language": lang_code,
        "detected_language": detected_code,
        "language_label": detected_label,
        "script_ratios": script_ratios,
        "ml_fake_probability": round(ml_fake_prob, 4),
        "ml_risk_score": ml_risk_score,
        "sentiment": sentiment,
        "text_risk_score": text_risk,
        "model_info": _METRICS["model"],
        "word_count": len(combined.split()),
        "char_count": len(combined),
    }
