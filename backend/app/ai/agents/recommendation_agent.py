"""Agent 5: Recruitment Recommendation Agent — status decision, next steps, questions, and email."""

from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import RECOMMENDATION_PROMPT
from app.schemas.schemas import RecruitmentRecommendation
from app.utils.helpers import format_email_draft


def determine_ai_status(overall_score: float, shortlist_cut: int = 75, review_cut: int = 50) -> str:
    """Assign deterministic status based on the recruiter's configured job thresholds."""
    if overall_score >= shortlist_cut:
        return "Shortlisted"
    if overall_score >= review_cut:
        return "Under Review"
    return "Rejected"


def recruitment_recommendation_agent(state: ScreeningState) -> dict:
    """Produce final recommendation rationale, next steps, questions, and email draft via Gemini."""
    score = float(state.get("overall_score", 0.0))
    shortlist_cut = state.get("shortlist_threshold", 75)
    review_cut = state.get("review_threshold", 50)
    ai_status = determine_ai_status(score, shortlist_cut, review_cut)

    llm = get_gemini_llm(temperature=0.3)
    chain = RECOMMENDATION_PROMPT | llm.with_structured_output(RecruitmentRecommendation)

    recommendation: RecruitmentRecommendation = chain.invoke(
        {
            "candidate_name": state.get("full_name", "Candidate"),
            "job_title": state["job_title"],
            "ai_status": ai_status,
            "overall_score": score,
            "shortlist_threshold": shortlist_cut,
            "review_threshold": review_cut,
            "strengths": "; ".join(state.get("strengths", [])) or "Not highlighted",
            "concerns": "; ".join(state.get("concerns", [])) or "None highlighted",
            "matched_skills": ", ".join(state.get("matched_skills", [])) or "None",
            "missing_skills": ", ".join(state.get("missing_skills", [])) or "None",
            "summary_reasoning": state.get("summary_reasoning", ""),
        }
    )

    questions = [] if ai_status == "Rejected" else recommendation.questions

    return {
        "ai_status": ai_status,
        "recommendation_rationale": recommendation.recommendation_rationale.strip(),
        "next_steps": recommendation.next_steps,
        "interview_questions": questions,
        "email_draft": format_email_draft(recommendation.email_subject, recommendation.email_body),
    }
