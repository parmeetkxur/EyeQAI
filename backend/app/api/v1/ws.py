"""WebSocket endpoint for real-time webcam frame inference."""

import base64
import json
import logging
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from app.api.dependencies import get_ws_session_manager
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.services.session_manager import SessionManager

logger = logging.getLogger("eyeq.ws")
router = APIRouter()


def _extract_frame_bytes(message: dict) -> bytes:
    """Extract raw image bytes from either binary WS frame or JSON base64 message."""
    if message.get("bytes") is not None:
        return message["bytes"]

    text = message.get("text")
    if text is None:
        raise ValueError("Empty WebSocket message")

    payload = json.loads(text)
    if payload.get("type") == "ping":
        return b"__PING__"

    b64_data = payload.get("frame", "")
    if "," in b64_data:
        b64_data = b64_data.split(",", 1)[1]
    if not b64_data:
        raise ValueError("Missing frame data in JSON payload")
    return base64.b64decode(b64_data)


@router.websocket("/ws/monitor/{session_id}")
async def monitor_websocket(
    websocket: WebSocket,
    session_id: str,
    manager: SessionManager = Depends(get_ws_session_manager),
) -> None:
    session = await manager.get_session(session_id)
    if session is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unknown session")
        return

    if session.user_id is not None:
        token = websocket.query_params.get("token")
        payload = decode_access_token(token) if token else None
        if payload is None or payload.get("sub") != session.user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
            return

    settings = get_settings()
    await websocket.accept()
    logger.info("WebSocket connected for session %s", session_id)

    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            try:
                frame_bytes = _extract_frame_bytes(message)
            except Exception as exc:
                await websocket.send_json({"type": "error", "detail": str(exc)})
                continue

            if frame_bytes == b"__PING__":
                await websocket.send_json({"type": "pong"})
                continue

            if len(frame_bytes) > settings.MAX_FRAME_BYTES:
                await websocket.send_json(
                    {"type": "error", "detail": "Frame payload exceeds maximum allowed size"}
                )
                continue

            try:
                metrics = await manager.process_frame_bytes(session_id, frame_bytes)
            except ValueError as exc:
                await websocket.send_json({"type": "error", "detail": str(exc)})
                continue

            if metrics is None:
                # Session stopped or busy with an in-flight frame
                await websocket.send_json({"type": "skipped", "reason": "busy_or_closed"})
                continue

            await websocket.send_json({"type": "metrics", "data": metrics})
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected for session %s", session_id)
    except Exception as exc:
        logger.warning("WebSocket error for session %s: %s", session_id, exc)
