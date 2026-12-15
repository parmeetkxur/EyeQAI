"""MongoDB persistence helpers for users, sessions, and detection events."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.security import hash_password, verify_password
from app.db.mongodb import MongoDatabase
from app.schemas.auth import UserPreferences


def _utc_iso(ts: Optional[float] = None) -> str:
    if ts is None:
        return datetime.now(timezone.utc).isoformat()
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


async def create_user(
    db: MongoDatabase, name: str, email: str, password: str
) -> Optional[Dict[str, Any]]:
    if not db.connected or db.users is None:
        raise RuntimeError("Database is not connected")

    normalized_email = email.strip().lower()
    existing = await db.users.find_one({"email": normalized_email})
    if existing is not None:
        return None

    doc = {
        "user_id": uuid.uuid4().hex,
        "name": name.strip(),
        "email": normalized_email,
        "password_hash": hash_password(password),
        "created_at": _utc_iso(),
        "preferences": UserPreferences().model_dump(),
    }
    await db.users.insert_one(doc)
    return doc


async def authenticate_user(
    db: MongoDatabase, email: str, password: str
) -> Optional[Dict[str, Any]]:
    if not db.connected or db.users is None:
        raise RuntimeError("Database is not connected")
    user = await db.users.find_one({"email": email.strip().lower()})
    if user is None:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    return user


async def get_user_by_id(db: MongoDatabase, user_id: str) -> Optional[Dict[str, Any]]:
    if not db.connected or db.users is None:
        return None
    return await db.users.find_one({"user_id": user_id})


async def update_user_preferences(
    db: MongoDatabase, user_id: str, updates: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    if not db.connected or db.users is None:
        raise RuntimeError("Database is not connected")
    set_fields = {f"preferences.{k}": v for k, v in updates.items() if v is not None}
    if set_fields:
        await db.users.update_one({"user_id": user_id}, {"$set": set_fields})
    return await db.users.find_one({"user_id": user_id})


async def persist_completed_session(
    db: MongoDatabase,
    session_id: str,
    user_id: Optional[str],
    created_at: float,
    summary: Dict[str, Any],
    events: List[Dict[str, Any]],
) -> None:
    if not db.connected or db.sessions is None or db.events is None:
        return
    if not user_id:
        return

    session_doc = {
        "session_id": session_id,
        "user_id": user_id,
        "start_time": _utc_iso(created_at),
        "end_time": _utc_iso(),
        "duration_seconds": summary.get("duration_seconds", 0.0),
        "avg_attention_score": summary.get("avg_score", 100.0),
        "focused_seconds": summary.get("focused_seconds", 0.0),
        "drowsy_seconds": summary.get("drowsy_seconds", 0.0),
        "inattentive_seconds": summary.get("inattentive_seconds", 0.0),
        "total_events": len(events),
    }
    await db.sessions.insert_one(session_doc)

    if events:
        event_docs = [
            {
                "event_id": uuid.uuid4().hex,
                "session_id": session_id,
                "user_id": user_id,
                "status": e["status"],
                "ear": e["ear"],
                "mar": e.get("mar", 0.0),
                "yaw": e["yaw"],
                "score": e["score"],
                "time": e["time"],
                "timestamp": e["timestamp"],
            }
            for e in events
        ]
        await db.events.insert_many(event_docs)


async def list_user_sessions(
    db: MongoDatabase, user_id: str, limit: int = 50
) -> List[Dict[str, Any]]:
    if not db.connected or db.sessions is None:
        raise RuntimeError("Database is not connected")
    cursor = (
        db.sessions.find({"user_id": user_id})
        .sort("start_time", -1)
        .limit(limit)
    )
    return await cursor.to_list(length=limit)


async def get_user_session_detail(
    db: MongoDatabase, user_id: str, session_id: str
) -> Optional[Dict[str, Any]]:
    if not db.connected or db.sessions is None or db.events is None:
        raise RuntimeError("Database is not connected")
    session = await db.sessions.find_one({"session_id": session_id, "user_id": user_id})
    if session is None:
        return None
    events = (
        await db.events.find({"session_id": session_id, "user_id": user_id})
        .sort("timestamp", 1)
        .to_list(length=1000)
    )
    return {"session": session, "events": events}
