# Multi-Agent Architecture

For complex tasks requiring specialized roles and explicit coordination.

## When to Use
- Distinct sub-tasks genuinely benefit from isolated prompts/contexts (e.g., Researcher + Verifier + Writer).

## When NOT to Use
- Almost all 4-hour hackathon problems—prefer Workflow or Single Agent unless coordination is essential.

## Advantages
- Separation of concerns and parallelizable subtasks.

## Limitations
- Highest latency, debugging complexity, and token usage.

## Basic Architecture Diagram
```text
[Goal] -> [Coordinator] ──► [Agent A: Research]
                        ├──► [Agent B: Verify]
                        └──► [Aggregator] -> [Final Output]
```

## Example Problem
Parallel multi-source research combined with an independent compliance reviewer agent.

## Implementation Complexity
**Very High** (Extend `ai_modules/agents/orchestrator.py` only when justified).
