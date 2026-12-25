# Architecture Decision Guide

> **Golden Rule:** Choose the **simplest architecture** that reliably solves the actual problem. Do not build an agent or multi-agent system when a Traditional Backend, Direct LLM, or Deterministic Workflow is enough.

## Quick Selection Matrix

| Architecture | Best For | Predictable Path? | Complexity |
| :--- | :--- | :--- | :--- |
| **Traditional Backend** | CRUD, rules, math, auth, DB queries | Yes | Low |
| **Direct LLM** | Summarization, rewriting, classification | Yes | Low |
| **ML Prediction** | Tabular forecasting, scoring, anomaly detection | Yes | Medium |
| **RAG** | Q&A over private/updated documents with citations | Yes | Medium |
| **Workflow** | Fixed multi-step pipelines (Step A → B → C) | Yes | Medium |
| **Agent** | Dynamic tool selection based on observations | No | High |
| **Multi-Agent** | Specialized roles with coordinator handoffs | No | Very High |

## Decision Flow
1. **Can deterministic code/SQL solve it?** → Use **Traditional Backend** (no AI needed).
2. **Is it pure text transformation/classification?** → Use **Direct LLM**.
3. **Is it numeric forecasting on structured tabular data?** → Use **ML Prediction**.
4. **Does the LLM need private or recent documents?** → Use **RAG**.
5. **Are there multiple predictable steps?** → Use **Workflow**.
6. **Must the system choose tools dynamically?** → Use a bounded **Agent** (and only **Multi-Agent** if a single agent demonstrably hits role/context limits).

## Hybrid Architecture Examples
- **Traditional Backend + Direct LLM:** FastAPI CRUD + LLM auto-tagging on ticket creation.
- **Workflow + RAG + Guardrails:** `Upload PDF -> Extract & Index -> Retrieve & Rank -> Generate -> Grounding Check -> Save to DB`.
- **ML Prediction + Direct LLM:** Scikit-learn/XGBoost churn score + LLM-generated plain-English explanation for the user.
