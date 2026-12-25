# AI Architecture & Engineering Concepts Guide

This document explains the core AI engineering concepts, failure modes, and architectural patterns implemented in this starter kit.

---

## 1. Core LLM Concepts

### 1. LLMs and Token Prediction
Large Language Models (LLMs) generate text by predicting the **next token** (a word or sub-word unit) given all preceding tokens in a sequence. They do not "look up facts" in a database by default; they sample probable continuations learned during pre-training.

*Example:* Given `"The capital of France is"`, the model assigns high probability to `" Paris"`.

### 2. Context Windows
The **context window** is the maximum number of tokens (input prompt + retrieved evidence + conversation history + output tokens) an LLM can process in a single call. Exceeding it truncates earlier information or causes API errors.

*Rule of thumb:* Keep prompts concise and retrieve only the top-$k$ relevant chunks instead of stuffing entire documents.

### 3. Context Engineering
**Context engineering** is the discipline of assembling the exact right information (system instructions, user query, retrieved evidence, tool schemas, and state) into the context window at inference time. Better context almost always beats a more complex prompt.

### 4. Prompt Engineering
**Prompt engineering** structures instructions to guide model behavior—using clear roles, constraints, output schemas (e.g., JSON), and few-shot examples. See `ai_modules/llm/prompts.py`.

### 5. Temperature
**Temperature** controls randomness during token sampling:
- `0.0 – 0.2`: Deterministic, factual, ideal for extraction, RAG Q&A, and JSON outputs.
- `0.7 – 1.0`: Creative, diverse, useful for brainstorming.

### 6. Training vs. Fine-Tuning vs. RAG
| Approach | When to Use | Cost & Speed |
| :--- | :--- | :--- |
| **Pre-training** | Teaching a model language from scratch | Very high cost, months |
| **Fine-tuning** | Teaching a specific tone, format, or narrow task | Medium cost, hours/days |
| **RAG (Retrieval-Augmented Generation)** | Injecting up-to-date, private, or citable facts | Low cost, instant updates |

In a 4-hour hackathon, **always prefer Prompting + RAG** over fine-tuning.

---

## 2. Retrieval & Grounding

### 7. Embeddings and Vector Databases
An **embedding** converts text into a fixed-length numeric vector where semantically similar texts lie close together. A **vector database** (like FAISS) indexes these vectors for fast similarity search. See `ai_modules/rag/embeddings.py` and `vector_store.py`.

### 8. Retrieval and Ranking
Retrieval happens in two stages:
1. **Recall (Retriever):** Fetch top-$k$ candidate chunks using vector similarity.
2. **Precision (Reranker):** Re-order candidates using lexical overlap or cross-encoders so the most relevant evidence sits at the top. See `ai_modules/rag/reranker.py`.

### 9. Hallucinations and Their Three Failure Modes
A **hallucination** is confident, fluent output that is not supported by reality or provided evidence. Three common failure modes:
1. **Intrinsic contradiction:** The model contradicts facts present in the prompt/evidence.
2. **Extrinsic fabrication:** The model invents facts, citations, or numbers not in the evidence.
3. **Outdated/ungrounded recall:** The model answers from stale training weights instead of current context.

### 10. Grounding and Verification
**Grounding** anchors every claim to retrieved evidence (`[S1]`, `[S2]`). **Verification** checks whether the generated answer is actually supported by those chunks—and triggers **abstention** when evidence is missing or conflicting (`ai_modules/reliability/grounding.py`, `abstention.py`).

> **Important:** An LLM's self-reported confidence score does **not** prove correctness. Use deterministic schema checks, evidence overlap, and human verification.

---

## 3. Safety, Governance & Evaluation

### 11. Guardrails
**Guardrails** are deterministic or model-based checks before and after LLM calls—blocking prompt injection attempts, redacting exposed secrets/PII, and enforcing output schemas (`ai_modules/reliability/guardrails.py`, `validation.py`).

### 12. Human Review
For high-stakes decisions (medical, legal, financial, security), AI should **assist** rather than autonomously execute. Surface citations and abstention reasons so a human reviewer can verify quickly.

### 13. Continuous Evaluation
Evaluation measures system quality systematically rather than relying on "vibe checks." This starter kit evaluates six dimensions (`ai_modules/evaluation/evaluator.py`):
1. **Quality** (accuracy / expected coverage / proper abstention)
2. **Groundedness** (claims supported by retrieved evidence)
3. **Retrieval** (correct source chunks surfaced)
4. **Robustness** (resilience to adversarial or edge-case inputs)
5. **Operational Impact** (latency and cost budgets)
6. **Safety** (guardrail compliance)

---

## 4. Workflows & Agents

### 14. Agentic AI
An **agent** uses an LLM to decide which tools to call and in what order to achieve a goal (`ai_modules/agents/base_agent.py`). Always enforce `max_steps` and explicit stop conditions.

### 15. Multi-Agent Systems
**Multi-agent systems** split responsibilities across specialized agents (e.g., Researcher, Critic, Writer). Only use them when a single agent or deterministic workflow is demonstrably insufficient.

### 16. Orchestration
**Orchestration** coordinates planners, tool registries, memory, and stop conditions (`ai_modules/agents/orchestrator.py`).

### 17. Deterministic Workflows
A **deterministic workflow** executes predefined, ordered steps with explicit input/output contracts (`ai_modules/workflows/workflow_engine.py`). Prefer deterministic workflows whenever the execution path is known in advance.

---

## 5. Five Architecture Patterns

1. **Direct LLM:** `Input -> Prompt -> LLM -> Output` (Best for summarization, drafting, classification).
2. **RAG:** `Question -> Retrieve -> Rank -> Add Evidence -> Generate -> Reference` (Best for Q&A over private/changing documents).
3. **Workflow:** `Step 1 -> Step 2 -> Step 3` (Best for predictable multi-stage pipelines).
4. **Agent:** `Goal -> Plan -> Tool Call -> Observe -> Repeat until Stop` (Best when tool order depends on intermediate results).
5. **Multi-Agent:** `Coordinator -> Specialized Agents -> Aggregator` (Best for complex, parallelizable research or review tasks).

---

## 6. The AI Engineering Loop

Build and refine AI features using the continuous engineering loop:

```text
Generate -> Check -> Observe -> Correct
```

1. **Generate:** Produce an output from your prompt/RAG/agent pipeline.
2. **Check:** Run schema validation, grounding checks, and guardrails.
3. **Observe:** Log latency, failures, abstentions, and evaluation scores.
4. **Correct:** Refine chunking, prompts, retrieval thresholds, or workflow steps.

---

## 7. Four Architecture-Selection Questions

Before writing code in a hackathon, answer these four questions:

1. **What knowledge is required?**
   - General world knowledge → Direct LLM.
   - Private, domain-specific, or recent documents → **RAG**.
2. **Must the system take actions?**
   - Read-only text/analysis → Direct LLM or RAG.
   - Needs to query APIs, run calculations, or update DBs → **Workflow or Agent with Tools**.
3. **Is the execution path predictable?**
   - Yes (always A → B → C) → **Deterministic Workflow**.
   - No (depends on dynamic findings) → **Bounded Agent**.
4. **How will success be measured?**
   - Define concrete test cases across Quality, Groundedness, Retrieval, Robustness, Operational Impact, and Safety before demoing.
