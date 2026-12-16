# ScholarMind AI — Autonomous Multi-Agent Research Platform

ScholarMind AI is a production-grade autonomous research platform powered by **FastAPI**, **LangGraph**, **LangChain**, **FAISS + SentenceTransformers RAG**, **SQLAlchemy (PostgreSQL / SQLite)**, and a **React + TypeScript + Tailwind CSS + Recharts + Three.js** 3D dashboard.

Instead of acting as a single-turn chatbot, ScholarMind orchestrates six specialized AI agents through a stateful **LangGraph** workflow—planning research subtasks, querying web and academic databases, extracting and deduplicating HTML/PDF documents, indexing chunks into **FAISS**, analyzing cross-source patterns, fact-checking claims against retrieved evidence, pausing for **Human Approval**, and generating 11-section academic reports with **Markdown** and **PDF** exports.

---

## Core Architecture & 6 Specialized Agents

1. **Research Planning Agent (`planner.py`)**: Clarifies research objectives, decides required evidence, and decomposes complex topics into 3–6 focused subtasks.
2. **Web & Academic Search Agent (`researcher.py`)**: Queries **Tavily Search API**, **arXiv API**, and **Semantic Scholar API**, storing canonical URLs, authors, and publication dates with automatic retry logic.
3. **Data Collection Agent (`collector.py`)**: Extracts readable content from web pages (BeautifulSoup) and PDFs (**PyPDF**), removes duplicates via canonical URL + SHA-256 content hashes, chunks text, and indexes embeddings into **FAISS**.
4. **Research Analysis Agent (`analyst.py`)**: Uses RAG retrieval to summarize findings, identify patterns, compare sources, and surface advantages, limitations, and research gaps.
5. **Fact-Checking Agent (`fact_checker.py`)**: Verifies every candidate finding against FAISS evidence, flags conflicting or unsupported claims, and attaches explicit source citations.
6. **Report Generation Agent (`reporter.py`)**: Synthesizes an 11-section academic report (`Abstract`, `Introduction`, `Research Objectives`, `Literature Review`, `Methodology`, `Key Findings`, `Comparative Analysis`, `Challenges and Limitations`, `Future Scope`, `Conclusion`, `References`) and exports **Markdown** and **PDF** (`ReportLab`).

---

## Folder Structure

```text
AI Powered research agent/
├── backend/
│   ├── app/
│   │   ├── api/routes/         # auth, research, reports, chat, health
│   │   ├── agents/             # state, 6 specialized agents, LangGraph StateGraph
│   │   ├── core/               # config, JWT/bcrypt security, logging, rate limiter
│   │   ├── db/                 # SQLAlchemy session & 9+ ORM models
│   │   ├── schemas/            # Pydantic v2 request/response contracts
│   │   ├── services/           # LLM factory, search APIs, HTML/PDF extractor, FAISS RAG, PDF export, SSE orchestrator
│   │   └── main.py
│   ├── tests/                  # Unit, LangGraph HITL, and FastAPI E2E tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/                # Typed API client & SSE URL builder
│   │   ├── components/         # 3D Hero, 3D Knowledge Graph, ProgressTracker, AgentDashboard, SourcesPanel, ReportViewer, ReportChat
│   │   ├── context/            # JWT AuthContext
│   │   ├── pages/              # LandingPage, AuthPage, WorkspacePage
│   │   └── types/
│   ├── package.json
│   └── Dockerfile
├── docs/
│   ├── ARCHITECTURE.md
│   └── API.md
├── .env.example
├── docker-compose.yml
└── render.yaml
```

---

## Quick Start (Local Development)

### 1. Configure Environment Variables
Copy `.env.example` to `.env` at the project root (or `backend/.env`) and add your API keys:
```bash
cp .env.example .env
```
Recommended keys:
- `GEMINI_API_KEY` (or set `LLM_PROVIDER=openai` with `OPENAI_API_KEY`)
- `TAVILY_API_KEY` for web search (arXiv & Semantic Scholar work out of the box without keys)

### 2. Run Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Open interactive Swagger docs at `http://localhost:8000/docs`.

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Tests

### Backend Tests (`pytest`)
```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

### Frontend Type-Check & Build
```bash
cd frontend
npm run build
```

---

## Deployment

### Docker Compose (PostgreSQL + Backend + Frontend)
```bash
docker compose up --build -d
```
Access the app at `http://localhost:3000`.

### Render Cloud Deployment
Push this repository to GitHub and deploy using the included `render.yaml` Blueprint (provisions managed PostgreSQL, Docker backend service, and static frontend).
