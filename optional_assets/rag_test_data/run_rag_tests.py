"""Standalone RAG test runner for optional_assets/rag_test_data."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_modules.rag.rag_pipeline import RAGPipeline
from ai_modules.reliability.grounding import check_grounding


def run_rag_dataset_tests() -> int:
    base_dir = Path(__file__).resolve().parent
    docs_dir = base_dir / "documents"
    questions = json.loads((base_dir / "questions.json").read_text(encoding="utf-8"))
    expected = json.loads((base_dir / "expected_answers.json").read_text(encoding="utf-8"))

    # Use a threshold that separates relevant matches from unrelated queries
    pipeline = RAGPipeline(min_score_threshold=0.25)
    total_chunks = 0
    for doc_path in sorted(docs_dir.glob("*.txt")):
        total_chunks += pipeline.ingest_file(doc_path)

    print(f"Indexed {total_chunks} chunks from {len(list(docs_dir.glob('*.txt')))} fictional documents.\n")

    passed = 0
    for q in questions:
        qid = q["id"]
        exp = expected[qid]
        result = pipeline.answer(q["question"], retrieve_k=5, final_k=3)
        retrieved_sources = [ref["source"] for ref in result.references]
        evidence_snippets = [ref["snippet"] for ref in result.references]

        if exp["should_abstain"]:
            ok = result.abstained
            detail = f"abstained={result.abstained} (expected True) | reason={result.abstention_reason}"
        else:
            source_hit = any(src in retrieved_sources for src in exp["expected_sources"])
            grounding = check_grounding(result.answer, evidence_snippets, min_overlap_ratio=0.15)
            ok = (not result.abstained) and source_hit and grounding.is_grounded
            detail = (
                f"source_hit={source_hit} | grounded={grounding.is_grounded} "
                f"| sources={retrieved_sources}"
            )

        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"[{status}] {qid} ({q['category']}): {detail}")

    print(f"\nSummary: {passed}/{len(questions)} checks passed.")
    return 0 if passed == len(questions) else 1


if __name__ == "__main__":
    raise SystemExit(run_rag_dataset_tests())
