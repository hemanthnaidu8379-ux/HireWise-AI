"""Lightweight backend unit tests covering validation, helpers, routing, and Jobs API."""

import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.ai.graph.nodes import route_by_status
from app.db.database import init_db
from app.main import app
from app.services.resume_parser import ResumeParseError, validate_resume_extension
from app.utils.helpers import clean_text, safe_json_dumps, safe_json_loads

init_db()
client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "HireWise AI"


def test_configured_data_directory_controls_storage_paths(tmp_path):
    configured_dir = tmp_path / "render-data"
    env = os.environ.copy()
    env["DATA_DIR"] = str(configured_dir)
    env.pop("DATABASE_URL", None)
    env.pop("VERCEL", None)
    env.pop("GOOGLE_API_KEY", None)
    script = """
import os
from pathlib import Path
from app.core.config import DATA_DIR, UPLOADS_DIR, Settings, ensure_data_directories

expected = Path(os.environ["DATA_DIR"])
assert DATA_DIR == expected
assert UPLOADS_DIR == expected / "uploads"
assert Settings(_env_file=None).database_url == "sqlite:///" + (expected / "hirewise.db").as_posix()
ensure_data_directories()
assert DATA_DIR.is_dir()
assert UPLOADS_DIR.is_dir()
"""
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        check=True,
    )


def test_default_data_directory_remains_backend_data():
    env = os.environ.copy()
    env.pop("DATA_DIR", None)
    env.pop("VERCEL", None)
    env.pop("DATABASE_URL", None)
    env.pop("GOOGLE_API_KEY", None)
    script = """
from app.core.config import BACKEND_DIR, DATA_DIR, UPLOADS_DIR, Settings

expected = BACKEND_DIR / "data"
assert DATA_DIR == expected
assert UPLOADS_DIR == expected / "uploads"
assert Settings(_env_file=None).database_url == "sqlite:///" + (expected / "hirewise.db").as_posix()
"""
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        check=True,
    )


def test_safe_json_roundtrip():
    items = ["Python", "FastAPI", " React "]
    encoded = safe_json_dumps(items)
    assert safe_json_loads(encoded) == ["Python", "FastAPI", "React"]
    assert safe_json_loads("not-valid-json") == []
    assert safe_json_loads(None) == []


def test_clean_text_normalizes_whitespace():
    raw = "Python\t\tDeveloper\r\n\r\n\r\n\r\nFastAPI   SQL"
    assert clean_text(raw) == "Python Developer\n\nFastAPI SQL"


def test_validate_resume_extension():
    assert validate_resume_extension("resume.PDF") == ".pdf"
    assert validate_resume_extension("cv.docx") == ".docx"
    assert validate_resume_extension("sample.txt") == ".txt"
    try:
        validate_resume_extension("photo.png")
        raise AssertionError("Expected ResumeParseError for unsupported extension")
    except ResumeParseError:
        pass


def test_langgraph_route_by_status():
    assert route_by_status({"ai_status": "Shortlisted"}) == "shortlisted"
    assert route_by_status({"ai_status": "Under Review"}) == "under_review"
    assert route_by_status({"ai_status": "Rejected"}) == "rejected"


def test_job_crud_lifecycle():
    create_payload = {
        "title": "Junior Python Developer",
        "department": "Engineering",
        "description": "Build REST APIs with Python, FastAPI, and SQLite for internal tools.",
        "required_skills": ["Python", "FastAPI", "SQL"],
        "nice_to_have_skills": ["React", "TypeScript"],
        "experience_level": "Entry Level (0-2 yrs)",
        "shortlist_threshold": 75,
        "review_threshold": 50,
    }
    created = client.post("/api/jobs", json=create_payload)
    assert created.status_code == 201
    job_id = created.json()["id"]

    fetched = client.get(f"/api/jobs/{job_id}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Junior Python Developer"

    updated = client.put(f"/api/jobs/{job_id}", json={"shortlist_threshold": 80})
    assert updated.status_code == 200
    assert updated.json()["shortlist_threshold"] == 80

    deleted = client.delete(f"/api/jobs/{job_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/jobs/{job_id}").status_code == 404


def test_resume_view_download_and_security_checks():
    from pathlib import Path

    from app.db.database import SessionLocal
    from app.db.models import Candidate

    # 1. Missing application returns 404
    assert client.get("/api/candidates/999999/resume").status_code == 404

    # 2. Create a temporary job and upload a sample resume
    job_resp = client.post(
        "/api/jobs",
        json={
            "title": "Resume Download Test Role",
            "department": "QA",
            "description": "Temporary job to verify resume open/download endpoint safely.",
            "required_skills": ["Python"],
            "shortlist_threshold": 75,
            "review_threshold": 50,
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]

    sample_bytes = b"Test Candidate\nSkills: Python, FastAPI, SQLite, React\nExperience: 2 years\n"
    upload_resp = client.post(
        "/api/candidates/upload",
        data={"job_id": str(job_id), "auto_screen": "false"},
        files={"files": ("test_candidate_resume.txt", sample_bytes, "text/plain")},
    )
    assert upload_resp.status_code == 200
    app_id = upload_resp.json()["uploaded"][0]["id"]

    try:
        # Existing candidate details endpoint still works
        detail_resp = client.get(f"/api/candidates/{app_id}")
        assert detail_resp.status_code == 200
        assert detail_resp.json()["candidate"]["resume_filename"] == "test_candidate_resume.txt"

        # Inline view returns 200 + inline header + exact bytes
        inline_resp = client.get(f"/api/candidates/{app_id}/resume")
        assert inline_resp.status_code == 200
        assert "inline" in inline_resp.headers.get("content-disposition", "")
        assert "test_candidate_resume.txt" in inline_resp.headers.get("content-disposition", "")
        assert inline_resp.content == sample_bytes

        # Attachment download returns 200 + attachment header + exact bytes
        dl_resp = client.get(f"/api/candidates/{app_id}/resume?download=true")
        assert dl_resp.status_code == 200
        assert "attachment" in dl_resp.headers.get("content-disposition", "")
        assert dl_resp.content == sample_bytes

        # Simulate path traversal / outside UPLOADS_DIR -> 403
        db = SessionLocal()
        try:
            cand_id = detail_resp.json()["candidate"]["id"]
            cand = db.query(Candidate).filter(Candidate.id == cand_id).first()
            assert cand is not None
            original_path = cand.resume_path
            cand.resume_path = str(Path(original_path).resolve().parents[2] / "requirements.txt")
            db.commit()
            assert client.get(f"/api/candidates/{app_id}/resume").status_code == 403

            # Simulate missing file inside UPLOADS_DIR -> 404
            missing_inside = Path(original_path).parent / "does_not_exist_resume.txt"
            cand.resume_path = str(missing_inside)
            db.commit()
            assert client.get(f"/api/candidates/{app_id}/resume").status_code == 404

            # Restore original path so delete cleans up the temp upload file
            cand.resume_path = original_path
            db.commit()
        finally:
            db.close()
    finally:
        client.delete(f"/api/candidates/{app_id}")
        client.delete(f"/api/jobs/{job_id}")
