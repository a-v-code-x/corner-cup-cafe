from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve paths relative to restaurant-website/backend/app/core/config.py
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "The Corner Cup Café"
    ENVIRONMENT: str = "development"
    DEMO_MODE: bool = True

    SECRET_KEY: str = "dev-secret-change-in-production-corner-cup-cafe-2026"
    SESSION_EXPIRE_HOURS: int = 24
    COOKIE_SECURE: bool = False
    SESSION_COOKIE_NAME: str = "corner_cup_session"

    CORS_ORIGINS: List[str] = [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:8001",
        "http://localhost:8001",
    ]

    DATABASE_URL: str = f"sqlite:///{BACKEND_DIR / 'corner_cup_cafe.db'}"

    ADMIN_EMAIL: str = "admin@cornercup.demo"
    ADMIN_PASSWORD: str = "CornerCupDemo!2026"

    MAX_UPLOAD_SIZE_MB: int = 5
    UPLOAD_DIR: str = "uploads"

    NOTIFICATION_ENABLED: bool = False
    OWNER_NOTIFICATION_EMAIL: str = "hello@cornercup.demo"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    RATE_LIMIT_LOGIN_MAX: int = 10
    RATE_LIMIT_FORM_MAX: int = 12
    RATE_LIMIT_WINDOW_SECONDS: int = 300

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> List[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            return value
        return [
            "http://127.0.0.1:8000",
            "http://localhost:8000",
            "http://127.0.0.1:8001",
            "http://localhost:8001",
        ]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = BACKEND_DIR / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
