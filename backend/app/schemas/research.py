"""Research project, query, task, source, finding, and execution schemas."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class CreateResearchRunRequest(BaseModel):
    query_text: str = Field(min_length=5, max_length=1500)
    project_id: Optional[str] = None
    project_title: Optional[str] = Field(default=None, max_length=255)
    depth: Literal["quick", "standard", "deep"] = "standard"
    max_sources: int = Field(default=12, ge=3, le=30)

    @field_validator("query_text")
    @classmethod
    def sanitize_query(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 5:
            raise ValueError("Research query must contain at least 5 meaningful characters.")
        return cleaned


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approve", "revise"]
    feedback: Optional[str] = Field(default=None, max_length=2000)


class ResearchTaskResponse(BaseModel):
    id: str
    title: str
    description: str
    search_query: str
    target_source_types: List[str]
    status: str
    retry_count: int

    model_config = {"from_attributes": True}


class CollectedSourceResponse(BaseModel):
    id: str
    url: str
    canonical_url: str
    title: str
    source_type: str
    provider: str
    published_date: Optional[str] = None
    authors: List[str] = []
    snippet: str = ""
    credibility_score: float
    is_duplicate: bool

    model_config = {"from_attributes": True}


class ExtractedDocumentSummary(BaseModel):
    id: str
    source_id: str
    word_count: int
    chunk_count: int
    extraction_method: str

    model_config = {"from_attributes": True}


class ResearchFindingResponse(BaseModel):
    id: str
    category: str
    claim: str
    summary: str
    verification_status: str
    confidence_score: float
    conflict_notes: Optional[str] = None
    citation_source_ids: List[str] = []
    evidence_excerpts: List[str] = []

    model_config = {"from_attributes": True}


class AgentExecutionLogResponse(BaseModel):
    id: str
    agent_name: str
    stage: str
    status: str
    message: str
    duration_ms: Optional[int] = None
    metadata_json: Dict[str, Any] = {}
    created_at: datetime

    model_config = {"from_attributes": True}


class ResearchQuerySummary(BaseModel):
    id: str
    project_id: str
    query_text: str
    depth: str
    max_sources: int
    status: str
    current_stage: str
    progress_percent: int
    approval_status: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ResearchQueryDetailResponse(ResearchQuerySummary):
    plan_json: Optional[Dict[str, Any]] = None
    analysis_json: Optional[Dict[str, Any]] = None
    human_feedback: Optional[str] = None
    error_message: Optional[str] = None
    tasks: List[ResearchTaskResponse] = []
    sources: List[CollectedSourceResponse] = []
    documents: List[ExtractedDocumentSummary] = []
    findings: List[ResearchFindingResponse] = []
    execution_logs: List[AgentExecutionLogResponse] = []
    has_report: bool = False


class ResearchProjectResponse(BaseModel):
    id: str
    title: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime
    queries: List[ResearchQuerySummary] = []

    model_config = {"from_attributes": True}
