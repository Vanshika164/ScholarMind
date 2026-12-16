"""Background research orchestrator, DB persistence, and live SSE event bus."""

import asyncio
import json
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from langgraph.checkpoint.memory import MemorySaver

from app.agents.graph import build_research_graph
from app.core.logging import logger
from app.db.models import (
    AgentExecutionLog,
    CollectedSource,
    ExtractedDocument,
    GeneratedReport,
    ResearchFinding,
    ResearchQuery,
    ResearchTask,
)
from app.db.session import SessionLocal


class EventBroker:
    """In-memory pub/sub broker streaming SSE events per research query."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: Dict[str, Set[asyncio.Queue]] = {}
        self._loops: Dict[asyncio.Queue, asyncio.AbstractEventLoop] = {}

    def subscribe(self, query_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        with self._lock:
            self._subscribers.setdefault(query_id, set()).add(queue)
            self._loops[queue] = loop
        return queue

    def unsubscribe(self, query_id: str, queue: asyncio.Queue) -> None:
        with self._lock:
            subs = self._subscribers.get(query_id)
            if subs and queue in subs:
                subs.remove(queue)
            self._loops.pop(queue, None)

    def publish(self, query_id: str, event: Dict[str, Any]) -> None:
        with self._lock:
            queues = list(self._subscribers.get(query_id, set()))
            pairs = [(q, self._loops.get(q)) for q in queues]

        for queue, loop in pairs:
            if loop and not loop.is_closed():
                loop.call_soon_threadsafe(self._safe_put, queue, event)

    @staticmethod
    def _safe_put(queue: asyncio.Queue, event: Dict[str, Any]) -> None:
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            pass


event_broker = EventBroker()

# Keep active graph instances & checkpointers keyed by query_id for HITL resume
_GRAPH_REGISTRY: Dict[str, Dict[str, Any]] = {}
_REGISTRY_LOCK = threading.Lock()


def _persist_stage_event(
    query_id: str,
    agent_name: str,
    stage: str,
    progress: int,
    message: str,
    meta: Dict[str, Any],
) -> None:
    db = SessionLocal()
    try:
        query = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
        if query:
            query.current_stage = stage
            query.progress_percent = progress
            if stage == "awaiting_approval":
                query.status = "awaiting_approval"
            elif stage == "completed":
                query.status = "completed"
                query.completed_at = datetime.now(timezone.utc)
            elif stage == "failed":
                query.status = "failed"
            else:
                query.status = "running"

        log = AgentExecutionLog(
            query_id=query_id,
            agent_name=agent_name,
            stage=stage,
            status="completed" if stage.endswith("_done") or stage in {"awaiting_approval", "completed"} else "running",
            message=message,
            duration_ms=meta.get("duration_ms"),
            metadata_json=meta,
        )
        db.add(log)
        db.commit()
    except Exception as exc:
        logger.warning("Failed to persist stage event for %s: %s", query_id, exc)
        db.rollback()
    finally:
        db.close()

    event_broker.publish(
        query_id,
        {
            "query_id": query_id,
            "agent_name": agent_name,
            "stage": stage,
            "progress_percent": progress,
            "message": message,
            "metadata": meta,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


def _sync_intermediate_artifacts(query_id: str, state: Dict[str, Any]) -> None:
    """Persist plan, tasks, sources, documents, analysis, and findings into SQLAlchemy."""
    db = SessionLocal()
    try:
        query = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
        if not query:
            return

        if state.get("plan"):
            query.plan_json = state["plan"]
        if state.get("analysis"):
            query.analysis_json = state["analysis"]

        # Replace tasks cleanly
        if state.get("tasks") is not None:
            db.query(ResearchTask).filter(ResearchTask.query_id == query_id).delete()
            for t in state["tasks"]:
                db.add(
                    ResearchTask(
                        query_id=query_id,
                        title=t["title"][:255],
                        description=t.get("description", ""),
                        search_query=t["search_query"][:512],
                        target_source_types=t.get("target_source_types") or [],
                        status=t.get("status", "pending"),
                        retry_count=int(t.get("retry_count", 0)),
                    )
                )

        # Replace sources + extracted documents cleanly
        if state.get("sources") is not None:
            db.query(ExtractedDocument).filter(ExtractedDocument.query_id == query_id).delete()
            db.query(CollectedSource).filter(CollectedSource.query_id == query_id).delete()
            for src in state["sources"]:
                db.add(
                    CollectedSource(
                        id=src["id"],
                        query_id=query_id,
                        url=src["url"][:1024],
                        canonical_url=src["canonical_url"][:1024],
                        title=src["title"][:512],
                        source_type=src.get("source_type", "web"),
                        provider=src.get("provider", "tavily"),
                        published_date=src.get("published_date"),
                        authors=src.get("authors") or [],
                        snippet=src.get("snippet", ""),
                        credibility_score=float(src.get("credibility_score", 0.75)),
                        content_hash=src.get("content_hash"),
                        is_duplicate=bool(src.get("is_duplicate", False)),
                    )
                )
                if not src.get("is_duplicate") and src.get("cleaned_text"):
                    db.add(
                        ExtractedDocument(
                            source_id=src["id"],
                            query_id=query_id,
                            cleaned_text=src["cleaned_text"],
                            word_count=int(src.get("word_count", 0)),
                            chunk_count=int(src.get("chunk_count", 0)),
                            extraction_method=src.get("extraction_method", "html"),
                            metadata_json={"title": src["title"], "url": src["url"]},
                        )
                    )

        # Replace findings cleanly
        if state.get("findings") is not None:
            db.query(ResearchFinding).filter(ResearchFinding.query_id == query_id).delete()
            for f in state["findings"]:
                db.add(
                    ResearchFinding(
                        query_id=query_id,
                        category=f.get("category", "key_finding"),
                        claim=f["claim"],
                        summary=f.get("summary", ""),
                        verification_status=f.get("verification_status", "unsupported"),
                        confidence_score=float(f.get("confidence_score", 0.0)),
                        conflict_notes=f.get("conflict_notes"),
                        citation_source_ids=f.get("citation_source_ids") or [],
                        evidence_excerpts=f.get("evidence_excerpts") or [],
                    )
                )

        # Persist final report if generated
        if state.get("report"):
            rep = state["report"]
            existing_rep = db.query(GeneratedReport).filter(GeneratedReport.query_id == query_id).first()
            if existing_rep:
                existing_rep.title = rep["title"]
                existing_rep.sections_json = rep["sections_json"]
                existing_rep.markdown_content = rep["markdown_content"]
                existing_rep.pdf_path = rep.get("pdf_path")
                existing_rep.citation_count = int(rep.get("citation_count", 0))
            else:
                db.add(
                    GeneratedReport(
                        query_id=query_id,
                        title=rep["title"][:512],
                        sections_json=rep["sections_json"],
                        markdown_content=rep["markdown_content"],
                        pdf_path=rep.get("pdf_path"),
                        citation_count=int(rep.get("citation_count", 0)),
                    )
                )
            query.status = "completed"
            query.current_stage = "completed"
            query.progress_percent = 100
            query.completed_at = datetime.now(timezone.utc)

        db.commit()
    except Exception as exc:
        logger.exception("Failed persisting artifacts for %s: %s", query_id, exc)
        db.rollback()
    finally:
        db.close()


def _mark_failed(query_id: str, error_msg: str) -> None:
    db = SessionLocal()
    try:
        query = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
        if query:
            query.status = "failed"
            query.current_stage = "failed"
            query.error_message = error_msg[:2000]
            db.commit()
    finally:
        db.close()
    _persist_stage_event(query_id, "Orchestrator", "failed", 0, error_msg, {"error": error_msg})


def launch_research_run(query_id: str, query_text: str, depth: str, max_sources: int) -> None:
    """Start the autonomous LangGraph workflow up to the Human Approval gate."""

    def _worker() -> None:
        def cb(agent: str, stage: str, pct: int, msg: str, meta: Dict[str, Any]) -> None:
            _persist_stage_event(query_id, agent, stage, pct, msg, meta)

        checkpointer = MemorySaver()
        graph = build_research_graph(checkpointer=checkpointer, event_callback=cb)
        config = {"configurable": {"thread_id": query_id}}
        with _REGISTRY_LOCK:
            _GRAPH_REGISTRY[query_id] = {"graph": graph, "config": config}

        initial_state = {
            "query_id": query_id,
            "query_text": query_text,
            "depth": depth,
            "max_sources": max_sources,
            "search_retries": 0,
            "approval_status": "pending",
            "human_feedback": "",
        }
        try:
            result = graph.invoke(initial_state, config)
            _sync_intermediate_artifacts(query_id, result)
            db = SessionLocal()
            try:
                q = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
                if q and not result.get("report"):
                    q.status = "awaiting_approval"
                    q.current_stage = "awaiting_approval"
                    q.progress_percent = 90
                    db.commit()
            finally:
                db.close()
        except Exception as exc:
            logger.exception("Research run %s failed: %s", query_id, exc)
            _mark_failed(query_id, str(exc))

    thread = threading.Thread(target=_worker, daemon=True, name=f"research-{query_id[:8]}")
    thread.start()


def resume_research_after_approval(query_id: str, decision: str, feedback: Optional[str]) -> None:
    """Resume the paused LangGraph workflow after human approval or revision request."""

    def _worker() -> None:
        with _REGISTRY_LOCK:
            entry = _GRAPH_REGISTRY.get(query_id)

        def cb(agent: str, stage: str, pct: int, msg: str, meta: Dict[str, Any]) -> None:
            _persist_stage_event(query_id, agent, stage, pct, msg, meta)

        try:
            if entry:
                graph = entry["graph"]
                config = entry["config"]
                graph.update_state(
                    config,
                    {
                        "approval_status": decision,
                        "human_feedback": feedback or "",
                    },
                )
                result = graph.invoke(None, config)
                _sync_intermediate_artifacts(query_id, result)
            else:
                # Reconstruct state from DB if server restarted while awaiting approval
                from app.agents.analyst import run_analyst_agent
                from app.agents.fact_checker import run_fact_checker_agent
                from app.agents.reporter import run_reporter_agent

                db = SessionLocal()
                try:
                    q = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
                    if not q:
                        return
                    sources_payload = [
                        {
                            "id": s.id,
                            "url": s.url,
                            "canonical_url": s.canonical_url,
                            "title": s.title,
                            "source_type": s.source_type,
                            "provider": s.provider,
                            "published_date": s.published_date,
                            "authors": s.authors,
                            "credibility_score": s.credibility_score,
                            "is_duplicate": s.is_duplicate,
                        }
                        for s in q.sources
                    ]
                    findings_payload = [
                        {
                            "category": f.category,
                            "claim": f.claim,
                            "summary": f.summary,
                            "verification_status": f.verification_status,
                            "confidence_score": f.confidence_score,
                            "conflict_notes": f.conflict_notes,
                            "citation_source_ids": f.citation_source_ids,
                            "evidence_excerpts": f.evidence_excerpts,
                        }
                        for f in q.findings
                    ]
                    reconstructed = {
                        "query_id": q.id,
                        "query_text": q.query_text,
                        "depth": q.depth,
                        "max_sources": q.max_sources,
                        "plan": q.plan_json or {},
                        "analysis": q.analysis_json or {},
                        "sources": sources_payload,
                        "findings": findings_payload,
                        "human_feedback": feedback or "",
                    }
                finally:
                    db.close()

                if decision == "revise":
                    cb("ResearchAnalysisAgent", "analyzing", 74, "Re-analyzing evidence with human feedback.", {})
                    reconstructed.update(run_analyst_agent(reconstructed))
                    cb("FactCheckingAgent", "fact_checking", 86, "Re-verifying updated claims.", {})
                    reconstructed.update(run_fact_checker_agent(reconstructed))
                    _sync_intermediate_artifacts(query_id, reconstructed)
                    cb("FactCheckingAgent", "awaiting_approval", 90, "Updated findings ready for approval.", {})
                    return

                cb("ReportGenerationAgent", "generating_report", 95, "Generating 11-section academic report.", {})
                reconstructed.update(run_reporter_agent(reconstructed))
                _sync_intermediate_artifacts(query_id, reconstructed)
                cb("ReportGenerationAgent", "completed", 100, "Report generated successfully.", {})
                return

            if decision == "revise":
                db = SessionLocal()
                try:
                    q = db.query(ResearchQuery).filter(ResearchQuery.id == query_id).first()
                    if q:
                        q.status = "awaiting_approval"
                        q.current_stage = "awaiting_approval"
                        q.progress_percent = 90
                        q.approval_status = "pending"
                        db.commit()
                finally:
                    db.close()
        except Exception as exc:
            logger.exception("Resume after approval failed for %s: %s", query_id, exc)
            _mark_failed(query_id, str(exc))

    thread = threading.Thread(target=_worker, daemon=True, name=f"resume-{query_id[:8]}")
    thread.start()
