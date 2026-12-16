"""Shared pytest fixtures, isolated DB, and deterministic LangChain chat model for tests."""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class DeterministicTestLLM(BaseChatModel):
    """Test double implementing LangChain BaseChatModel for structured and text calls."""

    @property
    def _llm_type(self) -> str:
        return "deterministic-test-llm"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        text = "\n".join(str(m.content) for m in messages)
        if "User Question:" in text:
            reply = (
                "Based on the retrieved research evidence, multi-agent RAG systems improve "
                "factual grounding by pairing semantic retrieval with verification steps [1]."
            )
        else:
            reply = "Synthesized research response grounded in provided evidence."
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])

    def with_structured_output(self, schema: Type[BaseModel], **kwargs: Any):
        class _StructuredRunner:
            def invoke(self_inner, messages: List[BaseMessage]) -> BaseModel:
                name = schema.__name__
                if name == "ResearchPlanOutput":
                    return schema.model_validate(
                        {
                            "refined_topic": "Autonomous Multi-Agent Research Architectures",
                            "research_objectives": [
                                "Evaluate LangGraph orchestration patterns for research agents",
                                "Assess RAG + fact verification accuracy in literature synthesis",
                            ],
                            "information_needed": [
                                "Peer-reviewed agentic RAG studies",
                                "Empirical benchmarks on claim verification",
                            ],
                            "methodology_outline": "Multi-source retrieval, FAISS indexing, and claim verification.",
                            "subtasks": [
                                {
                                    "title": "Agentic Planning & Orchestration",
                                    "description": "Investigate stateful graph orchestration for research agents.",
                                    "search_query": "LangGraph multi-agent research orchestration",
                                    "target_source_types": ["web", "academic"],
                                },
                                {
                                    "title": "Fact Verification in RAG",
                                    "description": "Examine claim verification and citation grounding methods.",
                                    "search_query": "RAG claim verification citation grounding",
                                    "target_source_types": ["academic"],
                                },
                            ],
                        }
                    )
                if name == "AnalysisOutput":
                    return schema.model_validate(
                        {
                            "executive_summary": "Multi-agent pipelines outperform single-turn prompting on multi-hop synthesis.",
                            "patterns_and_themes": [
                                "Stateful orchestration with verification loops",
                                "Dense vector retrieval improves citation precision",
                            ],
                            "comparative_insights": "Graph-based workflows provide deterministic retry handling compared to ad-hoc chains.",
                            "advantages": ["Traceable citations", "Reduced hallucination rates"],
                            "limitations": ["Higher inference latency", "API rate limits"],
                            "research_gaps": ["Standardized benchmarks for autonomous long-form synthesis"],
                            "candidate_findings": [
                                {
                                    "category": "key_finding",
                                    "claim": "Dense vector retrieval improves factual grounding in research synthesis.",
                                    "summary": "FAISS semantic search surfaces relevant evidence passages before claim generation.",
                                },
                                {
                                    "category": "limitation",
                                    "claim": "Unverified claims must be flagged rather than presented as established facts.",
                                    "summary": "Claim-level verification detects unsupported or conflicting statements.",
                                },
                            ],
                        }
                    )
                if name == "FactCheckJudgment":
                    return schema.model_validate(
                        {
                            "verification_status": "verified",
                            "confidence_score": 0.91,
                            "conflict_notes": None,
                            "rationale": "Retrieved evidence chunks directly support the claim.",
                        }
                    )
                if name == "ReportSectionsOutput":
                    return schema.model_validate(
                        {
                            "title": "Autonomous Multi-Agent Research Architectures: A Comprehensive Study",
                            "abstract": "This report investigates autonomous multi-agent research pipelines [1].",
                            "introduction": "Autonomous research assistants combine planning, retrieval, and verification [1].",
                            "research_objectives": "Evaluate stateful orchestration and citation verification.",
                            "literature_review": "Prior studies explore RAG and multi-agent reasoning [1][2].",
                            "methodology": "We employ LangGraph orchestration, FAISS indexing, and fact verification.",
                            "key_findings": "Dense vector retrieval improves factual grounding [1].",
                            "comparative_analysis": "Stateful graphs offer superior reliability over single-turn chains [2].",
                            "challenges_and_limitations": "Latency and external search quotas remain key constraints.",
                            "future_scope": "Adaptive tool selection and automated benchmark evaluation.",
                            "conclusion": "Multi-agent verification pipelines substantially enhance research rigor [1][2].",
                        }
                    )
                raise ValueError(f"Unsupported test schema: {name}")

        return _StructuredRunner()


@pytest.fixture(scope="session")
def test_env(tmp_path_factory):
    root = tmp_path_factory.mktemp("scholarmind_test")
    db_path = root / "test.db"
    vec_dir = root / "vectors"
    rep_dir = root / "reports"
    vec_dir.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    import os
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["VECTOR_STORE_DIR"] = str(vec_dir)
    os.environ["REPORT_EXPORT_DIR"] = str(rep_dir)
    os.environ["SECRET_KEY"] = "test-secret-key-for-scholarmind-unit-tests-123456"
    os.environ["ENVIRONMENT"] = "test"

    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.db.session import init_db
    init_db()
    return root


@pytest.fixture()
def client(test_env):
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client
