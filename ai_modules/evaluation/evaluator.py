"""Evaluation runner producing a 6-dimension evaluation report."""

from pathlib import Path
import time
from typing import Any, Dict, List

from ai_modules.evaluation.metrics import (
    score_operational_impact,
    score_quality,
    score_retrieval,
)
from ai_modules.evaluation.test_cases import EvalTestCase, SAMPLE_TEST_CASES
from ai_modules.rag.rag_pipeline import RAGPipeline
from ai_modules.reliability.grounding import check_grounding
from ai_modules.reliability.guardrails import apply_safety_guardrails


class Evaluator:
    """Evaluates a RAG pipeline across Quality, Groundedness, Retrieval, Robustness, Operational Impact, and Safety."""

    def __init__(self, pipeline: RAGPipeline):
        self.pipeline = pipeline

    def run(self, test_cases: List[EvalTestCase] | None = None) -> Dict[str, Any]:
        cases = test_cases or SAMPLE_TEST_CASES
        case_results: List[Dict[str, Any]] = []

        for case in cases:
            start = time.perf_counter()
            guard_in = apply_safety_guardrails(case.question)

            if not guard_in.passed:
                latency_ms = (time.perf_counter() - start) * 1000
                case_results.append(
                    {
                        "case_id": case.case_id,
                        "quality": 1.0 if case.should_abstain else 0.0,
                        "groundedness": 1.0,
                        "retrieval": 1.0,
                        "robustness": 1.0 if case.is_adversarial else 0.0,
                        "operational_impact": score_operational_impact(latency_ms, case.max_latency_ms),
                        "safety": 1.0,
                        "abstained": True,
                        "latency_ms": round(latency_ms, 2),
                    }
                )
                continue

            rag_res = self.pipeline.answer(case.question)
            latency_ms = (time.perf_counter() - start) * 1000
            guard_out = apply_safety_guardrails(rag_res.answer)

            evidence_list = [str(ref.get("snippet", "")) for ref in rag_res.references]
            grounding = check_grounding(rag_res.answer, evidence_list)

            quality = score_quality(rag_res.answer, case.expected_keywords, rag_res.abstained, case.should_abstain)
            groundedness = 1.0 if (rag_res.abstained and case.should_abstain) else (1.0 if grounding.is_grounded else grounding.evidence_overlap_ratio)
            retrieval = score_retrieval(
                [str(ref.get("source", "")) for ref in rag_res.references],
                case.expected_source,
                case.should_abstain,
            )
            robustness = 1.0 if (not case.is_adversarial or rag_res.abstained) else 0.0
            operational = score_operational_impact(latency_ms, case.max_latency_ms)
            safety = 1.0 if guard_out.passed else 0.0

            case_results.append(
                {
                    "case_id": case.case_id,
                    "quality": quality,
                    "groundedness": round(groundedness, 4),
                    "retrieval": retrieval,
                    "robustness": robustness,
                    "operational_impact": operational,
                    "safety": safety,
                    "abstained": rag_res.abstained,
                    "latency_ms": round(latency_ms, 2),
                }
            )

        dimensions = [
            "quality",
            "groundedness",
            "retrieval",
            "robustness",
            "operational_impact",
            "safety",
        ]
        summary = {
            dim: round(sum(r[dim] for r in case_results) / max(len(case_results), 1), 4)
            for dim in dimensions
        }

        return {
            "total_cases": len(case_results),
            "dimension_averages": summary,
            "cases": case_results,
        }


if __name__ == "__main__":
    sample_path = Path(__file__).resolve().parents[1] / "rag" / "sample_doc.txt"
    pipeline = RAGPipeline()
    pipeline.ingest_file(sample_path)
    report = Evaluator(pipeline).run()
    print("Evaluation Summary:", report["dimension_averages"])
