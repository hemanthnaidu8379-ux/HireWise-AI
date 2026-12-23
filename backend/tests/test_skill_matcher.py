"""Unit tests for deterministic skill normalization, aliases, and reconciliation."""

from unittest.mock import patch

from langchain_core.runnables import RunnableLambda

from app.ai.agents.candidate_matcher import candidate_matching_agent
from app.schemas.schemas import CandidateMatchReport
from app.utils.skill_matcher import (
    expand_satisfied_keys,
    normalize_skill_key,
    reconcile_skills,
)


def test_normalize_skill_key_aliases():
    assert normalize_skill_key("React.js") == "react"
    assert normalize_skill_key("ReactJS") == "react"
    assert normalize_skill_key("NodeJS") == "node.js"
    assert normalize_skill_key("  TS  ") == "typescript"
    assert normalize_skill_key("JS") == "javascript"
    assert normalize_skill_key("TailwindCSS") == "tailwind css"
    assert normalize_skill_key("Postgres") == "postgresql"
    assert normalize_skill_key("Fast API") == "fastapi"


def test_sql_engines_satisfy_generic_sql_parent():
    for db_skill in ("MySQL", "PostgreSQL", "Postgres", "SQLite", "SQL Server", "MSSQL", "Oracle", "MariaDB"):
        satisfied = expand_satisfied_keys([db_skill])
        assert "sql" in satisfied, f"{db_skill} should satisfy generic SQL"


def test_rahul_kumar_scenario_mysql_satisfies_sql_and_excludes_preferred():
    matched, missing = reconcile_skills(
        matched_skills=["Python", "React", "MySQL"],
        missing_skills=["FastAPI", "TypeScript", "SQL", "Tailwind CSS", "Docker", "LangChain"],
        candidate_skills=["Python", "Java", "HTML", "CSS", "JavaScript", "React", "Node.js", "MySQL", "Git"],
        core_skills=["Python", "FastAPI", "React", "TypeScript", "SQL"],
        preferred_skills=["LangChain", "Tailwind CSS", "Docker"],
    )
    assert matched == ["Python", "React", "MySQL"]
    assert missing == ["FastAPI", "TypeScript"]
    assert "SQL" not in missing
    assert "Tailwind CSS" not in missing
    assert "Docker" not in missing
    assert "LangChain" not in missing


def test_react_js_alias_matches_react_and_prevents_overlap():
    matched, missing = reconcile_skills(
        matched_skills=["React.js", "react", "Python"],
        missing_skills=["React", "TypeScript", "FastAPI"],
        candidate_skills=["React.js", "Python"],
        core_skills=["React", "Python", "TypeScript", "FastAPI"],
        preferred_skills=[],
    )
    # Deduplicated by alias and never present in both matched & missing
    assert matched == ["React.js", "Python"]
    assert missing == ["TypeScript", "FastAPI"]


def test_preferred_skill_kept_if_also_required_in_core():
    matched, missing = reconcile_skills(
        matched_skills=["Python"],
        missing_skills=["Docker", "LangChain"],
        candidate_skills=["Python"],
        core_skills=["Python", "Docker"],
        preferred_skills=["Docker", "LangChain"],
    )
    assert matched == ["Python"]
    assert missing == ["Docker"]


def test_postgresql_and_sqlite_satisfy_sql_requirement():
    for db_skill in ("PostgreSQL", "SQLite"):
        matched, missing = reconcile_skills(
            matched_skills=["Python", db_skill],
            missing_skills=["SQL", "FastAPI"],
            candidate_skills=["Python", db_skill],
            core_skills=["Python", "SQL", "FastAPI"],
            preferred_skills=[],
        )
        assert db_skill in matched
        assert missing == ["FastAPI"]


def test_candidate_matching_agent_applies_reconciliation():
    class _FakeLLM:
        def with_structured_output(self, _schema):
            return RunnableLambda(
                lambda _prompt: CandidateMatchReport(
                    skills_score=60.0,
                    experience_score=72.0,
                    matched_skills=["Python", "React.js", "MySQL"],
                    missing_skills=["FastAPI", "TypeScript", "SQL", "React", "Docker", "Tailwind CSS"],
                    transferable_skills=["JavaScript", "Node.js"],
                    match_summary="Good entry-level match with Python, React.js, and MySQL.",
                )
            )

    state = {
        "raw_resume_text": "Rahul Kumar\nSkills: Python, React.js, MySQL, JavaScript, Node.js",
        "job_title": "Junior Full-Stack Developer",
        "job_department": "Engineering",
        "experience_level": "Entry Level (0-2 yrs)",
        "required_skills": ["Python", "FastAPI", "React", "TypeScript", "SQL"],
        "nice_to_have_skills": ["LangChain", "Tailwind CSS", "Docker"],
        "full_name": "Rahul Kumar",
        "parsed_skills": ["Python", "React.js", "MySQL", "JavaScript", "Node.js"],
        "years_experience": 0.5,
        "education": "B.Tech CS",
        "experience_summary": "Fresher with full-stack academic projects.",
        "jd_analysis": {
            "core_skills": ["Python", "FastAPI", "React", "TypeScript", "SQL"],
            "preferred_skills": ["LangChain", "Tailwind CSS", "Docker"],
            "key_responsibilities": ["Build APIs", "Work with SQL databases"],
            "seniority_expectations": "Entry Level (0-2 yrs)",
            "domain_summary": "Full-stack web apps",
        },
    }

    with patch("app.ai.agents.candidate_matcher.get_gemini_llm", return_value=_FakeLLM()):
        output = candidate_matching_agent(state)

    assert output["matched_skills"] == ["Python", "React.js", "MySQL"]
    assert output["missing_skills"] == ["FastAPI", "TypeScript"]
    assert output["skills_score"] == 60.0
    assert output["transferable_skills"] == ["JavaScript", "Node.js"]
