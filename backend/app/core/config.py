"""Application configuration via environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


_BACKEND_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT = _BACKEND_DIR.parent


def _default_model_path() -> str:
    backend_model = _BACKEND_DIR / "models" / "drowsy_model.pth"
    if backend_model.exists():
        return str(backend_model)
    legacy_model = _REPO_ROOT / "app" / "models" / "drowsy_model.pth"
    if legacy_model.exists():
        return str(legacy_model)
    return str(backend_model)


class Settings(BaseSettings):
    """Runtime settings for the EyeQ 2.0 backend."""

    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "EyeQ 2.0 API"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Comma-separated or JSON list of allowed origins
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    MODEL_PATH: str = _default_model_path()

    # Session & WebSocket limits
    MAX_FRAME_BYTES: int = 2 * 1024 * 1024  # 2 MB max per frame payload
    SESSION_IDLE_TTL_SECONDS: int = 1800
    MAX_EVENTS_PER_SESSION: int = 1000

    # MongoDB
    MONGODB_URI: str = ""
    MONGODB_DB_NAME: str = "eyeq"

    # JWT Authentication
    JWT_SECRET_KEY: str = "dev-insecure-change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    @property
    def cors_origin_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
