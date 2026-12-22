from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    preferred_language: str = Field(default="en")


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    preferred_language: str

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=8000)
    headline: Optional[str] = Field(default="")
    claimed_date: Optional[str] = Field(default="")
    source_url: Optional[str] = Field(default="")
    language: Optional[str] = Field(default="auto")
    prepublish: bool = Field(default=False)


class UrlAnalysisRequest(BaseModel):
    url: Optional[str] = Field(default="")
    message_text: Optional[str] = Field(default="")
    channel: Optional[str] = Field(default="sms")


class QrStringRequest(BaseModel):
    payload: str = Field(..., min_length=2, max_length=4000)
    expected_merchant: Optional[str] = Field(default="")


class ModerationDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(ALLOW|WARN|HOLD|BLOCK)$")
    note: str = Field(..., min_length=3, max_length=2000)


class AppealCreateRequest(BaseModel):
    analysis_id: int
    reason: str = Field(..., min_length=5, max_length=2000)
    appellant_name: Optional[str] = Field(default=None)


class AppealResolveRequest(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$")
    new_decision: Optional[str] = Field(default=None, pattern="^(ALLOW|WARN|HOLD|BLOCK)$")
    resolution_note: str = Field(..., min_length=3, max_length=2000)


class RagSourceCreateRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=280)
    publisher: str = Field(..., min_length=2, max_length=160)
    url: str = Field(..., min_length=6, max_length=500)
    language: str = Field(default="en")
    category: str = Field(default="fact_check")
    stance: str = Field(default="neutral", pattern="^(supports|contradicts|neutral|official_guidance)$")
    credibility_score: float = Field(default=0.85, ge=0.1, le=1.0)
    published_date: str = Field(..., min_length=4, max_length=32)
    summary: str = Field(..., min_length=10, max_length=3000)
    claim_keywords: str = Field(..., min_length=3, max_length=1000)


class AnalysisOut(BaseModel):
    id: int
    module: str
    title: str
    language: str
    input_summary: str
    overall_risk_score: float
    risk_level: str
    verdict: str
    decision: str
    confidence: float
    uncertainty: float
    module_scores: Dict[str, Any]
    findings: List[Dict[str, Any]]
    evidence: List[Dict[str, Any]]
    timeline: List[Dict[str, Any]]
    explanation: Dict[str, str]
    safeguards: List[str]
    artifacts: List[str]
    raw_details: Dict[str, Any]
    published: bool
    moderation_status: str
    moderator_note: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
