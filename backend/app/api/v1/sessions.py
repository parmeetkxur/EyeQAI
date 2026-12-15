"""Session lifecycle and per-session metrics/logs/summary endpoints."""

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_db, get_optional_user, get_session_manager
from app.db.mongodb import MongoDatabase
from app.schemas.detection import (
    DetectionMetrics,
    LogsResponse,
    SessionCreateResponse,
    SessionStopResponse,
    SessionSummary,
)
from app.services.persistence import persist_completed_session
from app.services.session_manager import MonitoringSession, SessionManager

router = APIRouter()


def _assert_session_access(
    session: MonitoringSession, user: Optional[Dict[str, Any]]
) -> None:
    if session.user_id is None:
        return
    if user is None or user.get("user_id") != session.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this monitoring session",
        )


@router.post("", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    manager: SessionManager = Depends(get_session_manager),
) -> SessionCreateResponse:
    user_id = user.get("user_id") if user else None
    session = await manager.create_session(user_id=user_id)
    return SessionCreateResponse(
        session_id=session.session_id,
        created_at=session.created_at,
        ws_path=f"/api/v1/ws/monitor/{session.session_id}",
    )


@router.delete("/{session_id}", response_model=SessionStopResponse)
async def stop_session(
    session_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    manager: SessionManager = Depends(get_session_manager),
    db: MongoDatabase = Depends(get_db),
) -> SessionStopResponse:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    _assert_session_access(session, user)

    events = session.detector.get_events()
    created_at = session.created_at
    session_user_id = session.user_id

    summary = await manager.stop_session(session_id)
    if summary is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    await persist_completed_session(
        db=db,
        session_id=session_id,
        user_id=session_user_id,
        created_at=created_at,
        summary=summary,
        events=events,
    )

    return SessionStopResponse(
        session_id=session_id,
        stopped=True,
        summary=SessionSummary(**summary),
    )


@router.get("/{session_id}/metrics", response_model=DetectionMetrics)
async def get_session_metrics(
    session_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    manager: SessionManager = Depends(get_session_manager),
) -> DetectionMetrics:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    _assert_session_access(session, user)
    return DetectionMetrics(**session.latest_metrics)


@router.get("/{session_id}/logs", response_model=LogsResponse)
async def get_session_logs(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    manager: SessionManager = Depends(get_session_manager),
) -> LogsResponse:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    _assert_session_access(session, user)
    events = session.detector.get_events()
    return LogsResponse(events=events[-limit:], total=len(events))


@router.get("/{session_id}/summary", response_model=SessionSummary)
async def get_session_summary(
    session_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    manager: SessionManager = Depends(get_session_manager),
) -> SessionSummary:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    _assert_session_access(session, user)
    return SessionSummary(**session.detector.get_summary())
