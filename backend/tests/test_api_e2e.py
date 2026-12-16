"""End-to-end FastAPI test covering research run, approval, report export, and RAG chat."""

import time


def test_end_to_end_research_api_flow(client, monkeypatch):
    # Register user
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e@example.com",
            "full_name": "Grace Hopper",
            "password": "SecurePassword123!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Patch orchestrator graph builder dependencies for deterministic offline E2E test
    from tests.conftest import DeterministicTestLLM
    from tests.test_agents_and_graph import _FakeExtractor, _FakeSearchClient
    from app.services.rag import EmbeddingBackend
    import app.agents.graph as graph_mod
    import app.api.routes.chat as chat_mod

    fake_llm = DeterministicTestLLM()
    fake_embedder = EmbeddingBackend(model_name="hash-test", force_hash_fallback=True)
    orig_build = graph_mod.build_research_graph

    def _patched_build(**kwargs):
        return orig_build(
            llm=fake_llm,
            search_client=_FakeSearchClient(),
            extractor=_FakeExtractor(),
            embedder=fake_embedder,
            checkpointer=kwargs.get("checkpointer"),
            event_callback=kwargs.get("event_callback"),
        )

    monkeypatch.setattr("app.services.orchestrator.build_research_graph", _patched_build)
    monkeypatch.setattr(chat_mod, "invoke_text_llm", lambda system_prompt, user_prompt: "Grounded answer [1].")
    monkeypatch.setattr("app.services.rag.get_embedder", lambda force_hash_fallback=False: fake_embedder)
    monkeypatch.setattr(chat_mod, "QueryVectorStore", lambda query_id: __import__("app.services.rag", fromlist=["QueryVectorStore"]).QueryVectorStore(query_id, embedder=fake_embedder))

    # 1. Start research run
    run_resp = client.post(
        "/api/v1/research/runs",
        headers=headers,
        json={
            "query_text": "Multi-agent RAG architectures for automated scientific literature review",
            "depth": "standard",
            "max_sources": 6,
        },
    )
    assert run_resp.status_code == 201, run_resp.text
    query_id = run_resp.json()["id"]

    # 2. Poll until awaiting_approval
    detail = None
    for _ in range(40):
        r = client.get(f"/api/v1/research/runs/{query_id}", headers=headers)
        assert r.status_code == 200
        detail = r.json()
        if detail["status"] == "awaiting_approval":
            break
        time.sleep(0.15)
    assert detail is not None and detail["status"] == "awaiting_approval", detail
    assert len(detail["sources"]) == 3
    assert len(detail["findings"]) >= 1

    # 3. Approve at HITL gate
    app_resp = client.post(
        f"/api/v1/research/runs/{query_id}/approve",
        headers=headers,
        json={"decision": "approve", "feedback": "Approved for report generation."},
    )
    assert app_resp.status_code == 200

    # 4. Poll until completed
    for _ in range(40):
        r = client.get(f"/api/v1/research/runs/{query_id}", headers=headers)
        detail = r.json()
        if detail["status"] == "completed":
            break
        time.sleep(0.15)
    assert detail["status"] == "completed"
    assert detail["has_report"] is True

    # 5. Fetch report + export Markdown & PDF
    rep_resp = client.get(f"/api/v1/reports/{query_id}", headers=headers)
    assert rep_resp.status_code == 200
    assert "abstract" in rep_resp.json()["sections_json"]

    md_resp = client.get(f"/api/v1/reports/{query_id}/export/markdown", headers=headers)
    assert md_resp.status_code == 200
    assert "## 1. Abstract" in md_resp.text

    pdf_resp = client.get(f"/api/v1/reports/{query_id}/export/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content[:4] == b"%PDF"

    # 6. Chat with report
    chat_resp = client.post(
        f"/api/v1/chat/{query_id}",
        headers=headers,
        json={"message": "What are the main findings on vector retrieval?"},
    )
    assert chat_resp.status_code == 200
    assert "Grounded answer" in chat_resp.json()["content"]
    assert len(chat_resp.json()["citations_json"]) >= 1

    hist_resp = client.get(f"/api/v1/chat/{query_id}", headers=headers)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 2


def test_health_and_validation_guards(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert health.json()["database"] == "connected"

    # Unauthenticated access blocked
    unauth = client.get("/api/v1/research/projects")
    assert unauth.status_code == 401

    # Invalid short query rejected after auth
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "validator@example.com",
            "full_name": "Alan Turing",
            "password": "StrongPassword123!",
        },
    )
    token = reg.json()["access_token"]
    bad_run = client.post(
        "/api/v1/research/runs",
        headers={"Authorization": f"Bearer {token}"},
        json={"query_text": "hi", "depth": "standard", "max_sources": 5},
    )
    assert bad_run.status_code == 422
