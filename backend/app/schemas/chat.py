"""RAG chat Q&A schemas."""

from datetime import datetime
from typing import Any, Dict, List
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)


class ChatMessageResponse(BaseModel):
    id: str
    query_id: str
    role: str
    content: str
    citations_json: List[Dict[str, Any]] = []
    created_at: datetime

    model_config = {"from_attributes": True}
