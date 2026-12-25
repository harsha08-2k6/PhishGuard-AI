# Optional Assets Guide

All modules inside `optional_assets/` are **100% independent** of the main application (`frontend/`, `backend/`, `ai_modules/`). Removing any or all folders here will **never** break the starter kit.

---

## Module Inventory

### 1. `api_templates/`
- **What it does:** Reusable React/Axios patterns (custom client, CRUD templates, multipart file upload with progress, error normalizer).
- **When to use:** When adding new frontend services beyond the built-in `demoService` and `recordsService`.
- **When unnecessary:** If the built-in `frontend/src/services/apiClient.js` and `hooks/useApi.js` already cover your needs.
- **How to integrate:** Copy the needed file into `frontend/src/services/` and adjust `RESOURCE_PATH` or endpoint URLs.
- **Dependencies:** `axios` (already installed in `frontend/package.json`).
- **How to test:** Import into a React page or Vitest spec and run `npm test` in `frontend/`.
- **How to remove safely:** Delete `optional_assets/api_templates/` (no references exist in `frontend/`).

### 2. `database_templates/`
- **What it does:** PostgreSQL SQL templates for tables, 1:1 / 1:N / M:N relationships, CRUD/JOIN/GROUP BY queries, and fictional seed data.
- **When to use:** When designing a PostgreSQL schema manually or migrating from SQLite to PostgreSQL.
- **When unnecessary:** If SQLAlchemy `Base.metadata.create_all()` in `backend/app/database/session.py` is sufficient.
- **How to integrate:** Adapt table names and execute via `psql -U postgres -d hackathon_db -f ...`.
- **Dependencies:** PostgreSQL (`psql`).
- **How to test:** Run against a local PostgreSQL instance and verify `\dt` and `SELECT` queries.
- **How to remove safely:** Delete `optional_assets/database_templates/`.

### 3. `prompt_library/`
- **What it does:** 8 structured prompt templates (analysis, classification, summarization, extraction, validation, RAG, JSON output, abstention) with examples and failure modes.
- **When to use:** Whenever you need a tested prompt structure for a new domain task.
- **When unnecessary:** If your problem doesn't use an LLM.
- **How to integrate:** Copy the prompt text into `ai_modules/llm/prompts.py` and replace `{{PLACEHOLDERS}}`.
- **Dependencies:** None (plain `.txt` files).
- **How to test:** Pass rendered prompts to `LLMClient.generate()` or `pytest`.
- **How to remove safely:** Delete `optional_assets/prompt_library/`.

### 4. `rag_test_data/`
- **What it does:** 3 fictional documents, 10 test questions, expected answers, and a standalone runner (`run_rag_tests.py`).
- **When to use:** To benchmark RAG retrieval, grounding, conflict detection, and abstention before building domain data.
- **When unnecessary:** If your hackathon solution does not use RAG.
- **How to integrate:** Swap `documents/*.txt`, `questions.json`, and `expected_answers.json` with your domain test set.
- **Dependencies:** Uses `ai_modules.rag` and `ai_modules.reliability` (works with built-in fallbacks; no paid API key required).
- **How to test (Windows 11):**
  ```bat
  backend\venv\Scripts\python.exe optional_assets\rag_test_data\run_rag_tests.py
  ```
- **How to remove safely:** Delete `optional_assets/rag_test_data/`.

### 5. `presentation_template/`
- **What it does:** Markdown templates for a 10-slide outline, problem analysis, architecture explanation, and 3–5 minute live demo script.
- **When to use:** During the final 45 minutes of the hackathon when preparing your pitch.
- **When unnecessary:** During early coding.
- **How to integrate:** Copy and fill in `{{PLACEHOLDERS}}` for your team's submission.
- **Dependencies:** None.
- **How to test:** Review rendered Markdown in VS Code or GitHub.
- **How to remove safely:** Delete `optional_assets/presentation_template/`.

### 6. `architecture_reference/`
- **What it does:** Decision guide and reference cards for 7 architectures (Traditional Backend, Direct LLM, RAG, Workflow, Agent, Multi-Agent, ML Prediction).
- **When to use:** During the first 15 minutes after the problem statement is announced.
- **When unnecessary:** Once your architecture is chosen.
- **How to integrate:** Reference document only; no code imports needed.
- **Dependencies:** None.
- **How to test:** N/A (documentation).
- **How to remove safely:** Delete `optional_assets/architecture_reference/`.
