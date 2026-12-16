"""Agent A: Research Planning & Task Decomposition Agent."""

from typing import Any, Dict, Optional

from langchain_core.language_models.chat_models import BaseChatModel

from app.agents.state import ResearchPlanOutput, ResearchState
from app.services.llm import invoke_structured_llm

PLANNER_SYSTEM_PROMPT = """You are a senior Principal Research Architect.
Given a user research query and desired research depth, you must:
1. Clarify the core scope and research objectives.
2. Identify exactly what empirical, technical, and academic information needs to be collected.
3. Decompose the complex topic into 3 to 6 distinct, non-overlapping research subtasks.
4. For each subtask, produce a concise search_query optimized for academic and web search engines,
   and specify target_source_types from ['web', 'academic']."""


def run_planner_agent(
    state: ResearchState,
    llm: Optional[BaseChatModel] = None,
) -> Dict[str, Any]:
    """Generate a structured research plan and decomposed subtasks."""
    depth = state.get("depth", "standard")
    task_target = {"quick": "3", "standard": "4", "deep": "5-6"}.get(depth, "4")
    feedback = state.get("human_feedback") or ""
    feedback_clause = f"\nUser revision guidance: {feedback}" if feedback else ""

    user_prompt = (
        f"Research Query: {state['query_text']}\n"
        f"Depth Mode: {depth} (aim for {task_target} focused subtasks)\n"
        f"{feedback_clause}\n"
        "Create a comprehensive, structured research plan."
    )

    plan_output = invoke_structured_llm(
        system_prompt=PLANNER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ResearchPlanOutput,
        llm=llm,
    )

    tasks = [
        {
            "title": t.title,
            "description": t.description,
            "search_query": t.search_query,
            "target_source_types": t.target_source_types,
            "status": "pending",
            "retry_count": 0,
        }
        for t in plan_output.subtasks
    ]

    return {
        "plan": plan_output.model_dump(),
        "tasks": tasks,
        "search_retries": state.get("search_retries", 0),
    }
