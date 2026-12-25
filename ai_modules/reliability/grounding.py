"""Grounding verification, missing evidence detection, and conflict detection."""

from dataclasses import dataclass, field
import re
from typing import List, Set


@dataclass
class GroundingCheckResult:
    """Result of checking whether an answer is supported by evidence."""

    is_grounded: bool
    evidence_overlap_ratio: float
    missing_evidence: bool
    conflicting_evidence: bool
    notes: List[str] = field(default_factory=list)


def _content_tokens(text: str) -> Set[str]:
    stopwords = {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "can", "will", "into", "about", "only",
    }
    tokens = set(re.findall(r"[a-z0-9]{3,}", text.lower()))
    return tokens - stopwords


def detect_missing_evidence(evidence_chunks: List[str]) -> bool:
    """Return True if no usable evidence chunks were retrieved."""
    return not any(chunk.strip() for chunk in evidence_chunks)


def detect_conflicting_evidence(evidence_chunks: List[str]) -> bool:
    """Detect simple factual conflicts (e.g. opposing polarity or mismatched numbers)."""
    if len(evidence_chunks) < 2:
        return False

    has_positive = any(re.search(r"\b(is supported|enabled|allowed|true|yes)\b", c, re.I) for c in evidence_chunks)
    has_negative = any(re.search(r"\b(not supported|disabled|prohibited|false|no)\b", c, re.I) for c in evidence_chunks)
    return has_positive and has_negative


def check_grounding(
    answer: str,
    evidence_chunks: List[str],
    min_overlap_ratio: float = 0.25,
) -> GroundingCheckResult:
    """
    Verify answer support against retrieved evidence using token-level overlap.
    Note: Overlap heuristics and model scores do not prove semantic truth; use human review for high-stakes outputs.
    """
    notes: List[str] = []
    missing = detect_missing_evidence(evidence_chunks)
    if missing:
        notes.append("No evidence chunks provided.")
        return GroundingCheckResult(
            is_grounded=False,
            evidence_overlap_ratio=0.0,
            missing_evidence=True,
            conflicting_evidence=False,
            notes=notes,
        )

    conflicting = detect_conflicting_evidence(evidence_chunks)
    if conflicting:
        notes.append("Potentially conflicting statements detected across evidence chunks.")

    answer_tokens = _content_tokens(answer)
    evidence_tokens = _content_tokens(" ".join(evidence_chunks))

    if not answer_tokens:
        return GroundingCheckResult(
            is_grounded=False,
            evidence_overlap_ratio=0.0,
            missing_evidence=False,
            conflicting_evidence=conflicting,
            notes=notes + ["Answer contains no verifiable content tokens."],
        )

    overlap = len(answer_tokens & evidence_tokens) / len(answer_tokens)
    is_grounded = overlap >= min_overlap_ratio and not conflicting
    if not is_grounded and overlap < min_overlap_ratio:
        notes.append(f"Low evidence overlap ({overlap:.2f} < {min_overlap_ratio:.2f}).")

    return GroundingCheckResult(
        is_grounded=is_grounded,
        evidence_overlap_ratio=round(overlap, 4),
        missing_evidence=False,
        conflicting_evidence=conflicting,
        notes=notes,
    )
