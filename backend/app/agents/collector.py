"""Agent C: Data Collection, Deduplication, Cleaning, and RAG Indexing Agent."""

import uuid
from typing import Any, Dict, List, Optional

from app.agents.state import ResearchState
from app.core.config import get_settings
from app.services.extractor import DocumentExtractor
from app.services.rag import EmbeddingBackend, QueryVectorStore, TextChunk, chunk_text
from app.services.search_tools import SearchHit


def run_collector_agent(
    state: ResearchState,
    extractor: Optional[DocumentExtractor] = None,
    embedder: Optional[EmbeddingBackend] = None,
) -> Dict[str, Any]:
    """Extract clean text from web pages and PDFs, deduplicate, and index into FAISS."""
    settings = get_settings()
    doc_extractor = extractor or DocumentExtractor()
    query_id = state["query_id"]
    max_sources = int(state.get("max_sources", 12))
    raw_hits = state.get("raw_hits") or []

    vector_store = QueryVectorStore(query_id=query_id, embedder=embedder)

    seen_hashes = set()
    seen_urls = set()
    collected_sources: List[Dict[str, Any]] = []
    chunks_to_index: List[TextChunk] = []
    documents_count = 0

    for hit_dict in raw_hits:
        if len([s for s in collected_sources if not s["is_duplicate"]]) >= max_sources:
            break

        hit = SearchHit(
            url=hit_dict["url"],
            title=hit_dict["title"],
            snippet=hit_dict.get("snippet", ""),
            provider=hit_dict.get("provider", "tavily"),
            source_type=hit_dict.get("source_type", "web"),
            published_date=hit_dict.get("published_date"),
            authors=hit_dict.get("authors") or [],
            credibility_score=float(hit_dict.get("credibility_score", 0.75)),
            pdf_url=hit_dict.get("pdf_url"),
        )
        canon = hit.canonical_url
        if canon in seen_urls:
            continue
        seen_urls.add(canon)

        extracted = doc_extractor.extract_for_hit(hit)
        if extracted is None:
            continue

        is_dup = extracted.content_hash in seen_hashes
        seen_hashes.add(extracted.content_hash)

        source_id = str(uuid.uuid4())
        pieces = [] if is_dup else chunk_text(
            extracted.cleaned_text,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap,
        )

        for idx, piece in enumerate(pieces):
            chunks_to_index.append(
                TextChunk(
                    chunk_id=f"{source_id}:{idx}",
                    source_id=source_id,
                    source_title=hit.title,
                    source_url=hit.url,
                    text=piece,
                    chunk_index=idx,
                )
            )

        if not is_dup:
            documents_count += 1

        collected_sources.append(
            {
                "id": source_id,
                "url": hit.url,
                "canonical_url": canon,
                "title": hit.title,
                "source_type": hit.source_type,
                "provider": hit.provider,
                "published_date": hit.published_date,
                "authors": hit.authors,
                "snippet": hit.snippet[:1000],
                "credibility_score": hit.credibility_score,
                "content_hash": extracted.content_hash,
                "is_duplicate": is_dup,
                "cleaned_text": extracted.cleaned_text,
                "word_count": extracted.word_count,
                "chunk_count": len(pieces),
                "extraction_method": extracted.extraction_method,
            }
        )

    indexed = vector_store.add_chunks(chunks_to_index)
    return {
        "sources": collected_sources,
        "documents_count": documents_count,
        "chunks_indexed": indexed,
    }
