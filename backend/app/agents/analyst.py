"""Agent D: Research Analysis Agent."""

from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel

from app.agents.state import AnalysisOutput, ResearchState
from app.services.llm import invoke_structured_llm
from app.services.rag import EmbeddingBackend, QueryVectorStore

ANALYST_SYSTEM_PROMPT = """You are a Senior Research Analyst.
Synthesize the retrieved evidence across academic and web sources to:
1. Summarize key information accurately.
2. Identify recurring patterns, themes, and important findings.
3. Compare approaches, methodologies, or viewpoints across sources.
4. Highlight concrete advantages, limitations, and open research gaps.
5. Produce 5 to 8 atomic candidate_findings whose claims can be independently fact-checked.
Only state claims grounded in the provided evidence excerpts."""


def run_analyst_agent(
    state: ResearchState,
    llm: Optional[BaseChatModel] = None,
    embedder: Optional[EmbeddingBackend] = None,
) -> Dict[str, Any]:
    """Retrieve diverse chunks via RAG and synthesize analytical findings."""
    query_id = state["query_id"]
    query_text = state["query_text"]
    plan = state.get("plan") or {}
    feedback = state.get("human_feedback") or ""

    vector_store = QueryVectorStore(query_id=query_id, embedder=embedder)
    retrieved = vector_store.search(query_text, top_k=10)
    for task in (state.get("tasks") or [])[:4]:
        retrieved.extend(vector_store.search(task["search_query"], top_k=3))

    # Deduplicate retrieved chunks by chunk_id
    seen_chunks = set()
    unique_chunks = []
    for chunk in retrieved:
        if chunk.chunk_id not in seen_chunks:
            seen_chunks.add(chunk.chunk_id)
            unique_chunks.append(chunk)

    evidence_blocks: List[str] = []
    for idx, c in enumerate(unique_chunks[:18], start=1):
        evidence_blocks.append(
            f"[Evidence {idx}] Source: {c.source_title} ({c.source_url}) | Relevance: {c.score}\n{c.text}"
        )

    evidence_text = "\n\n---\n\n".join(evidence_blocks) or "No extracted source chunks were available."
    feedback_note = f"\nHuman Reviewer Feedback to Address: {feedback}" if feedback else ""

    user_prompt = (
        f"Research Query: {query_text}\n"
        f"Objectives: {plan.get('research_objectives', [])}\n"
        f"{feedback_note}\n\n"
        f"Retrieved Evidence:\n{evidence_text}"
    )

    analysis = invoke_structured_llm(
        system_prompt=ANALYST_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=AnalysisOutput,
        llm=llm,
    )

    return {
        "analysis": analysis.model_dump(),
    }
