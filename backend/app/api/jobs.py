"""FastAPI routes for creating, listing, updating, and deleting job openings."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.db.models import Job
from app.schemas.schemas import JobCreate, JobResponse, JobUpdate
from app.services.serializers import serialize_job
from app.utils.helpers import safe_json_dumps

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=List[JobResponse])
def list_jobs(db: Session = Depends(get_db)):
    jobs = (
        db.query(Job)
        .options(joinedload(Job.applications))
        .order_by(Job.created_at.desc())
        .all()
    )
    return [serialize_job(job) for job in jobs]


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    job = Job(
        title=payload.title.strip(),
        department=payload.department.strip(),
        description=payload.description.strip(),
        required_skills=safe_json_dumps(payload.required_skills),
        nice_to_have_skills=safe_json_dumps(payload.nice_to_have_skills),
        experience_level=payload.experience_level.strip(),
        shortlist_threshold=payload.shortlist_threshold,
        review_threshold=payload.review_threshold,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = (
        db.query(Job)
        .options(joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return serialize_job(job)


@router.put("/{job_id}", response_model=JobResponse)
def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db)):
    job = (
        db.query(Job)
        .options(joinedload(Job.applications))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    shortlist = payload.shortlist_threshold if payload.shortlist_threshold is not None else job.shortlist_threshold
    review = payload.review_threshold if payload.review_threshold is not None else job.review_threshold
    if review >= shortlist:
        raise HTTPException(
            status_code=422,
            detail="review_threshold must be lower than shortlist_threshold.",
        )

    if payload.title is not None:
        job.title = payload.title.strip()
    if payload.department is not None:
        job.department = payload.department.strip()
    if payload.description is not None:
        job.description = payload.description.strip()
    if payload.required_skills is not None:
        job.required_skills = safe_json_dumps(payload.required_skills)
    if payload.nice_to_have_skills is not None:
        job.nice_to_have_skills = safe_json_dumps(payload.nice_to_have_skills)
    if payload.experience_level is not None:
        job.experience_level = payload.experience_level.strip()
    job.shortlist_threshold = shortlist
    job.review_threshold = review

    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.delete("/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted successfully.", "id": job_id}
