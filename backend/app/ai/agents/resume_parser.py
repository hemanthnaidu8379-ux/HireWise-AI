"""Agent 1: Resume Parser Agent — extracts structured candidate details using Gemini."""

from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import PARSE_RESUME_PROMPT
from app.schemas.schemas import ParsedResumeProfile


def resume_parser_agent(state: ScreeningState) -> dict:
    """Parse raw resume text into a structured candidate profile via Gemini."""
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
        "experience_summary": profile.experience_summary.strip(),
    }
