# Architecture Explanation Template

Use this template to explain your technical design clearly to judges.

## 1. System Architecture Overview
{{HIGH_LEVEL_SUMMARY}}

```text
[React + Tailwind UI]
        │  (Axios / JSON)
        ▼
[FastAPI REST API] ───────► [PostgreSQL / SQLite]
        │
        ▼
[AI Engineering Layer]
  ├── LLM Client (Provider-Independent)
  ├── RAG Pipeline (Retrieve -> Rank -> Ground -> Cite)
  └── Reliability (Validation, Guardrails, Abstention)
```

## 2. Frontend
- Built with React, Vite, Tailwind CSS, and Axios.
- Key screens: {{FRONTEND_PAGES}}

## 3. Backend
- Built with Python, FastAPI, and Pydantic schemas.
- Key endpoints: {{API_ENDPOINTS}}

## 4. Database
- SQLAlchemy ORM supporting PostgreSQL (production) and SQLite (local dev).
- Core tables: {{DATABASE_TABLES}}

## 5. AI / ML Components
- **Pattern Used:** {{ARCHITECTURE_PATTERN}}
- **Grounding & Safety:** {{RELIABILITY_CONTROLS}}

## 6. External Services
- LLM Provider: {{LLM_PROVIDER_OR_MOCK}} (configured via `.env`).

## 7. Data Flow
1. User submits {{INPUT_TYPE}} in the React UI.
2. FastAPI validates the payload and queries {{DATA_SOURCE}}.
3. AI module processes context, verifies grounding/schema, and returns {{OUTPUT_TYPE}}.
4. Result is persisted in the database and rendered with citations/status.
