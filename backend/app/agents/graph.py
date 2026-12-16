"""LangGraph StateGraph orchestrating the autonomous research workflow with retries & HITL approval."""

import time
from typing import Any, Callable, Dict, Literal, Optional

from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.analyst import run_analyst_agent
from app.agents.collector import run_collector_agent
from app.agents.fact_checker import run_fact_checker_agent
from app.agents.planner import run_planner_agent
from app.agents.reporter import run_reporter_agent
from app.agents.researcher import run_search_agent
from app.agents.state import ResearchState
from app.services.extractor import DocumentExtractor
from app.services.rag import EmbeddingBackend
from app.services.search_tools import ResearchSearchClient


def build_research_graph(
    llm: Optional[BaseChatModel] = None,
    search_client: Optional[ResearchSearchClient] = None,
    extractor: Optional[DocumentExtractor] = None,
    embedder: Optional[EmbeddingBackend] = None,
    checkpointer: Optional[Any] = None,
    event_callback: Optional[Callable[[str, str, int, str, Dict[str, Any]], None]] = None,
):
    """Build and compile the LangGraph StateGraph for autonomous research."""
    memory = checkpointer or MemorySaver()

    def _notify(agent_name: str, stage: str, progress: int, message: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if event_callback:
            event_callback(agent_name, stage, progress, message, meta or {})

    def planner_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("PlanningAgent", "planning", 12, "Analyzing query and decomposing into research subtasks.")
        result = run_planner_agent(state, llm=llm)
        ms = int((time.perf_counter() - t0) * 1000)
        _notify(
            "PlanningAgent",
            "planning_done",
            22,
            f"Generated {len(result.get('tasks', []))} research subtasks.",
            {"duration_ms": ms, "task_count": len(result.get("tasks", []))},
        )
        return result

    def search_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("WebSearchAgent", "searching", 32, "Querying Tavily, arXiv, and Semantic Scholar APIs.")
        result = run_search_agent(state, search_client=search_client)
        ms = int((time.perf_counter() - t0) * 1000)
        _notify(
            "WebSearchAgent",
            "searching_done",
            45,
            f"Collected {len(result.get('raw_hits', []))} candidate sources.",
            {"duration_ms": ms, "raw_hits": len(result.get("raw_hits", []))},
        )
        return result

    def should_retry_search(state: ResearchState) -> Literal["search", "collector"]:
        hits = state.get("raw_hits") or []
        retries = int(state.get("search_retries", 0))
        if len(hits) < 3 and retries < 2:
            return "search"
        return "collector"

    def collector_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("DataCollectionAgent", "collecting", 54, "Extracting HTML/PDF text, deduplicating, and indexing into FAISS.")
        result = run_collector_agent(state, extractor=extractor, embedder=embedder)
        ms = int((time.perf_counter() - t0) * 1000)
        _notify(
            "DataCollectionAgent",
            "collecting_done",
            66,
            f"Indexed {result.get('chunks_indexed', 0)} chunks across {result.get('documents_count', 0)} unique documents.",
            {
                "duration_ms": ms,
                "documents_count": result.get("documents_count", 0),
                "chunks_indexed": result.get("chunks_indexed", 0),
            },
        )
        return result

    def analyst_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("ResearchAnalysisAgent", "analyzing", 74, "Synthesizing cross-source findings, comparisons, and research gaps.")
        result = run_analyst_agent(state, llm=llm, embedder=embedder)
        ms = int((time.perf_counter() - t0) * 1000)
        cand_count = len((result.get("analysis") or {}).get("candidate_findings", []))
        _notify(
            "ResearchAnalysisAgent",
            "analyzing_done",
            82,
            f"Synthesized {cand_count} candidate findings.",
            {"duration_ms": ms, "candidate_findings": cand_count},
        )
        return result

    def fact_checker_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("FactCheckingAgent", "fact_checking", 86, "Verifying claims against FAISS evidence and binding citations.")
        result = run_fact_checker_agent(state, llm=llm, embedder=embedder)
        ms = int((time.perf_counter() - t0) * 1000)
        findings = result.get("findings") or []
        verified_n = sum(1 for f in findings if f.get("verification_status") == "verified")
        _notify(
            "FactCheckingAgent",
            "awaiting_approval",
            90,
            f"Verified {verified_n}/{len(findings)} claims. Awaiting human approval before report generation.",
            {"duration_ms": ms, "verified": verified_n, "total_findings": len(findings)},
        )
        return result

    def human_approval_node(state: ResearchState) -> Dict[str, Any]:
        # Execution resumes here after graph.update_state(...) sets approval_status.
        return {
            "approval_status": state.get("approval_status", "approve"),
            "human_feedback": state.get("human_feedback", ""),
        }

    def route_after_approval(state: ResearchState) -> Literal["reporter", "search", "analyst"]:
        decision = (state.get("approval_status") or "approve").lower()
        if decision == "revise":
            fb = (state.get("human_feedback") or "").lower()
            if any(kw in fb for kw in ("source", "search", "paper", "more data", "citation")):
                return "search"
            return "analyst"
        return "reporter"

    def reporter_node(state: ResearchState) -> Dict[str, Any]:
        t0 = time.perf_counter()
        _notify("ReportGenerationAgent", "generating_report", 95, "Generating 11-section academic report in Markdown and PDF.")
        result = run_reporter_agent(state, llm=llm)
        ms = int((time.perf_counter() - t0) * 1000)
        _notify(
            "ReportGenerationAgent",
            "completed",
            100,
            "Research report generated and exported successfully.",
            {"duration_ms": ms},
        )
        return result

    builder = StateGraph(ResearchState)
    builder.add_node("planner", planner_node)
    builder.add_node("search", search_node)
    builder.add_node("collector", collector_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("fact_checker", fact_checker_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("reporter", reporter_node)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "search")
    builder.add_conditional_edges(
        "search",
        should_retry_search,
        {"search": "search", "collector": "collector"},
    )
    builder.add_edge("collector", "analyst")
    builder.add_edge("analyst", "fact_checker")
    builder.add_edge("fact_checker", "human_approval")
    builder.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "reporter": "reporter",
            "search": "search",
            "analyst": "analyst",
        },
    )
    builder.add_edge("reporter", END)

    return builder.compile(
        checkpointer=memory,
        interrupt_before=["human_approval"],
    )
