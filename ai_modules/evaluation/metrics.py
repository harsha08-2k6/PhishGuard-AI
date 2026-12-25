"""Metric calculations for the six AI evaluation dimensions."""

from typing import List


def score_quality(answer: str, expected_keywords: List[str], abstained: bool, should_abstain: bool) -> float:
    """Quality: checks expected abstention behavior or keyword coverage."""
    if should_abstain:
        return 1.0 if abstained else 0.0
    if not expected_keywords:
        return 1.0 if answer.strip() else 0.0
    lowered = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lowered)
    return round(hits / len(expected_keywords), 4)


def score_retrieval(retrieved_sources: List[str], expected_source: str, should_abstain: bool) -> float:
    """Retrieval: checks whether the expected source document was retrieved."""
    if should_abstain or not expected_source:
        return 1.0
    return 1.0 if expected_source in retrieved_sources else 0.0


def score_operational_impact(latency_ms: float, max_latency_ms: float) -> float:
    """Operational impact: 1.0 if within latency budget, scaled down otherwise."""
    if latency_ms <= max_latency_ms:
        return 1.0
    return round(max(0.0, max_latency_ms / max(latency_ms, 1.0)), 4)
