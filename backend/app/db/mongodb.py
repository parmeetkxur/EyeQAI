"""Async MongoDB connection manager and index initialization."""

import logging
from typing import Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

logger = logging.getLogger("eyeq.db")


class MongoDatabase:
    """Manages the Motor AsyncIOMotorClient lifecycle and collections."""

    def __init__(self, uri: str, db_name: str):
        self.uri = uri
        self.db_name = db_name
        self.client: Optional[AsyncIOMotorClient] = None
        self.db: Optional[AsyncIOMotorDatabase] = None
        self.connected: bool = False

    async def connect(self) -> None:
        if not self.uri:
            logger.info("MONGODB_URI not configured — running without database persistence")
            return
        try:
            self.client = AsyncIOMotorClient(self.uri, serverSelectionTimeoutMS=5000)
            await self.client.admin.command("ping")
            self.db = self.client[self.db_name]
            await self._ensure_indexes()
            self.connected = True
            logger.info("Connected to MongoDB database '%s'", self.db_name)
        except Exception as exc:
            logger.warning("MongoDB connection failed (%s) — running without persistence", exc)
            self.client = None
            self.db = None
            self.connected = False

    async def _ensure_indexes(self) -> None:
        if self.db is None:
            return
        await self.db["users"].create_index("email", unique=True)
        await self.db["monitoring_sessions"].create_index([("user_id", 1), ("start_time", -1)])
        await self.db["detection_events"].create_index([("session_id", 1), ("timestamp", 1)])

    async def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            self.connected = False

    @property
    def users(self) -> Any:
        return self.db["users"] if self.db is not None else None

    @property
    def sessions(self) -> Any:
        return self.db["monitoring_sessions"] if self.db is not None else None

    @property
    def events(self) -> Any:
        return self.db["detection_events"] if self.db is not None else None
