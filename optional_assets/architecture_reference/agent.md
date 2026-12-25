# Single-Agent Architecture

For tasks where actions depend dynamically on intermediate observations.

## When to Use
- The system must decide which tool to call next based on what previous tools returned.

## When NOT to Use
- The step sequence is fixed (use Workflow instead).

## Advantages
- Flexible problem solving across multiple registered tools.

## Limitations
- Higher latency, non-deterministic paths; requires `max_steps` and stop conditions.

## Basic Architecture Diagram
```text
[Goal] -> [Planner] -> [Tool Registry] -> [Observe] -> (Loop <= max_steps) -> [Final Output]
```

## Example Problem
An assistant that chooses between running a calculation, querying a database, or searching docs depending on the user's request.

## Implementation Complexity
**High** (Uses `ai_modules/agents/base_agent.py` + `tool_registry.py`).
