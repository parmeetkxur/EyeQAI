"""Historical analytics endpoints backed by MongoDB."""

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_user, get_db
from app.db.mongodb import MongoDatabase
from app.schemas.analytics import (
    SessionDetailResponse,
    SessionHistoryResponse,
    SessionRecordResponse,
)
from app.schemas.detection import DetectionEvent
from app.services.persistence import get_user_session_detail, list_user_sessions

router = APIRouter()


def _to_session_record(doc: Dict[str, Any]) -> SessionRecordResponse:
    return SessionRecordResponse(
        id=doc["session_id"],
        user_id=doc.get("user_id"),
        start_time=doc["start_time"],
        end_time=doc.get("end_time"),
        duration_seconds=doc.get("duration_seconds", 0.0),
        avg_attention_score=doc.get("avg_attention_score", 100.0),
        focused_seconds=doc.get("focused_seconds", 0.0),
        drowsy_seconds=doc.get("drowsy_seconds", 0.0),
        inattentive_seconds=doc.get("inattentive_seconds", 0.0),
        total_events=doc.get("total_events", 0),
    )


@router.get("/sessions", response_model=SessionHistoryResponse)
async def get_sessions_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: MongoDatabase = Depends(get_db),
) -> SessionHistoryResponse:
    docs = await list_user_sessions(db, current_user["user_id"], limit=limit)
    return SessionHistoryResponse(sessions=[_to_session_record(d) for d in docs])


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
async def get_session_detail(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: MongoDatabase = Depends(get_db),
) -> SessionDetailResponse:
    detail = await get_user_session_detail(db, current_user["user_id"], session_id)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    events = [
        DetectionEvent(
            time=e["time"],
            timestamp=e["timestamp"],
            status=e["status"],
            ear=e["ear"],
            mar=e.get("mar", 0.0),
            yaw=e["yaw"],
            score=e["score"],
        )
        for e in detail["events"]
    ]
    return SessionDetailResponse(
        session=_to_session_record(detail["session"]),
        events=events,
    )
