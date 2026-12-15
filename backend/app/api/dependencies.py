"""FastAPI dependencies for accessing shared app state."""

from fastapi import Request, WebSocket

from app.detection.model_registry import ModelRegistry
from app.services.session_manager import SessionManager


def get_model_registry(request: Request) -> ModelRegistry:
    return request.app.state.model_registry


def get_session_manager(request: Request) -> SessionManager:
    return request.app.state.session_manager


def get_ws_session_manager(websocket: WebSocket) -> SessionManager:
    return websocket.app.state.session_manager
