"""FastAPI application entrypoint for EyeQ 2.0."""

import time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.api.v1.health import router as health_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.mongodb import MongoDatabase
from app.detection.model_registry import ModelRegistry
from app.services.session_manager import SessionManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger = configure_logging(settings.LOG_LEVEL)

    db = MongoDatabase(settings.MONGODB_URI, settings.MONGODB_DB_NAME)
    await db.connect()

    registry = ModelRegistry(settings.MODEL_PATH)
    registry.load()

    session_manager = SessionManager(
        model_registry=registry,
        max_events_per_session=settings.MAX_EVENTS_PER_SESSION,
        idle_ttl_seconds=settings.SESSION_IDLE_TTL_SECONDS,
    )

    app.state.start_time = time.monotonic()
    app.state.db = db
    app.state.model_registry = registry
    app.state.session_manager = session_manager
    logger.info("EyeQ 2.0 backend started (env=%s)", settings.ENVIRONMENT)

    try:
        yield
    finally:
        await session_manager.close_all()
        registry.unload()
        await db.close()
        logger.info("EyeQ 2.0 backend shut down cleanly")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Root-level /health for convenience and container healthchecks
    app.include_router(health_router, tags=["health"])
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
