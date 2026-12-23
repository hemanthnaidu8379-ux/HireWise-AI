"""Converts SQLAlchemy ORM models into typed Pydantic API response objects."""

from app.db.models import Application, Job, ScreeningResult
from app.schemas.schemas import (
    ApplicationDetail,
    ApplicationSummary,
    CandidateDetailInfo,
    JobDescriptionAnalysis,
    JobResponse,
    ScreeningResultResponse,
)
from app.utils.helpers import safe_json_loads, safe_json_loads_dict


def serialize_job(job: Job) -> JobResponse:
    app_count = len(job.applications)
    shortlisted = sum(1 for app in job.applications if app.final_status == "Shortlisted")
    return JobResponse(
        id=job.id,
        title=job.title,
        department=job.department,
        description=job.description,
        required_skills=safe_json_loads(job.required_skills),
        nice_to_have_skills=safe_json_loads(job.nice_to_have_skills),
        experience_level=job.experience_level,
        shortlist_threshold=job.shortlist_threshold,
        review_threshold=job.review_threshold,
        created_at=job.created_at,
        application_count=app_count,
        shortlisted_count=shortlisted,
    )


def serialize_screening_result(result: ScreeningResult) -> ScreeningResultResponse:
    jd_raw = safe_json_loads_dict(result.jd_analysis)
    jd_analysis = JobDescriptionAnalysis(**jd_raw) if jd_raw else None
    return ScreeningResultResponse(
        id=result.id,
        overall_score=round(result.overall_score, 1),
        skills_score=round(result.skills_score, 1),
        experience_score=round(result.experience_score, 1),
        matched_skills=safe_json_loads(result.matched_skills),
        missing_skills=safe_json_loads(result.missing_skills),
        transferable_skills=safe_json_loads(result.transferable_skills),
        match_summary=result.match_summary or "",
        strengths=safe_json_loads(result.strengths),
        concerns=safe_json_loads(result.concerns),
        summary_reasoning=result.summary_reasoning,
        recommendation_rationale=result.recommendation_rationale or "",
        next_steps=safe_json_loads(result.next_steps),
        jd_analysis=jd_analysis,
        interview_questions=safe_json_loads(result.interview_questions),
        email_draft=result.email_draft,
        screened_at=result.screened_at,
    )


def serialize_application_summary(app: Application) -> ApplicationSummary:
    res = app.screening_result
    return ApplicationSummary(
        id=app.id,
        job_id=app.job_id,
        job_title=app.job.title,
        candidate_id=app.candidate_id,
        candidate_name=app.candidate.full_name,
        candidate_email=app.candidate.email,
        resume_filename=app.candidate.resume_filename,
        ai_status=app.ai_status,
        final_status=app.final_status,
        overall_score=round(res.overall_score, 1) if res else None,
        matched_skills_count=len(safe_json_loads(res.matched_skills)) if res else 0,
        missing_skills_count=len(safe_json_loads(res.missing_skills)) if res else 0,
        applied_at=app.applied_at,
        updated_at=app.updated_at,
    )


def serialize_application_detail(app: Application) -> ApplicationDetail:
    cand = app.candidate
    preview = cand.raw_resume_text[:4000]
    return ApplicationDetail(
        id=app.id,
        job_id=app.job_id,
        job_title=app.job.title,
        job_department=app.job.department,
        job_experience_level=app.job.experience_level,
        shortlist_threshold=app.job.shortlist_threshold,
        review_threshold=app.job.review_threshold,
        ai_status=app.ai_status,
        final_status=app.final_status,
        recruiter_notes=app.recruiter_notes,
        applied_at=app.applied_at,
        updated_at=app.updated_at,
        candidate=CandidateDetailInfo(
            id=cand.id,
            full_name=cand.full_name,
            email=cand.email,
            phone=cand.phone,
            parsed_skills=safe_json_loads(cand.parsed_skills),
            years_experience=cand.years_experience,
            education=cand.education,
            experience_summary=cand.experience_summary or "",
            resume_filename=cand.resume_filename,
            raw_resume_text_preview=preview,
            created_at=cand.created_at,
        ),
        screening_result=serialize_screening_result(app.screening_result) if app.screening_result else None,
    )
