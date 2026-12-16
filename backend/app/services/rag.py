"""FAISS + SentenceTransformers RAG service for semantic indexing and retrieval."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import faiss
import numpy as np

from app.core.config import get_settings
from app.core.logging import logger


@dataclass
class TextChunk:
    chunk_id: str
    source_id: str
    source_title: str
    source_url: str
    text: str
    chunk_index: int


@dataclass
class RetrievedChunk:
    chunk_id: str
    source_id: str
    source_title: str
    source_url: str
    text: str
    score: float


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> List[str]:
    """Split text into overlapping character chunks aligned near sentence/word boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            boundary = max(cleaned.rfind(". ", start, end), cleaned.rfind("\n", start, end))
            if boundary > start + int(chunk_size * 0.5):
                end = boundary + 1
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start += step
    return chunks


class EmbeddingBackend:
    """Lazy SentenceTransformers embedder with deterministic fallback for offline tests."""

    def __init__(self, model_name: str, force_hash_fallback: bool = False) -> None:
        self.model_name = model_name
        self._model = None
        self._use_fallback = force_hash_fallback
        self.dim = 384

    def _ensure_model(self) -> None:
        if self._use_fallback or self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            test_vec = self._model.encode(["test"], normalize_embeddings=True)
            self.dim = int(test_vec.shape[1])
        except Exception as exc:
            logger.warning(
                "SentenceTransformer '%s' unavailable (%s); using deterministic local n-gram embeddings.",
                self.model_name,
                exc,
            )
            self._use_fallback = True

    def embed(self, texts: List[str]) -> np.ndarray:
        """Encode texts into L2-normalized float32 vectors."""
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)

        self._ensure_model()
        if not self._use_fallback and self._model is not None:
            vecs = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(vecs, dtype=np.float32)

        # Deterministic hashed trigram + token projection (cosine similarity via IndexFlatIP)
        matrix = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = [t.strip(".,;:!?()[]{}\"'").lower() for t in text.split() if len(t) > 1]
            for tok in tokens:
                digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
                bucket = int.from_bytes(digest[:4], "little") % self.dim
                sign = 1.0 if (digest[4] & 1) == 0 else -1.0
                matrix[row_idx, bucket] += sign
            norm = float(np.linalg.norm(matrix[row_idx]))
            if norm > 0:
                matrix[row_idx] /= norm
        return matrix


_EMBEDDER_CACHE: Dict[str, EmbeddingBackend] = {}


def get_embedder(force_hash_fallback: bool = False) -> EmbeddingBackend:
    settings = get_settings()
    key = f"{settings.embedding_model}:{force_hash_fallback}"
    if key not in _EMBEDDER_CACHE:
        _EMBEDDER_CACHE[key] = EmbeddingBackend(
            model_name=settings.embedding_model,
            force_hash_fallback=force_hash_fallback,
        )
    return _EMBEDDER_CACHE[key]


class QueryVectorStore:
    """FAISS vector store scoped to a single ResearchQuery."""

    def __init__(self, query_id: str, embedder: Optional[EmbeddingBackend] = None) -> None:
        settings = get_settings()
        self.query_id = query_id
        self.base_dir = Path(settings.vector_store_dir) / query_id
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.base_dir / "index.faiss"
        self.meta_path = self.base_dir / "chunks.json"
        self.embedder = embedder or get_embedder()
        self.chunks: List[Dict[str, Any]] = []
        self.index: Optional[faiss.IndexFlatIP] = None
        self._load_if_exists()

    def _load_if_exists(self) -> None:
        if self.index_path.exists() and self.meta_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                self.chunks = json.loads(self.meta_path.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning("Failed to reload FAISS index for %s: %s", self.query_id, exc)
                self.index = None
                self.chunks = []

    def add_chunks(self, items: List[TextChunk]) -> int:
        """Embed and index a batch of TextChunk items, persisting to disk."""
        if not items:
            return 0
        vectors = self.embedder.embed([c.text for c in items])
        dim = vectors.shape[1]
        if self.index is None:
            self.index = faiss.IndexFlatIP(dim)
        self.index.add(vectors)
        for c in items:
            self.chunks.append(
                {
                    "chunk_id": c.chunk_id,
                    "source_id": c.source_id,
                    "source_title": c.source_title,
                    "source_url": c.source_url,
                    "text": c.text,
                    "chunk_index": c.chunk_index,
                }
            )
        faiss.write_index(self.index, str(self.index_path))
        self.meta_path.write_text(json.dumps(self.chunks, ensure_ascii=False, indent=2), encoding="utf-8")
        return len(items)

    def search(self, query: str, top_k: int = 5) -> List[RetrievedChunk]:
        """Semantic top-k retrieval over indexed research chunks."""
        if self.index is None or not self.chunks:
            return []
        q_vec = self.embedder.embed([query])
        k = min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_vec, k)
        results: List[RetrievedChunk] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue
            meta = self.chunks[idx]
            results.append(
                RetrievedChunk(
                    chunk_id=meta["chunk_id"],
                    source_id=meta["source_id"],
                    source_title=meta["source_title"],
                    source_url=meta["source_url"],
                    text=meta["text"],
                    score=round(float(score), 4),
                )
            )
        return results
