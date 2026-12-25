# RAG Testing Dataset (Optional)

Fictional dataset for benchmarking retrieval, grounding, conflict handling, and abstention.

## Contents
- `documents/sample_document_1.txt` — Fictional platform compute tiers, regions, backups.
- `documents/sample_document_2.txt` — Fictional support SLAs, TLS, API key expiry, 15 MB upload limit.
- `documents/sample_document_3.txt` — Fictional Q4 addendum, audit logs, 50 MB conflicting beta limit.
- `questions.json` — 10 test questions (single-doc, multi-doc, conflicting, insufficient evidence).
- `expected_answers.json` — Expected answers, source references, and flags.
- `run_rag_tests.py` — Standalone test runner.

## How to Run (Windows 11)
From `tcs-hackathon-starter/`:
```bat
backend\venv\Scripts\python.exe optional_assets\rag_test_data\run_rag_tests.py
```
*(All documents are 100% fictional and created solely for RAG testing.)*
