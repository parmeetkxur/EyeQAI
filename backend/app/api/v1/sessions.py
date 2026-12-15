"""Session lifecycle and per-session metrics/logs/summary endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_session_manager
from app.schemas.detection import (
    DetectionMetrics,
    LogsResponse,
    SessionCreateResponse,
    SessionStopResponse,
    SessionSummary,
)
from app.services.session_manager import SessionManager

router = APIRouter()


@router.post("", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    manager: SessionManager = Depends(get_session_manager),
) -> SessionCreateResponse:
    session = await manager.create_session()
    return SessionCreateResponse(
        session_id=session.session_id,
        created_at=session.created_at,
        ws_path=f"/api/v1/ws/monitor/{session.session_id}",
    )


@router.delete("/{session_id}", response_model=SessionStopResponse)
async def stop_session(
    session_id: str,
    manager: SessionManager = Depends(get_session_manager),
) -> SessionStopResponse:
    summary = await manager.stop_session(session_id)
    if summary is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return SessionStopResponse(
        session_id=session_id,
        stopped=True,
        summary=SessionSummary(**summary),
    )


@router.get("/{session_id}/metrics", response_model=DetectionMetrics)
async def get_session_metrics(
    session_id: str,
    manager: SessionManager = Depends(get_session_manager),
) -> DetectionMetrics:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return DetectionMetrics(**session.latest_metrics)


@router.get("/{session_id}/logs", response_model=LogsResponse)
async def get_session_logs(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    manager: SessionManager = Depends(get_session_manager),
) -> LogsResponse:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    events = session.detector.get_events()
    return LogsResponse(events=events[-limit:], total=len(events))


@router.get("/{session_id}/summary", response_model=SessionSummary)
async def get_session_summary(
    session_id: str,
    manager: SessionManager = Depends(get_session_manager),
) -> SessionSummary:
    session = await manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return SessionSummary(**session.detector.get_summary())
