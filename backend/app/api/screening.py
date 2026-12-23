"""FastAPI routes for triggering the LangGraph AI screening workflow."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.llm import AIConfigurationError
from app.db.database import get_db
from app.db.models import Application, Job
from app.schemas.schemas import (
    ApplicationDetail,
    BatchScreeningFailure,
    BatchScreeningResponse,
)
from app.services.screening_service import execute_application_screening
from app.services.serializers import serialize_application_detail

router = APIRouter(prefix="/screening", tags=["AI Screening"])


@router.post("/run/{application_id}", response_model=ApplicationDetail)
def screen_single_application(application_id: int, db: Session = Depends(get_db)):
    """Run (or re-run) the LangGraph screening pipeline for a single candidate application."""
    try:
        application = execute_application_screening(db, application_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI screening failed: {exc}",
        ) from exc

    return serialize_application_detail(application)


@router.post("/run-job/{job_id}", response_model=BatchScreeningResponse)
def screen_pending_for_job(job_id: int, db: Session = Depends(get_db)):
    """Screen all Pending applications belonging to a given job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    pending_apps = (
        db.query(Application)
        .filter(Application.job_id == job_id, Application.ai_status == "Pending")
        .all()
    )

    screened = 0
    failed: list[BatchScreeningFailure] = []

    for app in pending_apps:
        try:
            execute_application_screening(db, app.id)
            screened += 1
        except AIConfigurationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            db.rollback()
            failed.append(BatchScreeningFailure(application_id=app.id, error=str(exc)))

    return BatchScreeningResponse(job_id=job_id, screened=screened, failed=failed)
