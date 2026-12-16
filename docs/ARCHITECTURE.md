# System Architecture & Implementation Plan

## 1. High-Level Architecture

The **AI-Powered Autonomous Research Agent** (ScholarMind AI) is a multi-agent research platform built with **FastAPI**, **LangGraph**, **LangChain**, **FAISS + SentenceTransformers**, **SQLAlchemy (PostgreSQL / SQLite)**, and a **React + TypeScript + Tailwind CSS + Recharts + Three.js** frontend.

```mermaid
flowchart TB
    UI["React + Tailwind + Three.js + Recharts Frontend"]
    API["FastAPI Gateway (JWT Auth, Rate Limiting, SSE Stream)"]
    DB["PostgreSQL / SQLite (9 Core Entities + Execution Logs)"]
    VDB["FAISS Vector Store (SentenceTransformers Embeddings)"]

    subgraph LG["LangGraph Autonomous Research StateGraph"]
        P["1. Planning & Task Decomposition Agent"]
        S["2. Web & Academic Search Agent (Tavily, arXiv, Semantic Scholar)"]
        C["3. Data Collection & Deduplication Agent (HTML + PyPDF)"]
        I["4. Chunking & RAG Indexing"]
        A["5. Research Analysis Agent"]
        F["6. Fact-Checking & Citation Agent"]
        H{"7. Human Approval Gate (Interrupt)"}
        R["8. Report Generation Agent (11 Sections + MD/PDF)"]
    end

    UI <-->|REST + SSE| API
    API --> DB
    API --> LG
    LG --> DB
    LG --> VDB
    API -->|RAG Q&A| VDB
```

## 2. Autonomous LangGraph Workflow

1. **User Query** enters `/api/v1/research/runs` with topic, depth, and optional search preferences.
2. **Research Planning & Task Decomposition (`planner_node`)**: Produces research objectives, structured plan, and 3–6 targeted sub-questions with search queries.
3. **Web & Academic Search (`search_node`)**: Queries **Tavily Search**, **arXiv API**, and **Semantic Scholar API** with automatic retries and rate-limit handling, storing URLs and publication dates.
4. **Data Collection & Processing (`collector_node`)**: Downloads HTML pages and PDFs (`pypdf`), cleans text, deduplicates via canonical URL and SHA-256 content hashes, and chunks documents into overlapping passages.
5. **Vector Indexing (`rag_index_node`)**: Embeds chunks with **SentenceTransformers** (`all-MiniLM-L6-v2`) and indexes them into a per-project **FAISS** vector store.
6. **Research Analysis (`analyst_node`)**: Synthesizes retrieved evidence to identify key findings, cross-source comparisons, advantages, limitations, and research gaps.
7. **Fact Verification (`fact_checker_node`)**: Retrieves top-k supporting/contradicting chunks from FAISS for each major claim, detects conflicts, flags unsupported statements (`verified`, `conflicting`, `unsupported`), and binds explicit source citations.
8. **Human Approval Gate (`human_approval`)**: Graph pauses via LangGraph checkpointing/interrupt before final synthesis. The user inspects the plan, sources, findings, and verification results, and chooses:
   - **Approve** → transitions to `reporter_node`.
   - **Revise** (with feedback) → conditional edge routes back to `search_node` or `analyst_node`.
9. **Report Generation (`reporter_node`)**: Generates all 11 academic sections + inline citations and exports **Markdown** and **PDF**.
10. **Chat with Report**: Context-aware RAG Q&A retrieves relevant chunks from the project's FAISS index + report sections and persists messages in `chat_history`.

## 3. Database Schema (9 Core Models)

- `users`: Authenticated researchers (`id`, `email`, `full_name`, `hashed_password`, `created_at`)
- `research_projects`: Top-level research workspaces (`id`, `user_id`, `title`, `description`, `status`, `created_at`)
- `research_queries`: Individual research runs (`id`, `project_id`, `query_text`, `depth`, `status`, `current_stage`, `plan_json`, `approval_status`, `human_feedback`, `error_message`)
- `research_tasks`: Decomposed subtasks (`id`, `query_id`, `title`, `search_query`, `rationale`, `status`, `retry_count`)
- `collected_sources`: Deduplicated sources (`id`, `query_id`, `url`, `canonical_url`, `title`, `source_type`, `provider`, `published_date`, `authors`, `credibility_score`, `content_hash`)
- `extracted_documents`: Cleaned content & chunk metadata (`id`, `source_id`, `query_id`, `cleaned_text`, `word_count`, `chunk_count`, `extraction_method`)
- `research_findings`: Analyzed & fact-checked claims (`id`, `query_id`, `category`, `claim`, `summary`, `verification_status`, `confidence_score`, `conflict_notes`, `citation_source_ids`)
- `generated_reports`: 11-section report payload (`id`, `query_id`, `title`, `sections_json`, `markdown_content`, `pdf_path`, `created_at`)
- `chat_history`: Context-aware Q&A turns (`id`, `query_id`, `user_id`, `role`, `content`, `citations_json`, `created_at`)
