"""Unit and integration tests for the five-agent sequential LangGraph workflow.

All Gemini calls are mocked so tests run fast and consume zero API quota.
"""

from unittest.mock import patch

from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from app.ai.agents import (
    candidate_evaluation_agent,
    candidate_matching_agent,
    clear_jd_analysis_cache,
    determine_ai_status,
    job_description_analyzer_agent,
    recruitment_recommendation_agent,
    resume_parser_agent,
)
from app.ai.graph.workflow import build_screening_graph, run_screening_pipeline
from app.db.database import init_db
from app.main import app
from app.schemas.schemas import (
    CandidateEvaluationReport,
    CandidateMatchReport,
    JobDescriptionAnalysis,
    ParsedResumeProfile,
    RecruitmentRecommendation,
)

init_db()
client = TestClient(app)


class FakeGeminiLLM:
    """Minimal mock mimicking ChatGoogleGenerativeAI.with_structured_output()."""

    def __init__(self, responses_by_schema: dict, call_log: list | None = None):
        self.responses_by_schema = responses_by_schema
        self.call_log = call_log if call_log is not None else []

    def with_structured_output(self, schema):
        def _invoke(prompt_value):
            self.call_log.append((schema.__name__, prompt_value.to_string()))
            response = self.responses_by_schema[schema]
            return response(prompt_value) if callable(response) else response

        return RunnableLambda(_invoke)


def _sample_state(**overrides):
    state = {
        "resume_path": "",
        "raw_resume_text": (
            "Aarav Sharma\nEmail: aarav@example.com\nPhone: +91-9999900000\n"
            "Skills: Python, FastAPI, React, TypeScript, SQLite\n"
            "Experience: 2 years building FastAPI APIs and React dashboards.\n"
            "Education: B.Tech CS, 2023"
        ),
        "job_title": "Junior Full-Stack Developer",
        "job_department": "Engineering",
        "job_description": "Build FastAPI REST APIs, SQLite models, and React TypeScript UIs.",
        "required_skills": ["Python", "FastAPI", "React", "TypeScript", "SQL"],
        "nice_to_have_skills": ["LangChain", "Docker"],
        "experience_level": "Entry Level (0-2 yrs)",
        "shortlist_threshold": 75,
        "review_threshold": 50,
    }
    state.update(overrides)
    return state


def _sample_responses(overall_score: float = 86.0, questions: list[str] | None = None):
    return {
        ParsedResumeProfile: ParsedResumeProfile(
            full_name="Aarav Sharma",
            email="aarav@example.com",
            phone="+91-9999900000",
            skills=["Python", "FastAPI", "React", "TypeScript", "SQLite"],
            years_experience=2.0,
            education="B.Tech CS, 2023",
            experience_summary="2 years building FastAPI services and React TypeScript dashboards.",
        ),
        JobDescriptionAnalysis: JobDescriptionAnalysis(
            core_skills=["Python", "FastAPI", "React", "TypeScript", "SQL"],
            preferred_skills=["LangChain", "Docker"],
            key_responsibilities=["Build REST APIs", "Create React dashboards"],
            seniority_expectations="0-2 years of full-stack web development.",
            domain_summary="Full-stack recruitment automation web application.",
        ),
        CandidateMatchReport: CandidateMatchReport(
            skills_score=90.0,
            experience_score=82.0,
            matched_skills=["Python", "FastAPI", "React", "TypeScript"],
            missing_skills=["Docker"],
            transferable_skills=["SQLite"],
            match_summary="Strong alignment on core backend and frontend stack.",
        ),
        CandidateEvaluationReport: CandidateEvaluationReport(
            overall_score=overall_score,
            strengths=["Built FastAPI services", "Hands-on React + TypeScript"],
            concerns=["Docker experience not listed"],
            summary_reasoning="Candidate matches core technical skills and seniority expectations well.",
        ),
        RecruitmentRecommendation: RecruitmentRecommendation(
            recommendation_rationale="Strong fit across required full-stack skills.",
            next_steps=["Schedule technical interview", "Probe SQL optimization"],
            questions=questions
            if questions is not None
            else ["How do you structure FastAPI dependencies?", "Explain React state updates."],
            email_subject="Interview Invitation - Junior Full-Stack Developer",
            email_body="Hi Aarav, we would love to invite you for an interview.",
        ),
    }


def test_agent_1_resume_parser():
    fake = FakeGeminiLLM(_sample_responses())
    with patch("app.ai.agents.resume_parser.get_gemini_llm", return_value=fake):
        output = resume_parser_agent(_sample_state())
    assert output["full_name"] == "Aarav Sharma"
    assert output["email"] == "aarav@example.com"
    assert "FastAPI" in output["parsed_skills"]
    assert output["years_experience"] == 2.0
    assert fake.call_log[0][0] == "ParsedResumeProfile"


def test_agent_2_jd_analyzer_and_cache():
    clear_jd_analysis_cache()
    calls = []
    fake = FakeGeminiLLM(_sample_responses(), calls)
    state = _sample_state()

    with patch("app.ai.agents.jd_analyzer.get_gemini_llm", return_value=fake):
        first = job_description_analyzer_agent(state)
        second = job_description_analyzer_agent(state)
        changed = job_description_analyzer_agent({**state, "job_title": "Senior Backend Engineer"})

    assert first["jd_analysis"]["core_skills"] == ["Python", "FastAPI", "React", "TypeScript", "SQL"]
    assert second["jd_analysis"] == first["jd_analysis"]
    assert changed["jd_analysis"] == first["jd_analysis"]
    # First call invokes Gemini, second hits cache, modified JD invokes Gemini again
    assert len(calls) == 2


def test_agent_3_candidate_matcher_receives_agent_1_and_2_data():
    calls = []
    fake = FakeGeminiLLM(_sample_responses(), calls)
    state = _sample_state(
        full_name="Aarav Sharma",
        parsed_skills=["Python", "FastAPI", "React", "TypeScript", "SQLite"],
        years_experience=2.0,
        education="B.Tech CS, 2023",
        experience_summary="Built REST APIs and React dashboards.",
        jd_analysis={
            "core_skills": ["Python", "FastAPI", "SQL"],
            "preferred_skills": ["Docker"],
            "key_responsibilities": ["Ship APIs"],
            "seniority_expectations": "0-2 years",
            "domain_summary": "Full-stack web apps",
        },
    )
    with patch("app.ai.agents.candidate_matcher.get_gemini_llm", return_value=fake):
        output = candidate_matching_agent(state)

    assert output["skills_score"] == 90.0
    assert output["experience_score"] == 82.0
    assert "Python" in output["matched_skills"]
    assert "SQLite" in output["transferable_skills"]
    prompt_text = calls[0][1]
    assert "Full-stack web apps" in prompt_text  # From Agent 2
    assert "Aarav Sharma" in prompt_text  # From Agent 1


def test_agent_4_candidate_evaluator_receives_match_report():
    calls = []
    fake = FakeGeminiLLM(_sample_responses(overall_score=88.5), calls)
    state = _sample_state(
        full_name="Aarav Sharma",
        skills_score=90.0,
        experience_score=82.0,
        matched_skills=["Python", "FastAPI"],
        missing_skills=["Docker"],
        transferable_skills=["SQLite"],
        match_summary="Strong alignment on core stack.",
        jd_analysis={"seniority_expectations": "0-2 years"},
    )
    with patch("app.ai.agents.candidate_evaluator.get_gemini_llm", return_value=fake):
        output = candidate_evaluation_agent(state)

    assert output["overall_score"] == 88.5
    assert len(output["strengths"]) == 2
    assert "Strong alignment on core stack." in calls[0][1]


def test_agent_5_recommendation_respects_thresholds():
    assert determine_ai_status(75, 75, 50) == "Shortlisted"
    assert determine_ai_status(60, 75, 50) == "Under Review"
    assert determine_ai_status(49.9, 75, 50) == "Rejected"

    # Shortlisted keeps questions
    fake_short = FakeGeminiLLM(_sample_responses(questions=["Q1", "Q2"]))
    with patch("app.ai.agents.recommendation_agent.get_gemini_llm", return_value=fake_short):
        short_out = recruitment_recommendation_agent(_sample_state(overall_score=80.0))
    assert short_out["ai_status"] == "Shortlisted"
    assert short_out["interview_questions"] == ["Q1", "Q2"]
    assert "Subject: Interview Invitation" in short_out["email_draft"]

    # Rejected forces empty questions list regardless of LLM output
    fake_rej = FakeGeminiLLM(_sample_responses(questions=["Should be cleared"]))
    with patch("app.ai.agents.recommendation_agent.get_gemini_llm", return_value=fake_rej):
        rej_out = recruitment_recommendation_agent(_sample_state(overall_score=30.0))
    assert rej_out["ai_status"] == "Rejected"
    assert rej_out["interview_questions"] == []


def test_graph_structure_and_sequential_execution():
    clear_jd_analysis_cache()
    graph_nodes = set(build_screening_graph().get_graph().nodes.keys())
    expected_agents = {
        "extract_resume_text",
        "resume_parser_agent",
        "job_description_analyzer_agent",
        "candidate_matching_agent",
        "candidate_evaluation_agent",
        "recruitment_recommendation_agent",
    }
    assert expected_agents.issubset(graph_nodes)

    call_log = []
    fake = FakeGeminiLLM(_sample_responses(overall_score=86.0), call_log)

    with (
        patch("app.ai.agents.resume_parser.get_gemini_llm", return_value=fake),
        patch("app.ai.agents.jd_analyzer.get_gemini_llm", return_value=fake),
        patch("app.ai.agents.candidate_matcher.get_gemini_llm", return_value=fake),
        patch("app.ai.agents.candidate_evaluator.get_gemini_llm", return_value=fake),
        patch("app.ai.agents.recommendation_agent.get_gemini_llm", return_value=fake),
    ):
        final_state = run_screening_pipeline(_sample_state())

    # Exact sequential order of all five Gemini-backed agents
    executed_schemas = [entry[0] for entry in call_log]
    assert executed_schemas == [
        "ParsedResumeProfile",
        "JobDescriptionAnalysis",
        "CandidateMatchReport",
        "CandidateEvaluationReport",
        "RecruitmentRecommendation",
    ]

    assert final_state["full_name"] == "Aarav Sharma"
    assert "core_skills" in final_state["jd_analysis"]
    assert final_state["skills_score"] == 90.0
    assert final_state["overall_score"] == 86.0
    assert final_state["ai_status"] == "Shortlisted"
    assert "Subject: Interview Invitation" in final_state["email_draft"]


def test_screening_api_end_to_end_preserves_override():
    clear_jd_analysis_cache()
    job_resp = client.post(
        "/api/jobs",
        json={
            "title": "5-Agent Test Role",
            "department": "Engineering",
            "description": "Temporary job to verify the 5-agent screening API end-to-end.",
            "required_skills": ["Python", "FastAPI"],
            "shortlist_threshold": 75,
            "review_threshold": 50,
        },
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]

    upload_resp = client.post(
        "/api/candidates/upload",
        data={"job_id": str(job_id), "auto_screen": "false"},
        files={
            "files": (
                "five_agent_test.txt",
                b"Aarav Sharma\nSkills: Python, FastAPI, React, TypeScript, SQLite\nExperience: 2 yrs",
                "text/plain",
            )
        },
    )
    assert upload_resp.status_code == 200
    app_id = upload_resp.json()["uploaded"][0]["id"]

    fake = FakeGeminiLLM(_sample_responses(overall_score=86.0))
    try:
        with (
            patch("app.ai.agents.resume_parser.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.jd_analyzer.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.candidate_matcher.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.candidate_evaluator.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.recommendation_agent.get_gemini_llm", return_value=fake),
        ):
            screen_resp = client.post(f"/api/screening/run/{app_id}")

        assert screen_resp.status_code == 200
        body = screen_resp.json()
        assert body["ai_status"] == "Shortlisted"
        assert body["final_status"] == "Shortlisted"
        assert body["candidate"]["experience_summary"] == "2 years building FastAPI services and React TypeScript dashboards."
        sr = body["screening_result"]
        assert sr["overall_score"] == 86.0
        assert sr["summary_reasoning"] == "Candidate matches core technical skills and seniority expectations well."
        assert sr["recommendation_rationale"] == "Strong fit across required full-stack skills."
        assert sr["next_steps"] == ["Schedule technical interview", "Probe SQL optimization"]
        assert sr["transferable_skills"] == ["SQLite"]
        assert sr["match_summary"] == "Strong alignment on core backend and frontend stack."
        assert sr["strengths"] == ["Built FastAPI services", "Hands-on React + TypeScript"]
        assert sr["concerns"] == ["Docker experience not listed"]
        assert sr["jd_analysis"]["core_skills"] == ["Python", "FastAPI", "React", "TypeScript", "SQL"]
        assert sr["jd_analysis"]["domain_summary"] == "Full-stack recruitment automation web application."

        # Verify persistence via GET /api/candidates/{app_id}
        fetched = client.get(f"/api/candidates/{app_id}")
        assert fetched.status_code == 200
        fetched_sr = fetched.json()["screening_result"]
        assert fetched_sr["jd_analysis"]["preferred_skills"] == ["LangChain", "Docker"]
        assert fetched_sr["strengths"] == ["Built FastAPI services", "Hands-on React + TypeScript"]
        assert fetched_sr["concerns"] == ["Docker experience not listed"]
        assert fetched_sr["transferable_skills"] == ["SQLite"]
        assert fetched_sr["next_steps"] == ["Schedule technical interview", "Probe SQL optimization"]
        assert fetched_sr["recommendation_rationale"] == "Strong fit across required full-stack skills."

        # Human recruiter overrides final_status
        override_resp = client.patch(
            f"/api/candidates/{app_id}/review",
            json={"final_status": "Under Review", "recruiter_notes": "Hold for panel check."},
        )
        assert override_resp.status_code == 200
        assert override_resp.json()["final_status"] == "Under Review"

        # Re-screening preserves human override while updating AI recommendation
        with (
            patch("app.ai.agents.resume_parser.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.jd_analyzer.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.candidate_matcher.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.candidate_evaluator.get_gemini_llm", return_value=fake),
            patch("app.ai.agents.recommendation_agent.get_gemini_llm", return_value=fake),
        ):
            rescreen_resp = client.post(f"/api/screening/run/{app_id}")
        assert rescreen_resp.status_code == 200
        assert rescreen_resp.json()["ai_status"] == "Shortlisted"
        assert rescreen_resp.json()["final_status"] == "Under Review"
    finally:
        client.delete(f"/api/candidates/{app_id}")
        client.delete(f"/api/jobs/{job_id}")
