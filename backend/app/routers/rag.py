from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import MediaHashRecord, RagSource, get_db
from ..engines.rag_engine import retrieve_evidence
from ..schemas import RagSourceCreateRequest

router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.get("/sources")
def list_sources(
    q: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(RagSource)
    if language and language != "all":
        query = query.filter(RagSource.language == language)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            RagSource.title.ilike(like)
            | RagSource.summary.ilike(like)
            | RagSource.claim_keywords.ilike(like)
            | RagSource.publisher.ilike(like)
        )
    rows = query.order_by(RagSource.published_date.desc()).all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "publisher": s.publisher,
            "url": s.url,
            "language": s.language,
            "category": s.category,
            "stance": s.stance,
            "credibility_score": s.credibility_score,
            "published_date": s.published_date,
            "summary": s.summary,
            "claim_keywords": s.claim_keywords,
        }
        for s in rows
    ]


@router.post("/sources")
def add_source(payload: RagSourceCreateRequest, db: Session = Depends(get_db)):
    src = RagSource(**payload.model_dump())
    db.add(src)
    db.commit()
    db.refresh(src)
    return {"id": src.id, "title": src.title, "message": "Trusted source added to RAG knowledge base."}


@router.get("/search")
def search_rag(q: str = Query(..., min_length=2), db: Session = Depends(get_db)):
    return retrieve_evidence(db, text=q)


@router.get("/media-hashes")
def list_media_hashes(db: Session = Depends(get_db)):
    rows = db.query(MediaHashRecord).order_by(MediaHashRecord.event_date.desc()).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "event_date": m.event_date,
            "source": m.source,
            "context": m.context,
            "phash": m.phash,
            "dhash": m.dhash,
            "category": m.category,
        }
        for m in rows
    ]
