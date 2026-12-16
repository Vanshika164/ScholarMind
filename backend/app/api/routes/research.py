"""Research run, project history, SSE stream, and human approval routes."""

import asyncio
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rate_limit import limiter
from app.db.models import ResearchProject, ResearchQuery, User
from app.db.session import get_db
from app.schemas.research import (
    ApprovalDecisionRequest,
    CreateResearchRunRequest,
    ResearchProjectResponse,
    ResearchQueryDetailResponse,
    ResearchQuerySummary,
)
from app.services.orchestrator import (
    event_broker,
    launch_research_run,
    resume_research_after_approval,
)

router = APIRouter(prefix="/research", tags=["Research"])


def _get_owned_query(query_id: str, user_id: str, db: Session) -> ResearchQuery:
    query = (
        db.query(ResearchQuery)
        .join(ResearchProject, ResearchQuery.project_id == ResearchProject.id)
        .filter(ResearchQuery.id == query_id, ResearchProject.user_id == user_id)
        .first()
    )
    if not query:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found.")
    return query


@router.get("/projects", response_model=List[ResearchProjectResponse])
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all research projects and runs for the authenticated user."""
    projects = (
        db.query(ResearchProject)
        .filter(ResearchProject.user_id == current_user.id)
        .order_by(ResearchProject.updated_at.desc())
        .all()
    )
    return [ResearchProjectResponse.model_validate(p) for p in projects]


@router.post("/runs", response_model=ResearchQuerySummary, status_code=status.HTTP_201_CREATED)
@limiter.limit("15/minute")
def start_research_run(
    request: Request,
    payload: CreateResearchRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a research project (if needed) and launch an autonomous LangGraph research run."""
    project = None
    if payload.project_id:
        project = (
            db.query(ResearchProject)
            .filter(
                ResearchProject.id == payload.project_id,
                ResearchProject.user_id == current_user.id,
            )
            .first()
        )
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    else:
        title = (payload.project_title or payload.query_text[:80]).strip()
        project = ResearchProject(
            user_id=current_user.id,
            title=title,
            description=f"Autonomous research workspace for: {payload.query_text[:200]}",
        )
        db.add(project)
        db.flush()

    query = ResearchQuery(
        project_id=project.id,
        query_text=payload.query_text,
        depth=payload.depth,
        max_sources=payload.max_sources,
        status="queued",
        current_stage="queued",
        progress_percent=5,
        approval_status="pending",
    )
    db.add(query)
    db.commit()
    db.refresh(query)

    launch_research_run(
        query_id=query.id,
        query_text=query.query_text,
        depth=query.depth,
        max_sources=query.max_sources,
    )
    return ResearchQuerySummary.model_validate(query)


@router.get("/runs/{query_id}", response_model=ResearchQueryDetailResponse)
def get_research_run(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch complete state, tasks, sources, findings, and execution logs for a research run."""
    query = _get_owned_query(query_id, current_user.id, db)
    detail = ResearchQueryDetailResponse.model_validate(query)
    detail.has_report = query.report is not None
    return detail


@router.post("/runs/{query_id}/approve", response_model=ResearchQuerySummary)
def submit_human_approval(
    query_id: str,
    payload: ApprovalDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Approve or request revision at the human-in-the-loop gate before report generation."""
    query = _get_owned_query(query_id, current_user.id, db)
    if query.status != "awaiting_approval":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Research run is currently '{query.status}', not awaiting human approval.",
        )

    query.approval_status = "approved" if payload.decision == "approve" else "revision_requested"
    query.human_feedback = payload.feedback
    query.status = "running"
    query.current_stage = "generating_report" if payload.decision == "approve" else "revising"
    db.commit()
    db.refresh(query)

    resume_research_after_approval(
        query_id=query.id,
        decision=payload.decision,
        feedback=payload.feedback,
    )
    return ResearchQuerySummary.model_validate(query)


@router.get("/runs/{query_id}/stream")
async def stream_research_progress(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-Sent Events (SSE) stream of real-time agent execution events."""
    query = _get_owned_query(query_id, current_user.id, db)
    loop = asyncio.get_running_loop()
    queue = event_broker.subscribe(query_id, loop)

    async def event_generator():
        try:
            initial = {
                "query_id": query.id,
                "agent_name": "Orchestrator",
                "stage": query.current_stage,
                "progress_percent": query.progress_percent,
                "message": f"Connected to live stream (status: {query.status})",
                "metadata": {"status": query.status},
            }
            yield f"data: {json.dumps(initial)}\n\n"

            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(event)}\n\n"
                    if event.get("stage") in {"completed", "failed"}:
                        break
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            event_broker.unsubscribe(query_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.delete("/runs/{query_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_research_run(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a research run and its associated artifacts."""
    query = _get_owned_query(query_id, current_user.id, db)
    db.delete(query)
    db.commit()
    return None
