"""Integration tests for all 6 agents and the LangGraph HITL workflow."""

from langgraph.checkpoint.memory import MemorySaver

from app.agents.graph import build_research_graph
from app.services.extractor import DocumentExtractor, ExtractedContent, compute_content_hash
from app.services.rag import EmbeddingBackend
from app.services.search_tools import ResearchSearchClient, SearchHit
from tests.conftest import DeterministicTestLLM


class _FakeSearchClient(ResearchSearchClient):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def search_all(self, query: str, target_types=None, per_provider: int = 4):
        self.calls += 1
        return [
            SearchHit(
                url="https://arxiv.org/abs/2401.10001",
                title="LangGraph Stateful Multi-Agent Systems",
                snippet="LangGraph orchestrates cyclic research workflows with checkpointed human approval.",
                provider="arxiv",
                source_type="paper",
                published_date="2024-02-10",
                authors=["Jane Doe"],
                credibility_score=0.93,
            ),
            SearchHit(
                url="https://example.org/rag-verification",
                title="Dense Retrieval & Claim Verification",
                snippet="Dense vector retrieval improves factual grounding in research synthesis.",
                provider="tavily",
                source_type="web",
                published_date="2025-01-15",
                credibility_score=0.84,
            ),
            SearchHit(
                url="https://api.semanticscholar.org/paper/999",
                title="Evaluating Citation Precision in LLMs",
                snippet="Claim-level verification detects unsupported or conflicting statements.",
                provider="semantic_scholar",
                source_type="paper",
                published_date="2024-11-01",
                authors=["John Smith"],
                credibility_score=0.91,
            ),
        ]


class _FakeExtractor(DocumentExtractor):
    def extract_for_hit(self, hit: SearchHit):
        text = f"{hit.title}. {hit.snippet} Additional verified details on {hit.provider}."
        return ExtractedContent(
            cleaned_text=text,
            word_count=len(text.split()),
            content_hash=compute_content_hash(text),
            extraction_method="abstract_fallback",
        )


def test_langgraph_full_workflow_with_hitl_approval(test_env):
    llm = DeterministicTestLLM()
    embedder = EmbeddingBackend(model_name="hash-test", force_hash_fallback=True)
    events = []
    graph = build_research_graph(
        llm=llm,
        search_client=_FakeSearchClient(),
        extractor=_FakeExtractor(),
        embedder=embedder,
        checkpointer=MemorySaver(),
        event_callback=lambda a, s, p, m, meta: events.append((a, s, p)),
    )

    config = {"configurable": {"thread_id": "langgraph-e2e-1"}}
    paused_state = graph.invoke(
        {
            "query_id": "langgraph-e2e-1",
            "query_text": "Autonomous multi-agent research systems with RAG verification",
            "depth": "standard",
            "max_sources": 6,
            "search_retries": 0,
            "approval_status": "pending",
            "human_feedback": "",
        },
        config,
    )

    # Paused before human_approval (no report yet)
    assert "report" not in paused_state
    assert len(paused_state["tasks"]) == 2
    assert len(paused_state["sources"]) == 3
    assert len(paused_state["findings"]) == 2
    assert any(stage == "awaiting_approval" for _, stage, _ in events)

    # Approve and resume to generate 11-section report + PDF
    graph.update_state(
        config,
        {"approval_status": "approve", "human_feedback": "Looks thorough, proceed."},
    )
    final_state = graph.invoke(None, config)
    assert "report" in final_state
    report = final_state["report"]
    assert len(report["sections_json"]) == 10  # 10 prose sections + section 11 References
    assert "## 11. References" in report["markdown_content"]
    assert report["citation_count"] == 3


def test_langgraph_revision_loop_routes_back_before_approval(test_env):
    llm = DeterministicTestLLM()
    embedder = EmbeddingBackend(model_name="hash-test", force_hash_fallback=True)
    graph = build_research_graph(
        llm=llm,
        search_client=_FakeSearchClient(),
        extractor=_FakeExtractor(),
        embedder=embedder,
        checkpointer=MemorySaver(),
    )

    config = {"configurable": {"thread_id": "langgraph-revise-1"}}
    paused = graph.invoke(
        {
            "query_id": "langgraph-revise-1",
            "query_text": "Compare dense and sparse retrieval in scientific QA",
            "depth": "quick",
            "max_sources": 4,
            "search_retries": 0,
            "approval_status": "pending",
            "human_feedback": "",
        },
        config,
    )
    assert "report" not in paused

    # Request revision -> loops through analyst -> fact_checker and pauses again
    graph.update_state(
        config,
        {"approval_status": "revise", "human_feedback": "Deepen comparative analysis."},
    )
    revised_pause = graph.invoke(None, config)
    assert "report" not in revised_pause
    assert len(revised_pause["findings"]) >= 1

    # Approve -> completes with report
    graph.update_state(config, {"approval_status": "approve", "human_feedback": "Good now."})
    final_state = graph.invoke(None, config)
    assert "report" in final_state
    assert "## 1. Abstract" in final_state["report"]["markdown_content"]
