"""Generated report schemas."""

from datetime import datetime
from typing import Any, Dict, List
from pydantic import BaseModel


class GeneratedReportResponse(BaseModel):
    id: str
    query_id: str
    title: str
    sections_json: Dict[str, Any]
    markdown_content: str
    citation_count: int
    created_at: datetime
    references: List[Dict[str, Any]] = []

    model_config = {"from_attributes": True}
