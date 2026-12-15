"""Health check endpoint."""

import time
from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.schemas.detection import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    settings = get_settings()
    registry = request.app.state.model_registry
    manager = request.app.state.session_manager
    start_time = getattr(request.app.state, "start_time", time.monotonic())
    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        model_loaded=registry.model_loaded,
        device=registry.device,
        active_sessions=manager.active_count,
        uptime=round(time.monotonic() - start_time, 1),
    )
