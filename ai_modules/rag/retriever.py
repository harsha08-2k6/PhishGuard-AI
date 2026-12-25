"""Retriever combining EmbeddingProvider and VectorStore."""

from dataclasses import dataclass
from typing import List

from ai_modules.rag.embeddings import EmbeddingProvider
from ai_modules.rag.text_chunker import TextChunk
from ai_modules.rag.vector_store import VectorStore


@dataclass
class RetrievedChunk:
    """A retrieved chunk with its similarity and reranked scores."""

    chunk: TextChunk
    score: float
    rerank_score: float = 0.0


class Retriever:
    """Indexes chunks and retrieves top-k candidates for a query."""

    def __init__(self, embedder: EmbeddingProvider, vector_store: VectorStore):
        self.embedder = embedder
        self.vector_store = vector_store

    def index_chunks(self, chunks: List[TextChunk]) -> int:
        """Embed and store chunks in the vector store."""
        if not chunks:
            return 0
        vectors = self.embedder.embed_texts([c.text for c in chunks])
        self.vector_store.add(chunks, vectors)
        return len(chunks)

    def retrieve(self, query: str, top_k: int = 5) -> List[RetrievedChunk]:
        """Retrieve top_k chunks for a natural language query."""
        query_vec = self.embedder.embed_query(query)
        matches = self.vector_store.search(query_vec, top_k=top_k)
        return [RetrievedChunk(chunk=chunk, score=score, rerank_score=score) for chunk, score in matches]
