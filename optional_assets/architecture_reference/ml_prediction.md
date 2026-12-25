# ML Prediction Architecture

For classification, forecasting, and regression using structured tabular data.

## When to Use
- You have historical numeric/categorical features and need statistical predictions (e.g., churn, demand, risk score).

## When NOT to Use
- Unstructured text reasoning or open-ended generation (use Direct LLM or RAG).

## Advantages
- Fast inference, deterministic/reproducible metrics, low runtime cost.

## Limitations
- Requires labeled training data and feature engineering; not suited for natural language explanations without an LLM layer.

## Basic Architecture Diagram
```text
[Tabular Features] -> [Preprocessing] -> [Trained ML Model] -> [Prediction + Score] -> [FastAPI]
```

## Example Problem
Predicting equipment maintenance risk from sensor metrics, optionally paired with an LLM to explain the score.

## Implementation Complexity
**Medium** (Train offline with scikit-learn, load model in a FastAPI service).
