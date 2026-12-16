"""Context-aware RAG 'Chat with Research Report' routes."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.rate_limit import limiter
from app.db.models import ChatMessage, ResearchProject, ResearchQuery, User
from app.db.session import get_db
from app.schemas.chat import ChatMessageResponse, ChatRequest
from app.services.llm import invoke_text_llm
from app.services.rag import QueryVectorStore

router = APIRouter(prefix="/chat", tags=["Report Chat"])

CHAT_SYSTEM_PROMPT = """You are ScholarMind's Research Assistant answering user questions strictly based on the
retrieved evidence chunks and generated research report context.
Rules:
1. Cite evidence inline using [1], [2], etc. matching the numbered context snippets.
2. If the retrieved evidence does not contain the answer, state that clearly rather than fabricating facts.
3. Keep answers clear, analytical, and well-structured."""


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


@router.get("/{query_id}", response_model=List[ChatMessageResponse])
def get_chat_history(
    query_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return persisted chat messages for a research run."""
    _get_owned_query(query_id, current_user.id, db)
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.query_id == query_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [ChatMessageResponse.model_validate(m) for m in messages]


@router.post("/{query_id}", response_model=ChatMessageResponse)
@limiter.limit("30/minute")
def ask_report_question(
    request: Request,
    query_id: str,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Answer a question grounded in the research run's FAISS index and generated report."""
    query = _get_owned_query(query_id, current_user.id, db)

    user_msg = ChatMessage(
        query_id=query_id,
        user_id=current_user.id,
        role="user",
        content=payload.message.strip(),
        citations_json=[],
    )
    db.add(user_msg)
    db.commit()

    vector_store = QueryVectorStore(query_id=query_id)
    retrieved = vector_store.search(payload.message, top_k=5)

    citations = []
    context_blocks = []
    for idx, chunk in enumerate(retrieved, start=1):
        citations.append(
            {
                "number": idx,
                "source_id": chunk.source_id,
                "title": chunk.source_title,
                "url": chunk.source_url,
                "score": chunk.score,
                "excerpt": chunk.text[:260],
            }
        )
        context_blocks.append(
            f"[{idx}] {chunk.source_title} ({chunk.source_url}):\n{chunk.text}"
        )

    report_context = ""
    if query.report:
        sec = query.report.sections_json or {}
        report_context = (
            f"Report Title: {query.report.title}\n"
            f"Abstract: {sec.get('abstract', '')}\n"
            f"Key Findings: {sec.get('key_findings', '')}\n"
            f"Conclusion: {sec.get('conclusion', '')}"
        )

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.query_id == query_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(6)
        .all()
    )
    history_text = "\n".join(
        f"{m.role.upper()}: {m.content}" for m in reversed(history[1:])
    )

    prompt = (
        f"Research Topic: {query.query_text}\n\n"
        f"{report_context}\n\n"
        f"Recent Conversation:\n{history_text or 'None'}\n\n"
        f"Retrieved Evidence Snippets:\n"
        + ("\n\n".join(context_blocks) if context_blocks else "No vector chunks indexed yet.")
        + f"\n\nUser Question: {payload.message}"
    )

    answer = invoke_text_llm(system_prompt=CHAT_SYSTEM_PROMPT, user_prompt=prompt)

    assistant_msg = ChatMessage(
        query_id=query_id,
        user_id=current_user.id,
        role="assistant",
        content=answer.strip(),
        citations_json=citations,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    return ChatMessageResponse.model_validate(assistant_msg)
