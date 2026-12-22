from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from .config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(160), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), default="user", nullable=False)  # "user" | "moderator"
    preferred_language = Column(String(16), default="en", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    analyses = relationship("AnalysisRecord", back_populates="user")


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    module = Column(String(64), index=True, nullable=False)
    # module: "multimodal" | "prepublish" | "payment" | "qr" | "phishing" | "apk"
    title = Column(String(240), nullable=False)
    language = Column(String(16), default="en", nullable=False)
    input_summary = Column(Text, nullable=False)
    input_payload = Column(JSON, default=dict)

    overall_risk_score = Column(Float, nullable=False)  # 0..100
    risk_level = Column(String(32), nullable=False)  # LOW | MEDIUM | HIGH | CRITICAL
    verdict = Column(String(64), nullable=False)
    # e.g., REAL / SUPPORTED, FAKE / CONTRADICTED, MISLEADING, INSUFFICIENT_EVIDENCE, SUSPICIOUS, HIGH_RISK
    decision = Column(String(32), nullable=False)  # ALLOW | WARN | HOLD | BLOCK
    confidence = Column(Float, nullable=False)  # 0..1
    uncertainty = Column(Float, nullable=False)  # 0..1

    module_scores = Column(JSON, default=dict)
    findings = Column(JSON, default=list)
    evidence = Column(JSON, default=list)
    timeline = Column(JSON, default=list)
    explanation = Column(JSON, default=dict)  # {"en": ..., "te": ..., "hi": ...}
    safeguards = Column(JSON, default=list)
    artifacts = Column(JSON, default=list)  # ["/api/artifacts/..."]
    raw_details = Column(JSON, default=dict)

    published = Column(Boolean, default=False, nullable=False)
    moderation_status = Column(String(32), default="auto", nullable=False)
    # "auto" | "pending_review" | "approved" | "rejected" | "appealed"
    moderator_note = Column(Text, nullable=True)
    reviewed_by = Column(String(160), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=utcnow, nullable=False)

    user = relationship("User", back_populates="analyses")
    appeals = relationship("Appeal", back_populates="analysis")


class ModerationLog(Base):
    __tablename__ = "moderation_logs"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_records.id"), nullable=False)
    actor_name = Column(String(160), nullable=False)
    actor_role = Column(String(32), nullable=False)
    previous_decision = Column(String(32), nullable=True)
    new_decision = Column(String(32), nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Appeal(Base):
    __tablename__ = "appeals"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analysis_records.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    appellant_name = Column(String(160), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(32), default="open", nullable=False)  # open | approved | rejected
    resolution_note = Column(Text, nullable=True)
    resolved_by = Column(String(160), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    analysis = relationship("AnalysisRecord", back_populates="appeals")


class RagSource(Base):
    __tablename__ = "rag_sources"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(280), nullable=False)
    publisher = Column(String(160), nullable=False)
    url = Column(String(500), nullable=False)
    language = Column(String(16), default="en", nullable=False)
    category = Column(String(64), default="fact_check", nullable=False)
    stance = Column(String(32), default="neutral", nullable=False)
    # "supports" | "contradicts" | "neutral" | "official_guidance"
    credibility_score = Column(Float, default=0.9, nullable=False)  # 0..1
    published_date = Column(String(32), nullable=False)
    summary = Column(Text, nullable=False)
    claim_keywords = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class MediaHashRecord(Base):
    __tablename__ = "media_hash_records"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(240), nullable=False)
    event_date = Column(String(32), nullable=False)
    source = Column(String(240), nullable=False)
    context = Column(Text, nullable=False)
    phash = Column(String(64), index=True, nullable=False)
    dhash = Column(String(64), index=True, nullable=False)
    category = Column(String(64), default="news_archive", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
