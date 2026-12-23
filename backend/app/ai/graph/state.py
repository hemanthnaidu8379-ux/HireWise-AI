"""State definition shared across all nodes in the LangGraph screening workflow."""

from typing import List, TypedDict


class ScreeningState(TypedDict, total=False):
    # Inputs supplied before graph starts
    resume_path: str
    raw_resume_text: str
    job_title: str
    job_department: str
    job_description: str
    required_skills: List[str]
    nice_to_have_skills: List[str]
    experience_level: str
    shortlist_threshold: int
    review_threshold: int

    # Output of Agent 1: resume_parser_agent
    full_name: str
    email: str
    phone: str
    parsed_skills: List[str]
    years_experience: float
    education: str
    experience_summary: str

    # Output of Agent 2: job_description_analyzer_agent
    jd_analysis: dict

    # Output of Agent 3: candidate_matching_agent
    skills_score: float
    experience_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    transferable_skills: List[str]
    match_summary: str

    # Output of Agent 4: candidate_evaluation_agent
    overall_score: float
    strengths: List[str]
    concerns: List[str]
    summary_reasoning: str

    # Output of Agent 5: recruitment_recommendation_agent
    ai_status: str  # "Shortlisted" | "Under Review" | "Rejected"
    recommendation_rationale: str
    next_steps: List[str]
    interview_questions: List[str]
    email_draft: str
