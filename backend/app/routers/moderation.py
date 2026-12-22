from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional, require_moderator
from ..database import AnalysisRecord, Appeal, ModerationLog, User, get_db
from ..schemas import AnalysisOut, AppealCreateRequest, AppealResolveRequest, ModerationDecisionRequest

router = APIRouter(prefix="/api", tags=["moderation"])


@router.get("/feed", response_model=List[AnalysisOut])
def get_published_feed(db: Session = Depends(get_db)):
    items = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.published == True)  # noqa: E712
        .order_by(AnalysisRecord.created_at.desc())
        .limit(40)
        .all()
    )
    return items


@router.get("/moderation/queue", response_model=List[AnalysisOut])
def get_moderation_queue(db: Session = Depends(get_db)):
    items = (
        db.query(AnalysisRecord)
        .filter(
            (AnalysisRecord.moderation_status.in_(["pending_review", "appealed"]))
            | (AnalysisRecord.decision.in_(["HOLD", "BLOCK"]))
        )
        .order_by(AnalysisRecord.created_at.desc())
        .limit(50)
        .all()
    )
    return items


@router.post("/moderation/{analysis_id}/decision", response_model=AnalysisOut)
def override_decision(
    analysis_id: int,
    payload: ModerationDecisionRequest,
    db: Session = Depends(get_db),
    mod: User = Depends(require_moderator),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")

    prev = rec.decision
    rec.decision = payload.decision
    rec.moderator_note = payload.note
    rec.reviewed_by = mod.full_name
    rec.reviewed_at = datetime.now(timezone.utc)
    rec.published = payload.decision in ("ALLOW", "WARN")
    rec.moderation_status = "approved" if rec.published else "rejected"

    db.add(ModerationLog(
        analysis_id=rec.id,
        actor_name=mod.full_name,
        actor_role=mod.role,
        previous_decision=prev,
        new_decision=payload.decision,
        reason=payload.note,
    ))
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/moderation/logs")
def get_moderation_logs(db: Session = Depends(get_db)):
    logs = db.query(ModerationLog).order_by(ModerationLog.created_at.desc()).limit(60).all()
    return [
        {
            "id": l.id,
            "analysis_id": l.analysis_id,
            "actor_name": l.actor_name,
            "actor_role": l.actor_role,
            "previous_decision": l.previous_decision,
            "new_decision": l.new_decision,
            "reason": l.reason,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.post("/appeals")
def create_appeal(
    payload: AppealCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_optional),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == payload.analysis_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    appeal = Appeal(
        analysis_id=rec.id,
        user_id=user.id if user else None,
        appellant_name=(user.full_name if user else (payload.appellant_name or "Platform User")),
        reason=payload.reason.strip(),
        status="open",
    )
    rec.moderation_status = "appealed"
    db.add(appeal)
    db.add(ModerationLog(
        analysis_id=rec.id,
        actor_name=appeal.appellant_name,
        actor_role=user.role if user else "user",
        previous_decision=rec.decision,
        new_decision=rec.decision,
        reason=f"Appeal submitted: {payload.reason.strip()}",
    ))
    db.commit()
    db.refresh(appeal)
    return {"id": appeal.id, "status": appeal.status, "message": "Appeal submitted for human moderator review."}


@router.get("/appeals")
def list_appeals(db: Session = Depends(get_db)):
    rows = db.query(Appeal).order_by(Appeal.created_at.desc()).limit(50).all()
    out = []
    for a in rows:
        rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == a.analysis_id).first()
        out.append({
            "id": a.id,
            "analysis_id": a.analysis_id,
            "analysis_title": rec.title if rec else "Deleted record",
            "current_decision": rec.decision if rec else "—",
            "appellant_name": a.appellant_name,
            "reason": a.reason,
            "status": a.status,
            "resolution_note": a.resolution_note,
            "resolved_by": a.resolved_by,
            "created_at": a.created_at.isoformat(),
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
        })
    return out


@router.post("/appeals/{appeal_id}/resolve")
def resolve_appeal(
    appeal_id: int,
    payload: AppealResolveRequest,
    db: Session = Depends(get_db),
    mod: User = Depends(require_moderator),
):
    appeal = db.query(Appeal).filter(Appeal.id == appeal_id).first()
    if not appeal:
        raise HTTPException(status_code=404, detail="Appeal not found.")
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == appeal.analysis_id).first()

    appeal.status = payload.status
    appeal.resolution_note = payload.resolution_note.strip()
    appeal.resolved_by = mod.full_name
    appeal.resolved_at = datetime.now(timezone.utc)

    if rec:
        prev = rec.decision
        target = payload.new_decision or ("ALLOW" if payload.status == "approved" else prev)
        rec.decision = target
        rec.published = target in ("ALLOW", "WARN")
        rec.moderation_status = "approved" if rec.published else "rejected"
        rec.moderator_note = payload.resolution_note.strip()
        rec.reviewed_by = mod.full_name
        rec.reviewed_at = datetime.now(timezone.utc)
        db.add(ModerationLog(
            analysis_id=rec.id,
            actor_name=mod.full_name,
            actor_role=mod.role,
            previous_decision=prev,
            new_decision=target,
            reason=f"Appeal {payload.status}: {payload.resolution_note.strip()}",
        ))
    db.commit()
    return {"id": appeal.id, "status": appeal.status, "message": f"Appeal {payload.status}."}
