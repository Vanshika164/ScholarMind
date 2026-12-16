"""Agent E: Fact-Checking & Citation Verification Agent."""

from typing import Any, Dict, List, Optional

from langchain_core.language_models.chat_models import BaseChatModel

from app.agents.state import FactCheckJudgment, ResearchState
from app.services.llm import invoke_structured_llm
from app.services.rag import EmbeddingBackend, QueryVectorStore

FACT_CHECK_SYSTEM_PROMPT = """You are a rigorous Scientific Fact-Checker.
Given a specific research claim and top retrieved evidence excerpts from verified sources:
- Mark verification_status as 'verified' ONLY if the retrieved excerpts clearly corroborate the claim.
- Mark 'conflicting' if different excerpts contradict each other or disagree with the claim, and explain in conflict_notes.
- Mark 'unsupported' if the retrieved excerpts do not provide sufficient evidence for the claim.
Never classify an unsupported claim as 'verified'. Assign a realistic confidence_score between 0.0 and 1.0."""


def run_fact_checker_agent(
    state: ResearchState,
    llm: Optional[BaseChatModel] = None,
    embedder: Optional[EmbeddingBackend] = None,
) -> Dict[str, Any]:
    """Verify every candidate finding against FAISS evidence and bind source citations."""
    query_id = state["query_id"]
    analysis = state.get("analysis") or {}
    candidates = analysis.get("candidate_findings") or []

    vector_store = QueryVectorStore(query_id=query_id, embedder=embedder)
    verified_findings: List[Dict[str, Any]] = []

    for item in candidates:
        claim = item.get("claim", "").strip()
        summary = item.get("summary", "").strip()
        category = item.get("category", "key_finding")
        if not claim:
            continue

        evidence = vector_store.search(claim, top_k=4)
        if not evidence:
            verified_findings.append(
                {
                    "category": category,
                    "claim": claim,
                    "summary": summary,
                    "verification_status": "unsupported",
                    "confidence_score": 0.1,
                    "conflict_notes": "No supporting evidence chunks found in indexed sources.",
                    "citation_source_ids": [],
                    "evidence_excerpts": [],
                }
            )
            continue

        evidence_prompt = "\n\n".join(
            f"[Chunk {i+1} | SourceID={e.source_id} | Score={e.score}] {e.source_title}: {e.text}"
            for i, e in enumerate(evidence)
        )
        judgment = invoke_structured_llm(
            system_prompt=FACT_CHECK_SYSTEM_PROMPT,
            user_prompt=f"Claim to verify: {claim}\n\nSummary context: {summary}\n\nRetrieved Evidence:\n{evidence_prompt}",
            schema=FactCheckJudgment,
            llm=llm,
            temperature=0.05,
        )

        # Enforce strict guard: if no strong retrieval similarity and no citations, downgrade to unsupported
        source_ids = list(dict.fromkeys(e.source_id for e in evidence))
        status = judgment.verification_status.lower().strip()
        if status not in {"verified", "conflicting", "unsupported"}:
            status = "unsupported"
        if not source_ids and status == "verified":
            status = "unsupported"

        verified_findings.append(
            {
                "category": category,
                "claim": claim,
                "summary": summary,
                "verification_status": status,
                "confidence_score": round(float(judgment.confidence_score), 3),
                "conflict_notes": judgment.conflict_notes,
                "citation_source_ids": source_ids if status != "unsupported" else [],
                "evidence_excerpts": [e.text[:350] for e in evidence[:2]],
            }
        )

    return {"findings": verified_findings}
