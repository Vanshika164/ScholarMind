"""Shared LangGraph state and structured agent output schemas."""

from typing import Any, Dict, List, Optional, TypedDict
from pydantic import BaseModel, Field


class SubtaskPlan(BaseModel):
    title: str
    description: str
    search_query: str
    target_source_types: List[str] = Field(default_factory=lambda: ["web", "academic"])


class ResearchPlanOutput(BaseModel):
    refined_topic: str
    research_objectives: List[str]
    information_needed: List[str]
    methodology_outline: str
    subtasks: List[SubtaskPlan] = Field(min_length=2, max_length=6)


class CandidateFinding(BaseModel):
    category: str = Field(description="key_finding | comparison | advantage | limitation | research_gap")
    claim: str
    summary: str


class AnalysisOutput(BaseModel):
    executive_summary: str
    patterns_and_themes: List[str]
    comparative_insights: str
    advantages: List[str]
    limitations: List[str]
    research_gaps: List[str]
    candidate_findings: List[CandidateFinding]


class FactCheckJudgment(BaseModel):
    verification_status: str = Field(description="verified | conflicting | unsupported")
    confidence_score: float = Field(ge=0.0, le=1.0)
    conflict_notes: Optional[str] = None
    rationale: str


class ReportSectionsOutput(BaseModel):
    title: str
    abstract: str
    introduction: str
    research_objectives: str
    literature_review: str
    methodology: str
    key_findings: str
    comparative_analysis: str
    challenges_and_limitations: str
    future_scope: str
    conclusion: str


class ResearchState(TypedDict, total=False):
    query_id: str
    query_text: str
    depth: str
    max_sources: int
    plan: Dict[str, Any]
    tasks: List[Dict[str, Any]]
    raw_hits: List[Dict[str, Any]]
    sources: List[Dict[str, Any]]
    documents_count: int
    chunks_indexed: int
    analysis: Dict[str, Any]
    findings: List[Dict[str, Any]]
    search_retries: int
    approval_status: str  # pending | approve | revise
    human_feedback: str
    report: Dict[str, Any]
    error: Optional[str]
