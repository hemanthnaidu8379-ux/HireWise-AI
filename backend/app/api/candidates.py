"""FastAPI routes for uploading resumes, inspecting candidates, and human review."""

import shutil
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.config import SAMPLE_RESUMES_DIR, UPLOADS_DIR, get_settings
from app.db.database import get_db
from app.db.models import Application, Candidate, Job
from app.schemas.schemas import (
    ApplicationDetail,
    ApplicationSummary,
    LoadSampleRequest,
    RecruiterReviewUpdate,
    UploadResponse,
)
from app.services.resume_parser import (
    ALLOWED_EXTENSIONS,
    ResumeParseError,
    extract_text_from_file,
    validate_resume_extension,
)
from app.services.screening_service import execute_application_screening
from app.services.serializers import (
    serialize_application_detail,
    serialize_application_summary,
)
from app.utils.helpers import compute_resume_hash, make_safe_filename

router = APIRouter(prefix="/candidates", tags=["Candidates"])


class DuplicateResumeError(ValueError):
    """Raised when a resume with identical normalized content is already attached to a job."""

    def __init__(self, message: str, existing_application: Application):
        super().__init__(message)
        self.existing_application = existing_application


def _find_duplicate_application(db: Session, job_id: int, resume_hash: str) -> Application | None:
    """Check whether the same normalized resume already exists for this job."""
    existing = (
        db.query(Application)
        .join(Candidate, Application.candidate_id == Candidate.id)
        .options(joinedload(Application.candidate), joinedload(Application.job))
        .filter(Application.job_id == job_id, Candidate.resume_hash == resume_hash)
        .first()
    )
    if existing:
        return existing

    # Defensive fallback for any legacy row whose resume_hash has not been populated yet
    legacy_apps = (
        db.query(Application)
        .join(Candidate, Application.candidate_id == Candidate.id)
        .options(joinedload(Application.candidate), joinedload(Application.job))
        .filter(Application.job_id == job_id, Candidate.resume_hash == "")
        .all()
    )
    for app in legacy_apps:
        if app.candidate.raw_resume_text and compute_resume_hash(app.candidate.raw_resume_text) == resume_hash:
            return app
    return None


def _get_application_with_relations(db: Session, application_id: int) -> Application | None:
    return (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.screening_result),
        )
        .filter(Application.id == application_id)
        .first()
    )


def _create_application_from_file(
    db: Session,
    job: Job,
    saved_path: Path,
    original_filename: str,
) -> Application:
    raw_text = extract_text_from_file(saved_path)
    resume_hash = compute_resume_hash(raw_text)

    duplicate = _find_duplicate_application(db, job.id, resume_hash)
    if duplicate is not None:
        raise DuplicateResumeError(
            f"Duplicate resume detected: '{original_filename}' matches an existing "
            f"application for '{job.title}' ({duplicate.candidate.full_name}, "
            f"Application #{duplicate.id}).",
            existing_application=duplicate,
        )

    guess_name = Path(original_filename).stem.replace("_", " ").replace("-", " ").title()

    candidate = Candidate(
        full_name=guess_name or "Pending Extraction",
        resume_filename=original_filename,
        resume_path=str(saved_path),
        resume_hash=resume_hash,
        raw_resume_text=raw_text,
    )
    db.add(candidate)
    db.flush()

    application = Application(
        job_id=job.id,
        candidate_id=candidate.id,
        ai_status="Pending",
        final_status="Pending",
    )
    db.add(application)
    db.commit()
    return _get_application_with_relations(db, application.id)  # type: ignore[return-value]


@router.get("/sample-resumes", response_model=List[str])
def list_sample_resumes():
    """List ready-to-use sample resumes inside backend/data/sample_resumes/."""
    if not SAMPLE_RESUMES_DIR.exists():
        return []
    files = [
        p.name
        for p in sorted(SAMPLE_RESUMES_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
    ]
    return files


@router.post("/load-sample", response_model=ApplicationSummary)
def load_sample_resume(payload: LoadSampleRequest, db: Session = Depends(get_db)):
    """Copy a sample resume into uploads/ and attach it to the chosen job for quick testing."""
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Selected job not found.")

    # Prevent path traversal by checking only the basename
    safe_name = Path(payload.filename).name
    sample_path = SAMPLE_RESUMES_DIR / safe_name
    if not sample_path.exists() or not sample_path.is_file():
        raise HTTPException(status_code=404, detail=f"Sample resume '{safe_name}' not found.")

    dest_path = UPLOADS_DIR / make_safe_filename(safe_name)
    shutil.copy2(sample_path, dest_path)

    try:
        application = _create_application_from_file(db, job, dest_path, safe_name)
    except DuplicateResumeError as exc:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ResumeParseError as exc:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return serialize_application_summary(application)


@router.post("/upload", response_model=UploadResponse)
async def upload_resumes(
    job_id: int = Form(...),
    auto_screen: bool = Form(False),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload one or more PDF/DOCX/TXT resumes for a job and optionally screen immediately."""
    settings = get_settings()
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Selected job not found.")

    uploaded: List[ApplicationSummary] = []
    duplicates: List[str] = []
    errors: List[str] = []

    for upload in files:
        filename = upload.filename or "resume"
        try:
            validate_resume_extension(filename)
            content = await upload.read()
            if not content:
                raise ResumeParseError(f"'{filename}' is empty.")
            if len(content) > settings.max_upload_bytes:
                raise ResumeParseError(
                    f"'{filename}' exceeds the {settings.max_upload_size_mb} MB upload limit."
                )

            dest_path = UPLOADS_DIR / make_safe_filename(filename)
            dest_path.write_bytes(content)

            try:
                application = _create_application_from_file(db, job, dest_path, filename)
            except DuplicateResumeError as exc:
                dest_path.unlink(missing_ok=True)
                duplicates.append(str(exc))
                continue
            except ResumeParseError:
                dest_path.unlink(missing_ok=True)
                raise

            if auto_screen:
                try:
                    application = execute_application_screening(db, application.id)
                except Exception as ai_exc:
                    errors.append(f"{filename}: uploaded, but AI screening failed ({ai_exc})")

            uploaded.append(serialize_application_summary(application))
        except ResumeParseError as exc:
            errors.append(f"{filename}: {exc}")
        except Exception as exc:
            errors.append(f"{filename}: unexpected error ({exc})")

    return UploadResponse(uploaded=uploaded, duplicates=duplicates, errors=errors)


@router.get("", response_model=List[ApplicationSummary])
def list_candidates(
    job_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    sort_by: str = Query(default="newest"),
    db: Session = Depends(get_db),
):
    query = db.query(Application).options(
        joinedload(Application.job),
        joinedload(Application.candidate),
        joinedload(Application.screening_result),
    )

    if job_id is not None:
        query = query.filter(Application.job_id == job_id)
    if status and status != "All":
        query = query.filter(Application.final_status == status)

    applications = query.all()

    if search:
        term = search.strip().lower()
        applications = [
            app
            for app in applications
            if term in app.candidate.full_name.lower()
            or term in app.candidate.email.lower()
            or term in app.job.title.lower()
            or term in app.candidate.resume_filename.lower()
        ]

    if min_score is not None:
        applications = [
            app
            for app in applications
            if app.screening_result is not None and app.screening_result.overall_score >= min_score
        ]

    if sort_by == "score_desc":
        applications.sort(
            key=lambda a: (a.screening_result is not None, a.screening_result.overall_score if a.screening_result else -1),
            reverse=True,
        )
    elif sort_by == "score_asc":
        applications.sort(
            key=lambda a: (a.screening_result is None, a.screening_result.overall_score if a.screening_result else 999),
        )
    else:
        applications.sort(key=lambda a: a.applied_at, reverse=True)

    return [serialize_application_summary(app) for app in applications]


@router.get("/{application_id}", response_model=ApplicationDetail)
def get_candidate_detail(application_id: int, db: Session = Depends(get_db)):
    application = _get_application_with_relations(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")
    return serialize_application_detail(application)


RESUME_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain; charset=utf-8",
}


@router.get("/{application_id}/resume")
def get_candidate_resume(
    application_id: int,
    download: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Serve the original uploaded resume file for browser viewing or downloading."""
    application = _get_application_with_relations(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    candidate = application.candidate
    if not candidate.resume_path:
        raise HTTPException(status_code=404, detail="Resume file path is missing.")

    uploads_root = UPLOADS_DIR.resolve()
    resolved_path = Path(candidate.resume_path).resolve()
    if uploads_root not in resolved_path.parents:
        raise HTTPException(status_code=403, detail="Access to this resume path is not allowed.")

    if not resolved_path.exists() or not resolved_path.is_file():
        raise HTTPException(status_code=404, detail="Resume file not found on disk.")

    ext = resolved_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported resume file type '{ext}'.")

    media_type = RESUME_MEDIA_TYPES.get(ext, "application/octet-stream")
    disposition = "attachment" if download else "inline"

    return FileResponse(
        path=str(resolved_path),
        media_type=media_type,
        filename=candidate.resume_filename,
        content_disposition_type=disposition,
    )


@router.patch("/{application_id}/review", response_model=ApplicationDetail)
def update_recruiter_review(
    application_id: int,
    payload: RecruiterReviewUpdate,
    db: Session = Depends(get_db),
):
    """Human-in-the-loop endpoint: override AI decision and/or save recruiter notes."""
    application = _get_application_with_relations(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if payload.final_status is not None:
        application.final_status = payload.final_status
    if payload.recruiter_notes is not None:
        application.recruiter_notes = payload.recruiter_notes

    db.commit()
    db.refresh(application)
    return serialize_application_detail(application)


@router.delete("/{application_id}")
def delete_application(application_id: int, db: Session = Depends(get_db)):
    application = _get_application_with_relations(db, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    candidate = application.candidate
    resume_path = Path(candidate.resume_path)
    db.delete(application)
    db.flush()

    # Remove orphaned candidate record and uploaded file if no other applications use it
    other_apps = db.query(Application).filter(Application.candidate_id == candidate.id).count()
    if other_apps == 0:
        db.delete(candidate)
        if resume_path.exists() and UPLOADS_DIR in resume_path.resolve().parents:
            resume_path.unlink(missing_ok=True)

    db.commit()
    return {"message": "Application deleted successfully.", "id": application_id}
