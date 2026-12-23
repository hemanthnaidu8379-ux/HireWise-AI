"""Application configuration loaded from environment variables / backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
SAMPLE_RESUMES_DIR = DATA_DIR / "sample_resumes"


class Settings(BaseSettings):
    """Central typed settings for HireWise AI."""

    app_name: str = "HireWise AI"
    app_version: str = "1.0.0"

    google_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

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
    SAMPLE_RESUMES_DIR.mkdir(parents=True, exist_ok=True)
