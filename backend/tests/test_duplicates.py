"""Automated tests for SHA-256 duplicate resume prevention."""

from fastapi.testclient import TestClient

from app.core.config import UPLOADS_DIR
from app.db.database import init_db
from app.main import app
from app.utils.helpers import compute_resume_hash

init_db()
client = TestClient(app)


def _create_temp_job(title: str) -> int:
    resp = client.post(
        "/api/jobs",
        json={
            "title": title,
            "department": "QA",
            "description": "Temporary job posting for duplicate detection verification.",
            "required_skills": ["Python", "FastAPI"],
            "shortlist_threshold": 75,
            "review_threshold": 50,
        },
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_compute_resume_hash_normalizes_whitespace_and_case():
    a = "Aarav Sharma\nSkills: Python, FastAPI\n\nExperience: 2 years"
    b = "  aarav   sharma\r\nskills: python,   fastapi   experience:   2 years  "
    c = "Aarav Sharma\nSkills: Java, Spring Boot\nExperience: 2 years"
    assert compute_resume_hash(a) == compute_resume_hash(b)
    assert len(compute_resume_hash(a)) == 64
    assert compute_resume_hash(a) != compute_resume_hash(c)


def test_upload_blocks_exact_and_reformatted_duplicates_same_job():
    job_id = _create_temp_job("Duplicate Upload Test Job A")
    second_job_id = _create_temp_job("Duplicate Upload Test Job B")
    created_app_ids: list[int] = []

    files_before = set(UPLOADS_DIR.iterdir())
    original_bytes = b"Unique Duplicate Test Candidate\nSkills: Python, FastAPI, SQLite\nExperience: 3 years\n"
    reformatted_bytes = b"  UNIQUE   duplicate test candidate\r\n\r\nSkills: python,  fastapi, sqlite\nExperience: 3  years  "

    try:
        # 1. First upload succeeds
        first = client.post(
            "/api/candidates/upload",
            data={"job_id": str(job_id), "auto_screen": "false"},
            files={"files": ("dup_check_v1.txt", original_bytes, "text/plain")},
        )
        assert first.status_code == 200
        first_body = first.json()
        assert len(first_body["uploaded"]) == 1
        assert first_body["duplicates"] == []
        created_app_ids.append(first_body["uploaded"][0]["id"])

        # 2. Exact duplicate for same job is skipped with a friendly warning
        second = client.post(
            "/api/candidates/upload",
            data={"job_id": str(job_id), "auto_screen": "false"},
            files={"files": ("dup_check_copy.txt", original_bytes, "text/plain")},
        )
        assert second.status_code == 200
        second_body = second.json()
        assert second_body["uploaded"] == []
        assert len(second_body["duplicates"]) == 1
        assert "Duplicate resume detected" in second_body["duplicates"][0]

        # 3. Whitespace/case-reformatted copy for same job is also blocked
        third = client.post(
            "/api/candidates/upload",
            data={"job_id": str(job_id), "auto_screen": "false"},
            files={"files": ("dup_check_reformatted.txt", reformatted_bytes, "text/plain")},
        )
        assert third.status_code == 200
        third_body = third.json()
        assert third_body["uploaded"] == []
        assert len(third_body["duplicates"]) == 1

        # 4. Same resume uploaded to a DIFFERENT job is allowed
        other_job = client.post(
            "/api/candidates/upload",
            data={"job_id": str(second_job_id), "auto_screen": "false"},
            files={"files": ("dup_check_other_job.txt", original_bytes, "text/plain")},
        )
        assert other_job.status_code == 200
        other_body = other_job.json()
        assert len(other_body["uploaded"]) == 1
        assert other_body["duplicates"] == []
        created_app_ids.append(other_body["uploaded"][0]["id"])

        # Only 2 files created (one per distinct job), zero orphaned duplicate files
        files_after = set(UPLOADS_DIR.iterdir())
        assert len(files_after - files_before) == 2
    finally:
        for app_id in created_app_ids:
            client.delete(f"/api/candidates/{app_id}")
        client.delete(f"/api/jobs/{job_id}")
        client.delete(f"/api/jobs/{second_job_id}")


def test_load_sample_blocks_duplicate_for_same_job():
    job_id = _create_temp_job("Duplicate Sample Load Test Job")
    created_app_ids: list[int] = []
    files_before = set(UPLOADS_DIR.iterdir())

    try:
        first = client.post(
            "/api/candidates/load-sample",
            json={"job_id": job_id, "filename": "strong_fullstack_python.txt"},
        )
        assert first.status_code == 200
        created_app_ids.append(first.json()["id"])

        second = client.post(
            "/api/candidates/load-sample",
            json={"job_id": job_id, "filename": "strong_fullstack_python.txt"},
        )
        assert second.status_code == 409
        assert "Duplicate resume detected" in second.json()["detail"]

        # Only 1 file copy added in uploads/
        files_after = set(UPLOADS_DIR.iterdir())
        assert len(files_after - files_before) == 1
    finally:
        for app_id in created_app_ids:
            client.delete(f"/api/candidates/{app_id}")
        client.delete(f"/api/jobs/{job_id}")
