# Deterministic Workflow Architecture

For predictable, predefined multi-step pipelines.

## When to Use
- You know the exact sequence of steps in advance (e.g., Extract → Validate → Analyze → Save).

## When NOT to Use
- The next step cannot be known until runtime observations are inspected.

## Advantages
- Predictable, debuggable, and easy to log step-by-step.
- Avoids agent infinite loops and wasted tokens.

## Limitations
- Rigid; new branches require code updates.

## Basic Architecture Diagram
```text
[Input] -> [Step 1: Validate] -> [Step 2: Enrich/RAG] -> [Step 3: Format] -> [Output + Logs]
```

## Example Problem
Processing an uploaded report through extraction, schema validation, and database storage.

## Implementation Complexity
**Medium** (Uses `ai_modules/workflows/workflow_engine.py`).
