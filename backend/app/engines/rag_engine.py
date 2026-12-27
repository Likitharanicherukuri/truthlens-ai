import re
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..database import RagSource

STOPWORDS = {
    "the", "is", "are", "was", "were", "a", "an", "of", "to", "in", "for", "on",
    "with", "and", "or", "that", "this", "it", "be", "by", "as", "at", "from",
    "has", "have", "had", "will", "would", "can", "could", "all", "new", "more",
    "about", "after", "been", "into", "over", "says", "said", "please", "share",
    "official", "notice", "morning", "evening", "sunday", "monday", "today",
    "tomorrow", "services", "service", "according", "report", "reports",
    "announced", "statement", "update", "updates", "work", "works", "area",
}

YEAR_RE = re.compile(r"\b(20\d{2})\b")
DATE_ISO_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
ADVISORY_NEGATION_RE = re.compile(
    r"\b(never|do not|don't|avoid|refuse|no need to|reminded|reminder|advised|advisory|caution|warning against|beware)\b.{0,60}\b(share|enter|send|scan|disclose|give|pay|click)\b",
    re.IGNORECASE,
)


def extract_claims(text: str, headline: str = "") -> List[str]:
    """Extract factual claim candidates from headline and body text."""
    combined = f"{headline.strip()}. {text.strip()}" if headline and headline.strip() else text.strip()
    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+|\n+", combined) if len(p.strip()) >= 14]
    if not parts and combined.strip():
        parts = [combined.strip()]
    # Prioritize sentences with numbers, official nouns, dates, or action verbs
    scored = []
    for p in parts:
        bonus = 0
        if re.search(r"\d", p):
            bonus += 2
        if re.search(r"\b(government|ministry|rbi|npci|sbi|who|bank|free|banned|announced|scheme|vaccine|earthquake|flood|laptop|upi|kyc)\b", p, re.I):
            bonus += 2
        if any(ch in p for ch in "ప్రభుత్వం ఉచితం బ్యాంక్ భూకంపం వరద सरकार मुफ्त बैंक भूकंप बाढ़"):
            bonus += 2
        scored.append((bonus, p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [s[1][:260] for s in scored[:4]]


def _keyword_overlap(query: str, target_keywords: str, summary: str) -> tuple:
    q_tokens = {t for t in re.findall(r"[\w\u0C00-\u0C7F\u0900-\u097F]{2,}", query.lower()) if t not in STOPWORDS}
    k_tokens = {t.strip().lower() for t in re.split(r"[,;/\s]+", target_keywords) if len(t.strip()) >= 2 and t.strip().lower() not in STOPWORDS}
    s_tokens = {t for t in re.findall(r"[\w\u0C00-\u0C7F\u0900-\u097F]{2,}", summary.lower()) if t not in STOPWORDS}
    if not q_tokens:
        return 0.0, 0
    kw_hits = len(q_tokens & k_tokens)
    sum_hits = len(q_tokens & s_tokens)
    partial = 0
    for qt in q_tokens:
        if qt not in k_tokens and any((qt in kt or kt in qt) for kt in k_tokens if len(kt) >= 4 and len(qt) >= 4):
            partial += 0.5
    score = min(1.0, (kw_hits * 0.28) + (partial * 0.14) + (sum_hits / max(len(q_tokens), 1)) * 0.35)
    return score, kw_hits


def _extract_year(date_str: str) -> Optional[int]:
    if not date_str:
        return None
    m = YEAR_RE.search(date_str)
    return int(m.group(1)) if m else None


def retrieve_evidence(
    db: Session,
    text: str,
    headline: str = "",
    claimed_date: str = "",
    top_k: int = 4,
) -> Dict:
    """
    Hybrid TF-IDF + keyword RAG retrieval with credibility weighting,
    supporting vs contradicting stance evaluation, timeline mismatch checks,
    and explicit uncertainty / Insufficient Evidence detection.
    """
    sources: List[RagSource] = db.query(RagSource).all()
    claims = extract_claims(text, headline)
    query = f"{headline} {text}".strip()

    if not sources or not query:
        return {
            "claims": claims,
            "evidence": [],
            "timeline": [],
            "stance_summary": "insufficient",
            "rag_risk_score": 50.0,
            "evidence_strength": 0.0,
            "has_sufficient_evidence": False,
            "conflicting_evidence": False,
        }

    is_defensive_advisory = bool(ADVISORY_NEGATION_RE.search(query))

    corpus = [f"{s.title} {s.claim_keywords} {s.summary} {s.publisher}" for s in sources]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)[\w\u0C00-\u0C7F\u0900-\u097F]{2,}")
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus + [query])
        sims = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()
    except Exception:
        sims = np.zeros(len(sources))

    ranked = []
    for idx, src in enumerate(sources):
        kw_score, kw_hits = _keyword_overlap(query, src.claim_keywords, f"{src.title} {src.summary}")
        combined = float(sims[idx]) * 0.56 + kw_score * 0.44
        weighted = combined * (0.65 + 0.35 * float(src.credibility_score))
        # Require meaningful topical match (avoid 1-word collisions on generic words like "schedule")
        if (weighted >= 0.22 and (kw_hits >= 2 or float(sims[idx]) >= 0.14)) or (kw_score >= 0.42 and kw_hits >= 2):
            ranked.append((weighted, combined, src))

    ranked.sort(key=lambda x: x[0], reverse=True)
    selected = ranked[:top_k]

    evidence_items = []
    supports_weight = 0.0
    contradicts_weight = 0.0
    timeline: List[Dict] = []

    claimed_year = _extract_year(claimed_date) or _extract_year(query)
    if claimed_date:
        timeline.append({
            "date": claimed_date,
            "label": "Submitted Claim Date",
            "type": "claim",
            "detail": f"Content claims event occurred on/around {claimed_date}.",
        })
    elif claimed_year:
        timeline.append({
            "date": str(claimed_year),
            "label": "Year Referenced in Claim",
            "type": "claim",
            "detail": f"Extracted reference year {claimed_year} from submitted text.",
        })

    date_mismatch = False
    for weighted, raw_sim, src in selected:
        stance = src.stance
        effective_stance = stance
        if stance == "official_guidance" and is_defensive_advisory:
            effective_stance = "supports"

        item = {
            "source_id": src.id,
            "title": src.title,
            "publisher": src.publisher,
            "url": src.url,
            "published_date": src.published_date,
            "language": src.language,
            "category": src.category,
            "stance": effective_stance,
            "credibility_score": round(float(src.credibility_score), 2),
            "relevance_score": round(min(1.0, float(weighted)), 3),
            "summary": src.summary,
        }
        evidence_items.append(item)

        if effective_stance == "supports":
            supports_weight += weighted
        elif stance == "contradicts":
            contradicts_weight += weighted
        elif stance == "official_guidance":
            # Only treat safety guidance as contradicting when text looks like a lure, not a defensive warning
            contradicts_weight += weighted * 0.65

        src_year = _extract_year(src.published_date)
        timeline.append({
            "date": src.published_date,
            "label": src.publisher,
            "type": "evidence_contradict" if effective_stance in ("contradicts", "official_guidance") else "evidence_support",
            "detail": f"{src.title} ({effective_stance.replace('_', ' ')})",
        })
        if claimed_year and src_year and abs(claimed_year - src_year) >= 2 and weighted >= 0.25:
            date_mismatch = True

    if date_mismatch:
        timeline.append({
            "date": datetime.now().strftime("%Y-%m-%d"),
            "label": "Timeline Discrepancy Detected",
            "type": "alert",
            "detail": "Claim date differs significantly from dated source evidence (possible old-news reuse).",
        })

    timeline.sort(key=lambda t: t["date"])

    top_rel = evidence_items[0]["relevance_score"] if evidence_items else 0.0
    conflicting = supports_weight >= 0.22 and contradicts_weight >= 0.22
    has_sufficient = len(evidence_items) > 0 and top_rel >= 0.22

    if not has_sufficient:
        stance_summary = "insufficient"
        rag_risk = 50.0  # neutral uncertainty prior
    elif conflicting:
        stance_summary = "conflicting"
        rag_risk = 58.0
    elif contradicts_weight > supports_weight * 1.15:
        stance_summary = "contradicted"
        rag_risk = min(96.0, 66.0 + top_rel * 42.0 + (8.0 if date_mismatch else 0.0))
    elif supports_weight > contradicts_weight * 1.15:
        stance_summary = "supported"
        rag_risk = max(8.0, 26.0 - top_rel * 22.0)
    else:
        stance_summary = "insufficient"
        rag_risk = 50.0

    evidence_strength = round(min(1.0, top_rel * 1.65 + (0.12 if len(evidence_items) >= 2 else 0.0)), 3)

    return {
        "claims": claims,
        "evidence": evidence_items,
        "timeline": timeline,
        "stance_summary": stance_summary,
        "rag_risk_score": round(rag_risk, 1),
        "evidence_strength": evidence_strength,
        "has_sufficient_evidence": has_sufficient,
        "conflicting_evidence": conflicting,
        "date_mismatch": date_mismatch,
    }
