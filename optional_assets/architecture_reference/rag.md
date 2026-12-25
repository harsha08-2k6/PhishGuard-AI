# Retrieval-Augmented Generation (RAG) Architecture

For answering questions using external documents or domain knowledge with citations.

## When to Use
- Answers must be grounded in PDFs, policies, manuals, or changing knowledge bases.

## When NOT to Use
- All needed text fits cleanly in a single small prompt.
- Purely numerical/relational queries (use SQL).

## Advantages
- Grounds responses in verifiable evidence (`[S1]`, `[S2]`).
- Supports abstention when evidence is missing.

## Limitations
- Retrieval quality depends on chunking and embedding/ranking tuning.

## Basic Architecture Diagram
```text
[Question] -> [Embed] -> [Vector Search] -> [Rerank] -> [Add Evidence] -> [LLM] -> [Answer + Citations]
```

## Example Problem
Answering employee policy questions from uploaded company handbooks.

## Implementation Complexity
**Medium** (Uses `ai_modules/rag/rag_pipeline.py`).
