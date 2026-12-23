"""Agent 2: Job Description Analyzer Agent — analyzes and normalizes JD requirements."""

import hashlib
import json

from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import ANALYZE_JOB_DESCRIPTION_PROMPT
from app.schemas.schemas import JobDescriptionAnalysis

# In-memory cache keyed by content hash of job fields to avoid redundant Gemini calls
# when screening multiple candidates for the same unchanged job posting.
_JD_ANALYSIS_CACHE: dict[str, dict] = {}


def _build_jd_cache_key(state: ScreeningState) -> str:
    payload = {
        "job_title": state.get("job_title", ""),
        "job_department": state.get("job_department", ""),
        "experience_level": state.get("experience_level", ""),
        "job_description": state.get("job_description", ""),
        "required_skills": state.get("required_skills", []),
        "nice_to_have_skills": state.get("nice_to_have_skills", []),
    }
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def clear_jd_analysis_cache() -> None:
    """Clear the cached job description analyses (useful for tests)."""
    _JD_ANALYSIS_CACHE.clear()


def job_description_analyzer_agent(state: ScreeningState) -> dict:
    """Analyze the job posting with Gemini into structured hiring criteria (cached per JD hash)."""
    cache_key = _build_jd_cache_key(state)
    cached = _JD_ANALYSIS_CACHE.get(cache_key)
    if cached is not None:
        return {"jd_analysis": dict(cached)}

    llm = get_gemini_llm(temperature=0.0)
    chain = ANALYZE_JOB_DESCRIPTION_PROMPT | llm.with_structured_output(JobDescriptionAnalysis)

    analysis: JobDescriptionAnalysis = chain.invoke(
        {
            "job_title": state["job_title"],
            "job_department": state.get("job_department", ""),
            "experience_level": state.get("experience_level", ""),
            "required_skills": ", ".join(state.get("required_skills", [])) or "See job description",
            "nice_to_have_skills": ", ".join(state.get("nice_to_have_skills", [])) or "None specified",
            "job_description": state["job_description"],
        }
    )

    result = {
        "core_skills": analysis.core_skills,
        "preferred_skills": analysis.preferred_skills,
        "key_responsibilities": analysis.key_responsibilities,
        "seniority_expectations": analysis.seniority_expectations.strip(),
        "domain_summary": analysis.domain_summary.strip(),
    }
    _JD_ANALYSIS_CACHE[cache_key] = result
    return {"jd_analysis": dict(result)}
