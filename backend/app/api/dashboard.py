"""FastAPI route providing dashboard KPIs and chart data."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.db.models import Application, Candidate, Job
from app.schemas.schemas import DashboardStats, ScoreBucket
from app.services.serializers import serialize_application_summary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_jobs = db.query(Job).count()
    total_candidates = db.query(Candidate).count()

    applications = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.screening_result),
        )
        .order_by(Application.updated_at.desc())
        .all()
    )

    shortlisted = sum(1 for a in applications if a.final_status == "Shortlisted")
    under_review = sum(1 for a in applications if a.final_status == "Under Review")
    rejected = sum(1 for a in applications if a.final_status == "Rejected")
    pending = sum(1 for a in applications if a.final_status == "Pending")

    scores = [a.screening_result.overall_score for a in applications if a.screening_result is not None]
    average_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    buckets = [
        ScoreBucket(range="0-24", count=sum(1 for s in scores if s < 25)),
        ScoreBucket(range="25-49", count=sum(1 for s in scores if 25 <= s < 50)),
        ScoreBucket(range="50-74", count=sum(1 for s in scores if 50 <= s < 75)),
        ScoreBucket(range="75-100", count=sum(1 for s in scores if s >= 75)),
    ]

    recent = [
        serialize_application_summary(app)
        for app in applications[:6]
    ]

    return DashboardStats(
        total_jobs=total_jobs,
        total_candidates=total_candidates,
        total_applications=len(applications),
        shortlisted_count=shortlisted,
        under_review_count=under_review,
        rejected_count=rejected,
        pending_count=pending,
        average_score=average_score,
        recent_screenings=recent,
        score_distribution=buckets,
    )
