"""Vector storage and similarity search using FAISS with pure-Python fallback."""

import logging
import math
from typing import List, Tuple

from ai_modules.rag.text_chunker import TextChunk

logger = logging.getLogger(__name__)


class VectorStore:
    """Stores text chunks and their embeddings for fast similarity search."""

    def __init__(self, dimension: int):
        self.dimension = dimension
        self._chunks: List[TextChunk] = []
        self._vectors: List[List[float]] = []
        self._faiss_index = None

        try:
            import faiss

            self._faiss = faiss
            self._faiss_index = faiss.IndexFlatIP(dimension)
        except Exception as exc:
            logger.info("FAISS unavailable (%s); using in-memory cosine similarity.", exc)
            self._faiss = None

    def add(self, chunks: List[TextChunk], vectors: List[List[float]]) -> None:
        """Add chunks and corresponding normalized vectors to the index."""
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length.")
        if not chunks:
            return

        self._chunks.extend(chunks)
        self._vectors.extend(vectors)

        if self._faiss_index is not None:
            import numpy as np

            arr = np.array(vectors, dtype="float32")
            self._faiss_index.add(arr)

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Tuple[TextChunk, float]]:
        """Return top_k (TextChunk, score) pairs ordered by descending similarity."""
        if not self._chunks:
            return []

        k = min(top_k, len(self._chunks))

        if self._faiss_index is not None:
            import numpy as np

            q = np.array([query_vector], dtype="float32")
            scores, indices = self._faiss_index.search(q, k)
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0:
                    results.append((self._chunks[idx], float(score)))
            return results

        # Pure-Python cosine similarity fallback
        scored = [
            (chunk, self._cosine_similarity(query_vector, vec))
            for chunk, vec in zip(self._chunks, self._vectors)
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:k]

    def count(self) -> int:
        return len(self._chunks)

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)
