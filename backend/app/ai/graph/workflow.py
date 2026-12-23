"""Compiles and runs the sequential HireWise AI five-agent LangGraph workflow.

Execution order:
    START
      -> extract_resume_text (Python file text check/extraction)
      -> resume_parser_agent (Agent 1 - Gemini)
      -> job_description_analyzer_agent (Agent 2 - Gemini, cached per JD hash)
      -> candidate_matching_agent (Agent 3 - Gemini)
      -> candidate_evaluation_agent (Agent 4 - Gemini)
      -> recruitment_recommendation_agent (Agent 5 - Threshold rule + Gemini)
      -> END
"""

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from app.ai.graph.nodes import (
    candidate_evaluation_agent,
    candidate_matching_agent,
    extract_resume_text_node,
    job_description_analyzer_agent,
    recruitment_recommendation_agent,
    resume_parser_agent,
)
from app.ai.graph.state import ScreeningState


@lru_cache
def build_screening_graph():
    """Compile the sequential five-agent LangGraph screening pipeline once."""
    graph = StateGraph(ScreeningState)

    # Pre-step: ensure raw resume text is available
    graph.add_node("extract_resume_text", extract_resume_text_node)

    # Five dedicated AI agent nodes (each calls Gemini with structured output)
    graph.add_node("resume_parser_agent", resume_parser_agent)
    graph.add_node("job_description_analyzer_agent", job_description_analyzer_agent)
    graph.add_node("candidate_matching_agent", candidate_matching_agent)
    graph.add_node("candidate_evaluation_agent", candidate_evaluation_agent)
    graph.add_node("recruitment_recommendation_agent", recruitment_recommendation_agent)

    # Strict sequential flow passing shared ScreeningState forward
    graph.add_edge(START, "extract_resume_text")
    graph.add_edge("extract_resume_text", "resume_parser_agent")
    graph.add_edge("resume_parser_agent", "job_description_analyzer_agent")
    graph.add_edge("job_description_analyzer_agent", "candidate_matching_agent")
    graph.add_edge("candidate_matching_agent", "candidate_evaluation_agent")
    graph.add_edge("candidate_evaluation_agent", "recruitment_recommendation_agent")
    graph.add_edge("recruitment_recommendation_agent", END)

    return graph.compile()


def run_screening_pipeline(initial_state: ScreeningState) -> ScreeningState:
    """Execute the compiled five-agent LangGraph workflow and return final state."""
    compiled = build_screening_graph()
    return compiled.invoke(initial_state)
