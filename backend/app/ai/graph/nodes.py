"""LangGraph node exports for the HireWise AI five-agent screening pipeline.

The five dedicated Gemini-powered agent nodes live in ``app/ai/agents/``:
1. ``resume_parser_agent``
2. ``job_description_analyzer_agent``
3. ``candidate_matching_agent``
4. ``candidate_evaluation_agent``
5. ``recruitment_recommendation_agent``

Legacy node functions below are retained for backward compatibility.
"""

from app.ai.agents import (
    candidate_evaluation_agent,
    candidate_matching_agent,
    job_description_analyzer_agent,
    recruitment_recommendation_agent,
    resume_parser_agent,
)
from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import (
    EVALUATE_CANDIDATE_PROMPT,
    PARSE_RESUME_PROMPT,
    REJECTION_EMAIL_PROMPT,
    REVIEW_KIT_PROMPT,
    SHORTLIST_KIT_PROMPT,
)
from app.schemas.schemas import (
    CandidateEvaluation,
    InterviewAndEmailOutput,
    ParsedResumeProfile,
)
from app.services.resume_parser import extract_text_from_file
from app.utils.helpers import format_email_draft

MAX_RESUME_CHARS = 15000


def extract_resume_text_node(state: ScreeningState) -> dict:
    """Node 1: Reuse stored resume text or extract it from the uploaded file."""
    existing = (state.get("raw_resume_text") or "").strip()
    if len(existing) >= 20:
        return {"raw_resume_text": existing[:MAX_RESUME_CHARS]}
    text = extract_text_from_file(state["resume_path"])
    return {"raw_resume_text": text[:MAX_RESUME_CHARS]}


def parse_candidate_profile_node(state: ScreeningState) -> dict:
    """Node 2: Use Gemini + structured output to extract candidate profile details."""
    llm = get_gemini_llm(temperature=0.0)
    chain = PARSE_RESUME_PROMPT | llm.with_structured_output(ParsedResumeProfile)
    profile: ParsedResumeProfile = chain.invoke({"resume_text": state["raw_resume_text"]})
    return {
        "full_name": profile.full_name.strip() or "Unknown Candidate",
        "email": profile.email.strip(),
        "phone": profile.phone.strip(),
        "parsed_skills": profile.skills,
        "years_experience": profile.years_experience,
        "education": profile.education.strip(),
    }


def evaluate_candidate_node(state: ScreeningState) -> dict:
    """Node 3: Score the candidate against the job description and assign status."""
    llm = get_gemini_llm(temperature=0.1)
    chain = EVALUATE_CANDIDATE_PROMPT | llm.with_structured_output(CandidateEvaluation)

    evaluation: CandidateEvaluation = chain.invoke(
        {
            "job_title": state["job_title"],
            "job_department": state["job_department"],
            "experience_level": state["experience_level"],
            "required_skills": ", ".join(state.get("required_skills", [])) or "See job description",
            "nice_to_have_skills": ", ".join(state.get("nice_to_have_skills", [])) or "None specified",
            "job_description": state["job_description"],
            "candidate_name": state.get("full_name", "Candidate"),
            "candidate_skills": ", ".join(state.get("parsed_skills", [])) or "Not listed",
            "years_experience": state.get("years_experience", 0.0),
            "education": state.get("education", "Not specified"),
            "resume_text": state["raw_resume_text"][:8000],
        }
    )

    shortlist_cut = state.get("shortlist_threshold", 75)
    review_cut = state.get("review_threshold", 50)
    score = float(evaluation.overall_score)

    if score >= shortlist_cut:
        ai_status = "Shortlisted"
    elif score >= review_cut:
        ai_status = "Under Review"
    else:
        ai_status = "Rejected"

    return {
        "overall_score": round(score, 1),
        "skills_score": round(float(evaluation.skills_score), 1),
        "experience_score": round(float(evaluation.experience_score), 1),
        "matched_skills": evaluation.matched_skills,
        "missing_skills": evaluation.missing_skills,
        "summary_reasoning": evaluation.summary_reasoning.strip(),
        "ai_status": ai_status,
    }


def route_by_status(state: ScreeningState) -> str:
    """Conditional edge router sending each candidate down the matching branch."""
    status = state.get("ai_status", "Under Review")
    if status == "Shortlisted":
        return "shortlisted"
    if status == "Under Review":
        return "under_review"
    return "rejected"


def generate_shortlist_kit_node(state: ScreeningState) -> dict:
    """Node 4a: Generate interview questions + interview invite email."""
    llm = get_gemini_llm(temperature=0.35)
    chain = SHORTLIST_KIT_PROMPT | llm.with_structured_output(InterviewAndEmailOutput)
    output: InterviewAndEmailOutput = chain.invoke(
        {
            "candidate_name": state.get("full_name", "Candidate"),
            "job_title": state["job_title"],
            "overall_score": state.get("overall_score", 0),
            "matched_skills": ", ".join(state.get("matched_skills", [])) or "General fit",
            "missing_skills": ", ".join(state.get("missing_skills", [])) or "None",
            "summary_reasoning": state.get("summary_reasoning", ""),
        }
    )
    return {
        "interview_questions": output.questions,
        "email_draft": format_email_draft(output.email_subject, output.email_body),
    }


def generate_review_kit_node(state: ScreeningState) -> dict:
    """Node 4b: Generate clarification questions + under-review status email."""
    llm = get_gemini_llm(temperature=0.3)
    chain = REVIEW_KIT_PROMPT | llm.with_structured_output(InterviewAndEmailOutput)
    output: InterviewAndEmailOutput = chain.invoke(
        {
            "candidate_name": state.get("full_name", "Candidate"),
            "job_title": state["job_title"],
            "overall_score": state.get("overall_score", 0),
            "matched_skills": ", ".join(state.get("matched_skills", [])) or "Some relevant skills",
            "missing_skills": ", ".join(state.get("missing_skills", [])) or "Needs clarification",
            "summary_reasoning": state.get("summary_reasoning", ""),
        }
    )
    return {
        "interview_questions": output.questions,
        "email_draft": format_email_draft(output.email_subject, output.email_body),
    }


def generate_rejection_email_node(state: ScreeningState) -> dict:
    """Node 4c: Draft a polite, constructive rejection email."""
    llm = get_gemini_llm(temperature=0.3)
    chain = REJECTION_EMAIL_PROMPT | llm.with_structured_output(InterviewAndEmailOutput)
    output: InterviewAndEmailOutput = chain.invoke(
        {
            "candidate_name": state.get("full_name", "Candidate"),
            "job_title": state["job_title"],
            "matched_skills": ", ".join(state.get("matched_skills", [])) or "None highlighted",
            "missing_skills": ", ".join(state.get("missing_skills", [])) or "Core requirements",
        }
    )
    return {
        "interview_questions": [],
        "email_draft": format_email_draft(output.email_subject, output.email_body),
    }
