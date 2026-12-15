"""Per-session isolated detector lifecycle manager."""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import cv2
import numpy as np

from app.detection.detector import DrowsinessDetector
from app.detection.model_registry import ModelRegistry

logger = logging.getLogger("eyeq.session_manager")


def _default_metrics(session_id: str) -> dict:
    return {
        "session_id": session_id,
        "status": "FOCUSED",
        "ear": 0.0,
        "mar": 0.0,
        "yaw": 0.0,
        "head_direction": "CENTER",
        "eye_state": "unknown",
        "eye_conf": 0.0,
        "attention_score": 100,
        "face_detected": False,
        "fps": 0.0,
        "timestamp": time.time(),
    }


@dataclass
class MonitoringSession:
    session_id: str
    detector: DrowsinessDetector
    user_id: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    last_active_at: float = field(default_factory=time.monotonic)
    proc_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    latest_metrics: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.latest_metrics:
            self.latest_metrics = _default_metrics(self.session_id)


class SessionManager:
    """Creates, isolates, and cleans up per-session DrowsinessDetector instances."""

    def __init__(
        self,
        model_registry: ModelRegistry,
        max_events_per_session: int = 1000,
        idle_ttl_seconds: int = 1800,
    ):
        self._registry = model_registry
        self._max_events = max_events_per_session
        self._idle_ttl = idle_ttl_seconds
        self._sessions: Dict[str, MonitoringSession] = {}
        self._sessions_lock = asyncio.Lock()

    @property
    def active_count(self) -> int:
        return len(self._sessions)

    async def create_session(self, user_id: Optional[str] = None) -> MonitoringSession:
        session_id = uuid.uuid4().hex
        detector = DrowsinessDetector(
            shared_model=self._registry.model,
            max_events=self._max_events,
        )
        session = MonitoringSession(
            session_id=session_id,
            detector=detector,
            user_id=user_id,
        )
        async with self._sessions_lock:
            self._sessions[session_id] = session
        logger.info("Created monitoring session %s (active=%d)", session_id, len(self._sessions))
        return session

    async def get_session(self, session_id: str) -> Optional[MonitoringSession]:
        async with self._sessions_lock:
            return self._sessions.get(session_id)

    async def stop_session(self, session_id: str) -> Optional[dict]:
        async with self._sessions_lock:
            session = self._sessions.pop(session_id, None)
        if session is None:
            return None
        summary = session.detector.get_summary()
        await asyncio.to_thread(session.detector.close)
        logger.info("Stopped monitoring session %s (active=%d)", session_id, len(self._sessions))
        return summary

    async def close_all(self) -> None:
        async with self._sessions_lock:
            sessions = list(self._sessions.values())
            self._sessions.clear()
        for session in sessions:
            await asyncio.to_thread(session.detector.close)
        logger.info("Closed all %d monitoring sessions", len(sessions))

    async def cleanup_idle_sessions(self) -> int:
        now = time.monotonic()
        expired_ids: List[str] = []
        async with self._sessions_lock:
            for sid, sess in self._sessions.items():
                if now - sess.last_active_at > self._idle_ttl:
                    expired_ids.append(sid)
        for sid in expired_ids:
            await self.stop_session(sid)
        return len(expired_ids)

    async def process_frame_bytes(self, session_id: str, frame_bytes: bytes) -> Optional[dict]:
        """Decode image bytes and run isolated detection for the given session."""
        session = await self.get_session(session_id)
        if session is None:
            return None

        # Prevent overlapping frame processing for the same session
        if session.proc_lock.locked():
            return None

        async with session.proc_lock:
            arr = np.frombuffer(frame_bytes, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                raise ValueError("Invalid image payload; could not decode frame")

            result = await asyncio.to_thread(
                session.detector.process_frame, frame, False
            )
            result.pop("annotated_frame", None)
            result["session_id"] = session_id
            session.latest_metrics = result
            session.last_active_at = time.monotonic()
            return result
