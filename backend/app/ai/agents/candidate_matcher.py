"""Agent 3: Candidate Matching Agent — compares parsed resume against analyzed JD."""

from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import MATCH_CANDIDATE_PROMPT
from app.schemas.schemas import CandidateMatchReport
from app.utils.skill_matcher import reconcile_skills


def candidate_matching_agent(state: ScreeningState) -> dict:
    """Match candidate skills and experience against structured JD requirements via Gemini."""
    jd = state.get("jd_analysis") or {}
    core_skills = jd.get("core_skills") or state.get("required_skills", [])
    preferred_skills = jd.get("preferred_skills") or state.get("nice_to_have_skills", [])
    responsibilities = jd.get("key_responsibilities") or []

    llm = get_gemini_llm(temperature=0.1)
    chain = MATCH_CANDIDATE_PROMPT | llm.with_structured_output(CandidateMatchReport)

    match: CandidateMatchReport = chain.invoke(
        {
            "job_title": state["job_title"],
            "domain_summary": jd.get("domain_summary") or state.get("job_department", ""),
            "core_skills": ", ".join(core_skills) or "See job description",
            "preferred_skills": ", ".join(preferred_skills) or "None specified",
            "key_responsibilities": "; ".join(responsibilities) or "See job description",
            "seniority_expectations": jd.get("seniority_expectations") or state.get("experience_level", ""),
            "candidate_name": state.get("full_name", "Candidate"),
            "candidate_skills": ", ".join(state.get("parsed_skills", [])) or "Not listed",
            "years_experience": state.get("years_experience", 0.0),
            "education": state.get("education", "Not specified"),
            "experience_summary": state.get("experience_summary", "Not provided"),
            "resume_text": state["raw_resume_text"][:8000],
        }
    )

    matched_skills, missing_skills = reconcile_skills(
        matched_skills=match.matched_skills,
        missing_skills=match.missing_skills,
        candidate_skills=state.get("parsed_skills", []),
        core_skills=core_skills,
        preferred_skills=preferred_skills,
    )

    return {
        "skills_score": round(float(match.skills_score), 1),
        "experience_score": round(float(match.experience_score), 1),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "transferable_skills": match.transferable_skills,
        "match_summary": match.match_summary.strip(),
    }
