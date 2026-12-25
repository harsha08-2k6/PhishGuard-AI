"""Embedding generation using Sentence Transformers with a lightweight local fallback."""

import hashlib
import logging
import math
import re
from typing import List

logger = logging.getLogger(__name__)


class EmbeddingProvider:
    """Generates normalized dense vectors for text inputs."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2", fallback_dim: int = 128):
        self.model_name = model_name
        self.fallback_dim = fallback_dim
        self._st_model = None
        self._use_fallback = False

        try:
            from sentence_transformers import SentenceTransformer

            self._st_model = SentenceTransformer(model_name)
        except Exception as exc:
            logger.info(
                "SentenceTransformer unavailable (%s); using deterministic hash embeddings.",
                exc,
            )
            self._use_fallback = True

    @property
    def dimension(self) -> int:
        if self._st_model is not None:
            if hasattr(self._st_model, "get_embedding_dimension"):
                return int(self._st_model.get_embedding_dimension())
            return int(self._st_model.get_sentence_embedding_dimension())
        return self.fallback_dim

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts into normalized float vectors."""
        if not texts:
            return []
        if self._st_model is not None and not self._use_fallback:
            vectors = self._st_model.encode(texts, normalize_embeddings=True)
            return [vec.tolist() for vec in vectors]
        return [self._hash_embed(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        """Embed a single query string."""
        return self.embed_texts([query])[0]

    def _hash_embed(self, text: str) -> List[float]:
        """Deterministic bag-of-tokens hash embedding for dependency-free local testing."""
        vec = [0.0] * self.fallback_dim
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vec

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.fallback_dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec
