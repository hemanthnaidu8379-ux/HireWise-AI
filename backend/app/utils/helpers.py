"""Reusable helper functions for JSON encoding, text cleanup, and filenames."""

import hashlib
import json
import re
from pathlib import Path
from typing import List
from uuid import uuid4


def safe_json_loads(raw: str | None) -> List[str]:
    """Decode a JSON string list stored in SQLite, returning [] on bad/empty data."""
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def safe_json_dumps(items: List[str] | None) -> str:
    """Encode a list of strings cleanly as JSON for SQLite storage."""
    if not items:
        return "[]"
    cleaned = [str(item).strip() for item in items if str(item).strip()]
    return json.dumps(cleaned, ensure_ascii=False)


def safe_json_loads_dict(raw: str | None) -> dict:
    """Decode a JSON object stored in SQLite, returning {} on bad/empty data."""
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, TypeError):
        pass
    return {}


def safe_json_dumps_dict(data: dict | None) -> str:
    """Encode a dictionary cleanly as JSON for SQLite storage."""
    if not data or not isinstance(data, dict):
        return "{}"
    return json.dumps(data, ensure_ascii=False)


def clean_text(text: str) -> str:
    """Normalize whitespace and control characters in extracted resume text."""
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compute_resume_hash(text: str) -> str:
    """Compute a stable SHA-256 hash of normalized resume text for duplicate detection."""
    normalized = re.sub(r"\s+", " ", (text or "").replace("\x00", " ")).strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def make_safe_filename(original_name: str) -> str:
    """Build a collision-free, filesystem-safe filename preserving the extension."""
    path = Path(original_name or "resume.pdf")
    ext = path.suffix.lower()
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", path.stem).strip("_")[:60] or "resume"
    return f"{stem}_{uuid4().hex[:8]}{ext}"


def format_email_draft(subject: str, body: str) -> str:
    """Combine subject line and body into a single editable draft string."""
    return f"Subject: {subject.strip()}\n\n{body.strip()}"
