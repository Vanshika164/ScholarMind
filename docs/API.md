# ScholarMind API Documentation

Base URL: `/api/v1`

## Authentication
All protected routes require `Authorization: Bearer <JWT>` (or `?token=<JWT>` for SSE streams).

### `POST /auth/register`
Register a new researcher account.
- **Body**: `{ "email": "ada@example.com", "full_name": "Ada Lovelace", "password": "StrongPassword123!" }`
- **Response (`201`)**: `{ "access_token": "...", "token_type": "bearer", "user": { ... } }`

### `POST /auth/login`
Authenticate and receive a JWT access token.
- **Body**: `{ "email": "ada@example.com", "password": "StrongPassword123!" }`
- **Response (`200`)**: `{ "access_token": "...", "token_type": "bearer", "user": { ... } }`

### `GET /auth/me`
Return the currently authenticated user profile.

---

## Research Workflows

### `GET /research/projects`
List all research projects and nested research runs owned by the authenticated user.

### `POST /research/runs`
Create and launch an autonomous LangGraph research run.
- **Body**:
  ```json
  {
    "query_text": "Evaluate multi-agent RAG architectures for scientific synthesis",
    "project_title": "Agentic RAG Survey",
    "depth": "standard",
    "max_sources": 12
  }
  ```
- **Response (`201`)**: `ResearchQuerySummary`

### `GET /research/runs/{query_id}`
Get complete status, plan, subtasks, deduplicated sources, extracted document counts, fact-checked findings, and execution logs.

### `GET /research/runs/{query_id}/stream`
Server-Sent Events (`text/event-stream`) streaming live LangGraph agent transitions.

### `POST /research/runs/{query_id}/approve`
Human-in-the-loop gate action when `status == "awaiting_approval"`.
- **Body**:
  ```json
  {
    "decision": "approve",
    "feedback": "Looks thorough; emphasize empirical comparisons."
  }
  ```
  (`decision` can be `"approve"` or `"revise"`).

### `DELETE /research/runs/{query_id}`
Delete a research run and cascade-delete associated sources, findings, reports, and chat history.

---

## Reports & Exports

### `GET /reports/{query_id}`
Retrieve the generated 11-section academic report (`sections_json`, `markdown_content`, `references`).

### `GET /reports/{query_id}/export/markdown`
Download the report as a `.md` file.

### `GET /reports/{query_id}/export/pdf`
Download the report as a formatted `.pdf` file generated via ReportLab.

---

## Context-Aware Chat

### `GET /chat/{query_id}`
Retrieve persisted chat history for a research run.

### `POST /chat/{query_id}`
Ask a follow-up question grounded in the FAISS vector store and generated report.
- **Body**: `{ "message": "Which sources disagree on retrieval latency?" }`
- **Response (`200`)**: `ChatMessageResponse` including grounded `citations_json`.

---

## Health

### `GET /health`
Check API status, database connectivity, and configured LLM provider.
