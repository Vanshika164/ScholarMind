"""Agent B: Web & Academic Search Agent."""

from dataclasses import asdict
from typing import Any, Dict, List, Optional

from app.agents.state import ResearchState
from app.services.search_tools import ResearchSearchClient, SearchHit


def run_search_agent(
    state: ResearchState,
    search_client: Optional[ResearchSearchClient] = None,
) -> Dict[str, Any]:
    """Execute multi-provider search (Tavily, arXiv, Semantic Scholar) for each subtask."""
    client = search_client or ResearchSearchClient()
    tasks = [dict(t) for t in state.get("tasks", [])]
    max_sources = int(state.get("max_sources", 12))
    retries = int(state.get("search_retries", 0))
    feedback = state.get("human_feedback") or ""

    per_task_limit = max(2, min(5, max_sources // max(1, len(tasks)) + 1))
    all_hits: List[Dict[str, Any]] = list(state.get("raw_hits") or [])
    seen_urls = {h.get("canonical_url") for h in all_hits if h.get("canonical_url")}

    for task in tasks:
        query_str = task["search_query"]
        if retries > 0:
            # Broaden query on retry
            query_str = f"{state['query_text']} {task['title']}"
            task["retry_count"] = int(task.get("retry_count", 0)) + 1
        elif feedback and state.get("approval_status") == "revise":
            query_str = f"{task['search_query']} {feedback[:80]}"

        hits: List[SearchHit] = client.search_all(
            query=query_str,
            target_types=task.get("target_source_types") or ["web", "academic"],
            per_provider=per_task_limit,
        )
        added_for_task = 0
        for hit in hits:
            canon = hit.canonical_url
            if canon in seen_urls:
                continue
            seen_urls.add(canon)
            record = asdict(hit)
            record["canonical_url"] = canon
            record["task_title"] = task["title"]
            all_hits.append(record)
            added_for_task += 1

        task["status"] = "completed" if added_for_task > 0 or retries > 0 else "empty"

    # Cap total raw hits reasonably while keeping diversity across providers
    all_hits = all_hits[: max_sources * 2]
    return {
        "tasks": tasks,
        "raw_hits": all_hits,
        "search_retries": retries + (1 if len(all_hits) < 3 else 0),
    }
