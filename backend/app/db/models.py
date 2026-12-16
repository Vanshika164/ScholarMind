"""SQLAlchemy ORM models for the Autonomous Research Agent platform."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Authenticated platform user."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    projects: Mapped[List["ResearchProject"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[List["ChatMessage"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ResearchProject(Base):
    """Top-level research workspace grouping queries and artifacts."""

    __tablename__ = "research_projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="projects")
    queries: Mapped[List["ResearchQuery"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ResearchQuery(Base):
    """A single autonomous research execution run for a topic."""

    __tablename__ = "research_queries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    depth: Mapped[str] = mapped_column(String(32), default="standard", nullable=False)
    max_sources: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="queued", index=True, nullable=False)
    current_stage: Mapped[str] = mapped_column(String(64), default="queued", nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    plan_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    analysis_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    approval_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    human_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["ResearchProject"] = relationship(back_populates="queries")
    tasks: Mapped[List["ResearchTask"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    sources: Mapped[List["CollectedSource"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    documents: Mapped[List["ExtractedDocument"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    findings: Mapped[List["ResearchFinding"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    report: Mapped[Optional["GeneratedReport"]] = relationship(
        back_populates="query", uselist=False, cascade="all, delete-orphan"
    )
    chat_messages: Mapped[List["ChatMessage"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )
    execution_logs: Mapped[List["AgentExecutionLog"]] = relationship(
        back_populates="query", cascade="all, delete-orphan"
    )


class ResearchTask(Base):
    """Decomposed subtask generated by the Research Planning Agent."""

    __tablename__ = "research_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    search_query: Mapped[str] = mapped_column(String(512), nullable=False)
    target_source_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="tasks")


class CollectedSource(Base):
    """Deduplicated web, arXiv, or Semantic Scholar source metadata."""

    __tablename__ = "collected_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1024), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="web", nullable=False)
    provider: Mapped[str] = mapped_column(String(40), default="tavily", nullable=False)
    published_date: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    authors: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    snippet: Mapped[str] = mapped_column(Text, default="", nullable=False)
    credibility_score: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="sources")
    document: Mapped[Optional["ExtractedDocument"]] = relationship(
        back_populates="source", uselist=False, cascade="all, delete-orphan"
    )


class ExtractedDocument(Base):
    """Cleaned text and chunking metadata extracted from HTML or PDF sources."""

    __tablename__ = "extracted_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("collected_sources.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(40), default="html", nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    source: Mapped["CollectedSource"] = relationship(back_populates="document")
    query: Mapped["ResearchQuery"] = relationship(back_populates="documents")


class ResearchFinding(Base):
    """Analyzed and fact-checked finding with verification state and citations."""

    __tablename__ = "research_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), default="key_finding", nullable=False)
    claim: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unsupported", nullable=False
    )  # verified | conflicting | unsupported
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    conflict_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citation_source_ids: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    evidence_excerpts: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="findings")


class GeneratedReport(Base):
    """Final synthesized 11-section academic report with Markdown and PDF export."""

    __tablename__ = "generated_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    sections_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    citation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="report")


class ChatMessage(Base):
    """RAG-grounded conversation history for 'Chat with Research Report'."""

    __tablename__ = "chat_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="chat_messages")
    user: Mapped["User"] = relationship(back_populates="chat_messages")


class AgentExecutionLog(Base):
    """Execution telemetry for every agent node in the LangGraph workflow."""

    __tablename__ = "agent_execution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    query_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_queries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    stage: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="started", nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    query: Mapped["ResearchQuery"] = relationship(back_populates="execution_logs")
