"""Agent 4: Candidate Evaluation Agent — scores holistic fit, strengths, and concerns."""

from app.ai.graph.state import ScreeningState
from app.ai.llm import get_gemini_llm
from app.ai.prompts.screening_prompts import EVALUATE_CANDIDATE_AGENT_PROMPT
from app.schemas.schemas import CandidateEvaluationReport


def candidate_evaluation_agent(state: ScreeningState) -> dict:
    """Evaluate holistic candidate readiness using outputs from Agents 1, 2, and 3."""
    jd = state.get("jd_analysis") or {}
    llm = get_gemini_llm(temperature=0.1)
    chain = EVALUATE_CANDIDATE_AGENT_PROMPT | llm.with_structured_output(CandidateEvaluationReport)

    evaluation: CandidateEvaluationReport = chain.invoke(
        {
            "job_title": state["job_title"],
            "experience_level": state.get("experience_level", ""),
            "seniority_expectations": jd.get("seniority_expectations") or state.get("experience_level", ""),
            "candidate_name": state.get("full_name", "Candidate"),
            "years_experience": state.get("years_experience", 0.0),
            "education": state.get("education", "Not specified"),
            "experience_summary": state.get("experience_summary", "Not provided"),
            "skills_score": state.get("skills_score", 0.0),
            "experience_score": state.get("experience_score", 0.0),
            "matched_skills": ", ".join(state.get("matched_skills", [])) or "None",
            "missing_skills": ", ".join(state.get("missing_skills", [])) or "None",
            "transferable_skills": ", ".join(state.get("transferable_skills", [])) or "None",
            "match_summary": state.get("match_summary", ""),
        }
    )

    return {
        "overall_score": round(float(evaluation.overall_score), 1),
        "strengths": evaluation.strengths,
        "concerns": evaluation.concerns,
        "summary_reasoning": evaluation.summary_reasoning.strip(),
    }
