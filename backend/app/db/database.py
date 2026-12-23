"""SQLite database engine, session factory, and FastAPI dependency."""

from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import ensure_data_directories, get_settings

ensure_data_directories()
settings = get_settings()

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    future=True,
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Ensure SQLite enforces foreign key constraints (ON DELETE CASCADE)."""
    if settings.database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and always close it cleanly."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns() -> None:
    """Safely add new nullable-equivalent columns to existing SQLite tables without data loss."""
    if not settings.database_url.startswith("sqlite"):
        return

    expected_columns: dict[str, list[tuple[str, str]]] = {
        "candidates": [
            ("experience_summary", "TEXT NOT NULL DEFAULT ''"),
            ("resume_hash", "TEXT NOT NULL DEFAULT ''"),
        ],
        "screening_results": [
            ("transferable_skills", "TEXT NOT NULL DEFAULT '[]'"),
            ("match_summary", "TEXT NOT NULL DEFAULT ''"),
            ("strengths", "TEXT NOT NULL DEFAULT '[]'"),
            ("concerns", "TEXT NOT NULL DEFAULT '[]'"),
            ("recommendation_rationale", "TEXT NOT NULL DEFAULT ''"),
            ("next_steps", "TEXT NOT NULL DEFAULT '[]'"),
            ("jd_analysis", "TEXT NOT NULL DEFAULT '{}'"),
        ],
    }

    with engine.begin() as conn:
        for table_name, columns in expected_columns.items():
            existing_rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            existing_names = {row[1] for row in existing_rows}
            for col_name, col_def in columns:
                if col_name not in existing_names:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))

        # Safely populate resume_hash on any existing rows where it is empty (non-destructive)
        from app.utils.helpers import compute_resume_hash

        missing_hash_rows = conn.execute(
            text("SELECT id, raw_resume_text FROM candidates WHERE resume_hash = '' OR resume_hash IS NULL")
        ).fetchall()
        for row_id, raw_text in missing_hash_rows:
            if raw_text:
                conn.execute(
                    text("UPDATE candidates SET resume_hash = :hash WHERE id = :id"),
                    {"hash": compute_resume_hash(raw_text), "id": row_id},
                )


def init_db() -> None:
    """Create all database tables and apply safe additive SQLite column upgrades."""
    # Import models so SQLAlchemy registers every table before create_all()
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
