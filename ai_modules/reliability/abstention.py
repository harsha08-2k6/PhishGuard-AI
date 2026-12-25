"""Abstention logic when evidence is missing, low-scoring, unsupported, or conflicting."""

from dataclasses import dataclass
import math
import re
from typing import List, Optional, Set

from ai_modules.reliability.grounding import detect_conflicting_evidence, detect_missing_evidence

_STOPWORDS: Set[str] = {
    "what", "who", "where", "when", "why", "how", "which", "is", "are",
    "was", "were", "do", "does", "did", "the", "a", "an", "and", "or",
    "of", "in", "on", "for", "to", "with", "per", "by", "from", "be",
    "been", "this", "that", "these", "those", "it", "its", "much", "many",
    "long", "often", "include", "included", "required", "compare", "terms",
}


def _normalized_content_tokens(text: str) -> Set[str]:
    """Extract normalized non-stopword tokens with simple prefix stemming."""
    tokens = [t for t in re.findall(r"[a-z0-9]{2,}", text.lower()) if t not in _STOPWORDS]
    return {t[:5] if len(t) > 5 else t for t in tokens}


def compute_idf_evidence_coverage(
    question: str,
    evidence_chunks: List[str],
    corpus_chunks: Optional[List[str]] = None,
) -> float:
    """
    Compute IDF-weighted coverage of question content terms in retrieved evidence.
    Terms that appear in few or no corpus chunks receive higher weight than
    ubiquitous corpus terms, helping detect when a query asks about an entity
    present in the corpus but requests an unsupported fact.
    """
    q_tokens = _normalized_content_tokens(question)
    if not q_tokens:
        return 0.0

    ev_tokens = _normalized_content_tokens(" ".join(evidence_chunks))
    corpus = corpus_chunks if corpus_chunks else evidence_chunks
    total_docs = len(corpus)
    corpus_token_sets = [_normalized_content_tokens(doc) for doc in corpus]

    total_weight = 0.0
    matched_weight = 0.0
    for token in q_tokens:
        df = sum(1 for doc_tokens in corpus_token_sets if token in doc_tokens)
        idf = math.log((total_docs + 1) / (df + 1)) + 1.0
        total_weight += idf
        if token in ev_tokens:
            matched_weight += idf

    return round(matched_weight / total_weight, 4) if total_weight > 0 else 0.0


@dataclass
class AbstentionDecision:
    """Decision on whether the system should abstain from answering."""

    should_abstain: bool
    reason: str


def evaluate_abstention(
    evidence_chunks: List[str],
    top_retrieval_score: float,
    min_score: float = 0.1,
    question: Optional[str] = None,
    corpus_chunks: Optional[List[str]] = None,
    min_evidence_coverage: float = 0.40,
) -> AbstentionDecision:
    """Abstain when evidence is missing, below threshold, unsupported, or conflicting."""
    if detect_missing_evidence(evidence_chunks):
        return AbstentionDecision(should_abstain=True, reason="No evidence chunks available.")

    if top_retrieval_score < min_score:
        return AbstentionDecision(
            should_abstain=True,
            reason=f"Top retrieval score ({top_retrieval_score:.3f}) is below threshold ({min_score:.3f}).",
        )

    if question:
        coverage = compute_idf_evidence_coverage(question, evidence_chunks, corpus_chunks)
        if coverage < min_evidence_coverage:
            return AbstentionDecision(
                should_abstain=True,
                reason=(
                    f"Retrieved evidence lacks support for core question terms "
                    f"(IDF coverage {coverage:.3f} < {min_evidence_coverage:.3f})."
                ),
            )

    if detect_conflicting_evidence(evidence_chunks):
        return AbstentionDecision(
            should_abstain=True,
            reason="Conflicting evidence detected; human review or clarification required.",
        )

    return AbstentionDecision(should_abstain=False, reason="Sufficient consistent evidence.")
