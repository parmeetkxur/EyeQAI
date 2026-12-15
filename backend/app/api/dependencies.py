"""FastAPI dependencies for accessing shared app state and authenticated users."""

from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, Request, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.db.mongodb import MongoDatabase
from app.detection.model_registry import ModelRegistry
from app.services.persistence import get_user_by_id
from app.services.session_manager import SessionManager

_bearer_scheme = HTTPBearer(auto_error=False)


def get_model_registry(request: Request) -> ModelRegistry:
    return request.app.state.model_registry


def get_session_manager(request: Request) -> SessionManager:
    return request.app.state.session_manager


def get_ws_session_manager(websocket: WebSocket) -> SessionManager:
    return websocket.app.state.session_manager


def get_db(request: Request) -> MongoDatabase:
    return request.app.state.db


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: MongoDatabase = Depends(get_db),
) -> Optional[Dict[str, Any]]:
    if credentials is None:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload is None or not payload.get("sub"):
        return None
    if not db.connected:
        return {"user_id": payload["sub"], "email": payload.get("email", "")}
    return await get_user_by_id(db, payload["sub"])


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: MongoDatabase = Depends(get_db),
) -> Dict[str, Any]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_access_token(credentials.credentials)
    if payload is None or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    if not db.connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    user = await get_user_by_id(db, payload["sub"])
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user
