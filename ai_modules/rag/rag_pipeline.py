"""End-to-end RAG pipeline: Question -> Retrieve -> Rank -> Add Evidence -> Generate -> Reference."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from ai_modules.llm.client import LLMClient, LLMConfig
from ai_modules.llm.prompts import SYSTEM_PROMPTS, render_prompt
from ai_modules.rag.document_loader import Document, load_document
from ai_modules.rag.embeddings import EmbeddingProvider
from ai_modules.rag.reranker import Reranker
from ai_modules.rag.retriever import RetrievedChunk, Retriever
from ai_modules.rag.text_chunker import chunk_text
from ai_modules.rag.vector_store import VectorStore
from ai_modules.reliability.abstention import compute_idf_evidence_coverage


@dataclass
class RAGResult:
    """Structured output from the RAG pipeline including citations."""

    question: str
    answer: str
    references: List[Dict[str, object]] = field(default_factory=list)
    evidence_text: str = ""
    abstained: bool = False
    abstention_reason: str = ""


class RAGPipeline:
    """Reusable RAG pipeline with evidence formatting and source references."""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        embedder: Optional[EmbeddingProvider] = None,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        min_score_threshold: float = 0.05,
        min_evidence_coverage: float = 0.40,
    ):
        self.llm_client = llm_client or LLMClient(LLMConfig.from_env())
        self.embedder = embedder or EmbeddingProvider()
        self.vector_store = VectorStore(dimension=self.embedder.dimension)
        self.retriever = Retriever(self.embedder, self.vector_store)
        self.reranker = Reranker()
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_score_threshold = min_score_threshold
        self.min_evidence_coverage = min_evidence_coverage

    def ingest_text(self, text: str, source: str = "inline_text") -> int:
        """Chunk and index raw text."""
        chunks = chunk_text(
            text=text,
            source=source,
            chunk_size=self.chunk_size,
            overlap=self.chunk_overlap,
        )
        return self.retriever.index_chunks(chunks)

    def ingest_file(self, file_path: str | Path) -> int:
        """Load a file (.txt, .md, .pdf), chunk it, and index it."""
        doc: Document = load_document(file_path)
        return self.ingest_text(doc.text, source=doc.source)

    def answer(self, question: str, retrieve_k: int = 5, final_k: int = 3) -> RAGResult:
        """Execute: Question -> Retrieve -> Rank -> Add Evidence -> Generate -> Reference."""
        # 1. Retrieve
        candidates = self.retriever.retrieve(question, top_k=retrieve_k)
        # 2. Rank
        ranked = self.reranker.rerank(question, candidates, top_k=final_k)

        if not ranked or ranked[0].rerank_score < self.min_score_threshold:
            return RAGResult(
                question=question,
                answer="Insufficient evidence found in the indexed knowledge base to answer this question.",
                references=[],
                evidence_text="",
                abstained=True,
                abstention_reason="Top retrieval score below minimum threshold.",
            )

        evidence_chunks = [r.chunk.text for r in ranked]
        corpus_chunks = [c.text for c in self.vector_store._chunks]
        coverage = compute_idf_evidence_coverage(question, evidence_chunks, corpus_chunks)
        if coverage < self.min_evidence_coverage:
            return RAGResult(
                question=question,
                answer="Insufficient evidence found in the indexed knowledge base to answer this question.",
                references=[],
                evidence_text="",
                abstained=True,
                abstention_reason=(
                    f"Low IDF-weighted evidence coverage ({coverage:.3f} < {self.min_evidence_coverage:.3f})."
                ),
            )

        # 3. Add Evidence
        evidence_text, references = self._format_evidence(ranked)

        # 4. Generate
        user_prompt = render_prompt("rag_qa", evidence=evidence_text, question=question)
        llm_res = self.llm_client.generate(
            prompt=user_prompt,
            system_prompt=SYSTEM_PROMPTS["rag_grounded"],
        )

        # 5. Reference
        return RAGResult(
            question=question,
            answer=llm_res.text,
            references=references,
            evidence_text=evidence_text,
            abstained=False,
        )

    @staticmethod
    def _format_evidence(ranked: List[RetrievedChunk]) -> tuple[str, List[Dict[str, object]]]:
        lines = []
        refs = []
        for idx, item in enumerate(ranked, start=1):
            ref_id = f"S{idx}"
            lines.append(f"[{ref_id}] ({item.chunk.source}): {item.chunk.text}")
            refs.append(
                {
                    "ref_id": ref_id,
                    "chunk_id": item.chunk.chunk_id,
                    "source": item.chunk.source,
                    "score": round(item.rerank_score, 4),
                    "snippet": item.chunk.text[:160],
                }
            )
        return "\n".join(lines), refs
