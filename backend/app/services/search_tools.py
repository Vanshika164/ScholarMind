"""External research search clients: Tavily Search, arXiv API, and Semantic Scholar API."""

from dataclasses import dataclass, field
from typing import List, Optional
from urllib.parse import urlparse, urlunparse

import arxiv
import httpx

from app.core.config import get_settings
from app.core.logging import logger


@dataclass
class SearchHit:
    """Normalized search result across web and academic providers."""

    url: str
    title: str
    snippet: str
    provider: str  # tavily | arxiv | semantic_scholar
    source_type: str  # web | paper | pdf
    published_date: Optional[str] = None
    authors: List[str] = field(default_factory=list)
    credibility_score: float = 0.75
    pdf_url: Optional[str] = None

    @property
    def canonical_url(self) -> str:
        parsed = urlparse(self.url.strip())
        scheme = parsed.scheme.lower() or "https"
        netloc = parsed.netloc.lower().removeprefix("www.")
        path = parsed.path.rstrip("/") or "/"
        return urlunparse((scheme, netloc, path, "", "", ""))


def _score_web_credibility(url: str) -> float:
    host = urlparse(url).netloc.lower()
    if any(suffix in host for suffix in (".edu", ".gov", "arxiv.org", "nature.com", "science.org", "acm.org", "ieee.org")):
        return 0.92
    if any(domain in host for domain in ("nih.gov", "who.int", "wikipedia.org", "mit.edu", "stanford.edu", "github.com")):
        return 0.85
    return 0.72


class ResearchSearchClient:
    """Unified multi-source search client for Tavily, arXiv, and Semantic Scholar."""

    def __init__(self, timeout: float = 15.0) -> None:
        self.settings = get_settings()
        self.timeout = timeout

    def search_tavily(self, query: str, max_results: int = 5) -> List[SearchHit]:
        """Search the web using Tavily Search API."""
        api_key = self.settings.tavily_api_key
        if not api_key:
            logger.info("TAVILY_API_KEY not set; skipping Tavily search for '%s'.", query)
            return []

        try:
            from tavily import TavilyClient

            client = TavilyClient(api_key=api_key)
            resp = client.search(
                query=query,
                search_depth="advanced",
                max_results=max_results,
                include_raw_content=False,
            )
            hits: List[SearchHit] = []
            for item in resp.get("results", []):
                url = item.get("url", "").strip()
                if not url:
                    continue
                is_pdf = url.lower().endswith(".pdf")
                hits.append(
                    SearchHit(
                        url=url,
                        title=(item.get("title") or url)[:500],
                        snippet=(item.get("content") or "")[:1500],
                        provider="tavily",
                        source_type="pdf" if is_pdf else "web",
                        published_date=item.get("published_date"),
                        credibility_score=_score_web_credibility(url),
                        pdf_url=url if is_pdf else None,
                    )
                )
            return hits
        except Exception as exc:
            logger.warning("Tavily search failed for '%s': %s", query, exc)
            return []

    def search_arxiv(self, query: str, max_results: int = 4) -> List[SearchHit]:
        """Search academic preprints using the arXiv API."""
        try:
            client = arxiv.Client(page_size=max_results, delay_seconds=1.0, num_retries=2)
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.Relevance,
            )
            hits: List[SearchHit] = []
            for result in client.results(search):
                published = result.published.strftime("%Y-%m-%d") if result.published else None
                authors = [a.name for a in result.authors[:8]]
                hits.append(
                    SearchHit(
                        url=result.entry_id,
                        title=(result.title or "arXiv Paper").replace("\n", " ").strip()[:500],
                        snippet=(result.summary or "").replace("\n", " ").strip()[:2000],
                        provider="arxiv",
                        source_type="paper",
                        published_date=published,
                        authors=authors,
                        credibility_score=0.93,
                        pdf_url=result.pdf_url,
                    )
                )
            return hits
        except Exception as exc:
            logger.warning("arXiv search failed for '%s': %s", query, exc)
            return []

    def search_semantic_scholar(self, query: str, max_results: int = 4) -> List[SearchHit]:
        """Search peer-reviewed academic literature via Semantic Scholar Graph API."""
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,abstract,url,year,publicationDate,authors,openAccessPdf,citationCount",
        }
        headers = {}
        if self.settings.semantic_scholar_api_key:
            headers["x-api-key"] = self.settings.semantic_scholar_api_key

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, params=params, headers=headers)
                if resp.status_code == 429:
                    logger.warning("Semantic Scholar rate-limited for query '%s'.", query)
                    return []
                resp.raise_for_status()
                data = resp.json()

            hits: List[SearchHit] = []
            for paper in data.get("data", []):
                paper_url = paper.get("url")
                if not paper_url:
                    continue
                open_pdf = (paper.get("openAccessPdf") or {}).get("url")
                pub_date = paper.get("publicationDate") or (
                    str(paper.get("year")) if paper.get("year") else None
                )
                citations = paper.get("citationCount") or 0
                cred = min(0.98, 0.86 + (0.08 if citations >= 20 else 0.03))
                hits.append(
                    SearchHit(
                        url=paper_url,
                        title=(paper.get("title") or "Semantic Scholar Paper")[:500],
                        snippet=(paper.get("abstract") or "")[:2000],
                        provider="semantic_scholar",
                        source_type="paper",
                        published_date=pub_date,
                        authors=[a.get("name", "") for a in (paper.get("authors") or [])[:8] if a.get("name")],
                        credibility_score=round(cred, 2),
                        pdf_url=open_pdf,
                    )
                )
            return hits
        except Exception as exc:
            logger.warning("Semantic Scholar search failed for '%s': %s", query, exc)
            return []

    def search_all(
        self,
        query: str,
        target_types: Optional[List[str]] = None,
        per_provider: int = 4,
    ) -> List[SearchHit]:
        """Run targeted searches across configured providers and deduplicate by canonical URL."""
        targets = set(target_types or ["web", "academic"])
        raw_hits: List[SearchHit] = []

        if "web" in targets or "news" in targets:
            raw_hits.extend(self.search_tavily(query, max_results=per_provider))
        if "academic" in targets or "paper" in targets:
            raw_hits.extend(self.search_arxiv(query, max_results=per_provider))
            raw_hits.extend(self.search_semantic_scholar(query, max_results=per_provider))
        if not raw_hits:
            # Always fall back to arXiv + Semantic Scholar if Tavily wasn't requested or had no key
            raw_hits.extend(self.search_arxiv(query, max_results=per_provider))
            raw_hits.extend(self.search_semantic_scholar(query, max_results=per_provider))

        seen = set()
        unique: List[SearchHit] = []
        for hit in raw_hits:
            canon = hit.canonical_url
            if canon not in seen:
                seen.add(canon)
                unique.append(hit)
        return unique
