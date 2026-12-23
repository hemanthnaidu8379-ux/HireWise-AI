"""Service coordinating the LangGraph AI screening workflow with SQLite persistence."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.ai.graph.workflow import run_screening_pipeline
from app.db.models import Application, ScreeningResult
from app.utils.helpers import safe_json_dumps, safe_json_dumps_dict, safe_json_loads


def execute_application_screening(db: Session, application_id: int) -> Application:
    """Run the LangGraph screening workflow for an application and save results."""
    application = (
        db.query(Application)
        .options(
            joinedload(Application.job),
            joinedload(Application.candidate),
            joinedload(Application.screening_result),
        )
        .filter(Application.id == application_id)
        .first()
    )
    if not application:
        raise LookupError(f"Application {application_id} not found.")

    job = application.job
    candidate = application.candidate

    initial_state = {
        "resume_path": candidate.resume_path,
        "raw_resume_text": candidate.raw_resume_text,
        "job_title": job.title,
        "job_department": job.department,
        "job_description": job.description,
        "required_skills": safe_json_loads(job.required_skills),
        "nice_to_have_skills": safe_json_loads(job.nice_to_have_skills),
        "experience_level": job.experience_level,
        "shortlist_threshold": job.shortlist_threshold,
        "review_threshold": job.review_threshold,
    }

    final_state = run_screening_pipeline(initial_state)

    # Update parsed candidate profile in SQLite
    candidate.full_name = final_state.get("full_name", candidate.full_name)
    candidate.email = final_state.get("email", candidate.email)
    candidate.phone = final_state.get("phone", candidate.phone)
    candidate.parsed_skills = safe_json_dumps(final_state.get("parsed_skills", []))
    candidate.years_experience = final_state.get("years_experience")
    candidate.education = final_state.get("education", candidate.education)
    candidate.experience_summary = final_state.get("experience_summary", "")
    if final_state.get("raw_resume_text"):
        candidate.raw_resume_text = final_state["raw_resume_text"]

    # Update AI recommendation (preserve human override only if desired; here re-screening refreshes AI status
    # and sets final_status if it was still Pending or matched the old AI status).
    new_ai_status = final_state.get("ai_status", "Under Review")
    if application.final_status in ("Pending", application.ai_status):
        application.final_status = new_ai_status
    application.ai_status = new_ai_status

    # Upsert screening result row
    result = application.screening_result
    if result is None:
        result = ScreeningResult(application_id=application.id, overall_score=0.0, skills_score=0.0, experience_score=0.0)
        db.add(result)

    result.overall_score = float(final_state.get("overall_score", 0.0))
    result.skills_score = float(final_state.get("skills_score", 0.0))
    result.experience_score = float(final_state.get("experience_score", 0.0))
    result.matched_skills = safe_json_dumps(final_state.get("matched_skills", []))
    result.missing_skills = safe_json_dumps(final_state.get("missing_skills", []))
    result.transferable_skills = safe_json_dumps(final_state.get("transferable_skills", []))
    result.match_summary = final_state.get("match_summary", "").strip()
    result.strengths = safe_json_dumps(final_state.get("strengths", []))
    result.concerns = safe_json_dumps(final_state.get("concerns", []))
    result.summary_reasoning = final_state.get("summary_reasoning", "").strip()
    result.recommendation_rationale = final_state.get("recommendation_rationale", "").strip()
    result.next_steps = safe_json_dumps(final_state.get("next_steps", []))
    result.jd_analysis = safe_json_dumps_dict(final_state.get("jd_analysis"))
    result.interview_questions = safe_json_dumps(final_state.get("interview_questions", []))
    result.email_draft = final_state.get("email_draft", "")
    result.screened_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(application)
    return application
