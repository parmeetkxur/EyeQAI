"""Pydantic schemas for detection metrics, sessions, events, and health."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


DetectionStatus = Literal["FOCUSED", "DROWSY", "INATTENTIVE"]
HeadDirection = Literal["LEFT", "CENTER", "RIGHT"]


class DetectionMetrics(BaseModel):
    session_id: Optional[str] = None
    status: DetectionStatus = "FOCUSED"
    ear: float = 0.0
    mar: float = 0.0
    yaw: float = 0.0
    head_direction: HeadDirection = "CENTER"
    eye_state: str = "unknown"
    eye_conf: float = 0.0
    attention_score: int = Field(default=100, ge=0, le=100)
    face_detected: bool = False
    fps: float = 0.0
    timestamp: float


class DetectionEvent(BaseModel):
    time: str
    timestamp: float
    status: DetectionStatus
    ear: float
    mar: float = 0.0
    yaw: float
    score: int = Field(ge=0, le=100)


class LogsResponse(BaseModel):
    events: List[DetectionEvent]
    total: int


class SessionSummary(BaseModel):
    focused: int = 0
    drowsy: int = 0
    inattentive: int = 0
    total: int = 0
    avg_score: float = 100.0
    focused_seconds: float = 0.0
    drowsy_seconds: float = 0.0
    inattentive_seconds: float = 0.0
    duration_seconds: float = 0.0


class SessionCreateResponse(BaseModel):
    session_id: str
    created_at: float
    ws_path: str


class SessionStopResponse(BaseModel):
    session_id: str
    stopped: bool
    summary: SessionSummary


class HealthResponse(BaseModel):
    status: str
    version: str
    model_loaded: bool
    device: str
    active_sessions: int
    uptime: float
