# 4-Hour AI Hackathon Playbook

Use this checklist when the problem statement is announced so you can go from zero to a working, evaluated demo within 4 hours.

## Hour 0:00 – 0:30 | Clarify & Architect
1. Answer the **4 architecture-selection questions** in `docs/AI_ARCHITECTURE.md`:
   - What knowledge is required? (Prompt vs. RAG)
   - Must the system take actions? (Tools/Workflow)
   - Is the execution path predictable? (Workflow vs. Agent)
   - How will success be measured? (6 evaluation dimensions)
2. Verify the starter kit runs locally (`scripts\run.bat`).

## Hour 0:30 – 1:30 | Data Model & Backend API
1. Rename or extend `backend/app/models/record.py` and `schemas/record.py` for your domain entities.
2. Add domain routes in `backend/app/api/routes/` and register them in `main.py`.
3. Test endpoints via Swagger (`/docs`) or `pytest`.

## Hour 1:30 – 2:45 | AI Pipeline & Reliability
1. Configure `LLM_PROVIDER` and `LLM_API_KEY` in `.env` (or keep `mock` while wiring).
2. Customize prompts in `ai_modules/llm/prompts.py`.
3. If using documents/PDFs, wire `RAGPipeline` (`ai_modules/rag/rag_pipeline.py`) into a backend service.
4. Add `check_grounding()`, `validate_structured_output()`, and `apply_safety_guardrails()` to your AI service.

## Hour 2:45 – 3:30 | Frontend Integration
1. Duplicate `DemoPage.jsx` or `RecordsPage.jsx` for your problem-specific UI.
2. Reuse `TextInput`, `SelectDropdown`, `FileUpload`, `DataTable`, `Card`, `ResultsDisplay`, and `ErrorMessage`.
3. Connect via `src/services/` using `apiClient`.

## Hour 3:30 – 4:00 | Evaluate & Polish
1. Update `ai_modules/evaluation/test_cases.py` with 4–6 domain test cases.
2. Run `python -m ai_modules.evaluation.evaluator` to generate your 6-dimension report.
3. Run `pytest` and `npm test` to confirm everything passes before demoing.
