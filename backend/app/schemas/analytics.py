"""Pydantic schemas for persisted monitoring sessions and analytics."""

from typing import List, Optional
from pydantic import BaseModel

from app.schemas.detection import DetectionEvent


class SessionRecordResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    start_time: str
    end_time: Optional[str] = None
    duration_seconds: float
    avg_attention_score: float
    focused_seconds: float
    drowsy_seconds: float
    inattentive_seconds: float
    total_events: int


class SessionHistoryResponse(BaseModel):
    sessions: List[SessionRecordResponse]


class SessionDetailResponse(BaseModel):
    session: SessionRecordResponse
    events: List[DetectionEvent]
