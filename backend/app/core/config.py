"""Application configuration loaded from environment variables / backend/.env."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

IS_VERCEL = bool(os.getenv("VERCEL"))
BACKEND_DIR = Path(__file__).resolve().parents[2]
# Vercel's deployment filesystem is read-only everywhere except /tmp.
DEFAULT_DATA_DIR = Path("/tmp/hirewise-data") if IS_VERCEL else (BACKEND_DIR / "data")
DATA_DIR = Path(os.getenv("DATA_DIR") or DEFAULT_DATA_DIR).expanduser()
UPLOADS_DIR = DATA_DIR / "uploads"
SAMPLE_RESUMES_DIR = BACKEND_DIR / "data" / "sample_resumes"


class Settings(BaseSettings):
    """Central typed settings for HireWise AI."""

    app_name: str = "HireWise AI"
    app_version: str = "1.0.0"

    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    database_url: str = f"sqlite:///{(DATA_DIR / 'hirewise.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_size_mb: int = 5

    # Default screening score thresholds (can be customized per job)
    default_shortlist_threshold: int = 75
    default_review_threshold: int = 50

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def _ensure_vercel_writable_sqlite(self) -> "Settings":
        if IS_VERCEL and self.database_url.startswith("sqlite:///./"):
            self.database_url = f"sqlite:///{(DATA_DIR / 'hirewise.db').as_posix()}"
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_gemini_configured(self) -> bool:
        key = self.google_api_key.strip()
        return bool(key) and key != "your_google_gemini_api_key_here"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance so .env is parsed once."""
    return Settings()


def ensure_data_directories() -> None:
    """Create local runtime directories if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    if not IS_VERCEL:
        SAMPLE_RESUMES_DIR.mkdir(parents=True, exist_ok=True)
