# Direct LLM Architecture

For text generation, summarization, classification, and format transformation.

## When to Use
- The task requires language understanding or generation using general knowledge or text already inside the prompt.

## When NOT to Use
- You need private/up-to-date facts not in the prompt (use RAG).
- Exact deterministic math or CRUD (use Traditional Backend).

## Advantages
- Fastest to implement (10–15 minutes).
- Low latency and easy to test with `MockLLMProvider`.

## Limitations
- Cannot access external data; prone to hallucination if asked for unverified facts.

## Basic Architecture Diagram
```text
[User Input] -> [Prompt Template] -> [LLMClient] -> [Parser/Validator] -> [Response]
```

## Example Problem
Summarizing customer feedback or classifying support tickets into fixed categories.

## Implementation Complexity
**Low** (Uses `ai_modules/llm/client.py` + `prompts.py`).
