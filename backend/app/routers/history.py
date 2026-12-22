from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import AnalysisRecord, Appeal, MediaHashRecord, RagSource, get_db
from ..engines.text_engine import get_model_metrics
from ..schemas import AnalysisOut

router = APIRouter(prefix="/api", tags=["history"])


@router.get("/dashboard/stats")
def dashboard_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(AnalysisRecord.id)).scalar() or 0
    avg_risk = db.query(func.avg(AnalysisRecord.overall_risk_score)).scalar() or 0.0

    decision_counts = {
        d: (db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.decision == d).scalar() or 0)
        for d in ("ALLOW", "WARN", "HOLD", "BLOCK")
    }
    module_counts = {
        m: (db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.module == m).scalar() or 0)
        for m in ("multimodal", "prepublish", "payment", "qr", "phishing", "apk")
    }
    open_appeals = db.query(func.count(Appeal.id)).filter(Appeal.status == "open").scalar() or 0
    pending_mod = db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.moderation_status.in_(["pending_review", "appealed"])).scalar() or 0
    rag_count = db.query(func.count(RagSource.id)).scalar() or 0
    media_hashes = db.query(func.count(MediaHashRecord.id)).scalar() or 0

    recent = db.query(AnalysisRecord).order_by(AnalysisRecord.created_at.desc()).limit(6).all()

    return {
        "total_scans": int(total),
        "average_risk_score": round(float(avg_risk), 1),
        "decision_counts": decision_counts,
        "module_counts": module_counts,
        "open_appeals": int(open_appeals),
        "pending_moderation": int(pending_mod),
        "rag_sources_count": int(rag_count),
        "archived_media_hashes": int(media_hashes),
        "model_metrics": get_model_metrics(),
        "recent": [AnalysisOut.model_validate(r).model_dump() for r in recent],
    }


@router.get("/history", response_model=List[AnalysisOut])
def get_history(
    module: Optional[str] = Query(default=None),
    decision: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=60, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(AnalysisRecord)
    if module and module != "all":
        query = query.filter(AnalysisRecord.module == module)
    if decision and decision != "all":
        query = query.filter(AnalysisRecord.decision == decision)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(AnalysisRecord.title.ilike(like) | AnalysisRecord.input_summary.ilike(like))
    return query.order_by(AnalysisRecord.created_at.desc()).limit(limit).all()


@router.get("/history/{analysis_id}", response_model=AnalysisOut)
def get_history_item(analysis_id: int, db: Session = Depends(get_db)):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return rec


@router.delete("/history/{analysis_id}")
def delete_history_item(analysis_id: int, db: Session = Depends(get_db)):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    db.delete(rec)
    db.commit()
    return {"deleted": True, "id": analysis_id}
