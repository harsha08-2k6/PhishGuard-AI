"""Retrieval reranker combining semantic score with lexical keyword overlap."""

import re
from typing import List, Set

from ai_modules.rag.retriever import RetrievedChunk


class Reranker:
    """Re-ranks retrieved chunks to prioritize exact keyword coverage alongside semantics."""

    def __init__(self, lexical_weight: float = 0.35):
        self.lexical_weight = lexical_weight

    def rerank(self, query: str, candidates: List[RetrievedChunk], top_k: int = 3) -> List[RetrievedChunk]:
        if not candidates:
            return []

        query_tokens = self._tokenize(query)
        for item in candidates:
            chunk_tokens = self._tokenize(item.chunk.text)
            if query_tokens:
                overlap = len(query_tokens & chunk_tokens) / len(query_tokens)
            else:
                overlap = 0.0
            item.rerank_score = (1.0 - self.lexical_weight) * item.score + self.lexical_weight * overlap

        ranked = sorted(candidates, key=lambda c: c.rerank_score, reverse=True)
        return ranked[:top_k]

    _STOPWORDS: Set[str] = {
        "what", "who", "where", "when", "why", "how", "which", "is", "are",
        "was", "were", "do", "does", "did", "the", "and", "or", "of", "in",
        "on", "for", "to", "with", "per", "by", "from", "be", "been", "this",
        "that", "these", "those", "it", "its", "an",
    }

    @classmethod
    def _tokenize(cls, text: str) -> Set[str]:
        tokens = set(re.findall(r"[a-z0-9]{2,}", text.lower()))
        return tokens - cls._STOPWORDS
