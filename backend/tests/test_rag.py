"""Tests for chunking, FAISS indexing, persistence, and semantic retrieval."""

from app.services.rag import EmbeddingBackend, QueryVectorStore, TextChunk, chunk_text


def test_chunking_and_faiss_retrieval(test_env):
    long_text = " ".join([f"Sentence number {i} discusses FAISS vector indexing." for i in range(60)])
    pieces = chunk_text(long_text, chunk_size=260, overlap=40)
    assert len(pieces) >= 3

    embedder = EmbeddingBackend(model_name="hash-test", force_hash_fallback=True)
    store = QueryVectorStore(query_id="rag-unit-test", embedder=embedder)

    added = store.add_chunks(
        [
            TextChunk(
                chunk_id="c1",
                source_id="src-1",
                source_title="LangGraph Paper",
                source_url="https://example.org/langgraph",
                text="LangGraph enables cyclic state graphs with human-in-the-loop checkpoints.",
                chunk_index=0,
            ),
            TextChunk(
                chunk_id="c2",
                source_id="src-2",
                source_title="FAISS Guide",
                source_url="https://example.org/faiss",
                text="FAISS provides fast inner-product similarity search over dense embeddings.",
                chunk_index=0,
            ),
        ]
    )
    assert added == 2

    # Reload from disk to confirm persistence
    reloaded = QueryVectorStore(query_id="rag-unit-test", embedder=embedder)
    hits = reloaded.search("human-in-the-loop checkpoints in LangGraph", top_k=2)
    assert len(hits) == 2
    assert hits[0].source_id == "src-1"
