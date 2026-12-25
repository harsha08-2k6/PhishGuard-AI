# AI Prompt Library (Optional)

Copy-pasteable prompt templates for common hackathon tasks.

## Templates Included
1. `analysis_prompt.txt` — General structured analysis.
2. `classification_prompt.txt` — Fixed-label text classification.
3. `summarization_prompt.txt` — Bounded bullet summarization.
4. `extraction_prompt.txt` — Entity/field extraction with `null` handling.
5. `validation_prompt.txt` — Candidate output verification against evidence.
6. `rag_prompt.txt` — Evidence-grounded Q&A with citations.
7. `structured_output_prompt.txt` — Strict JSON generation.
8. `abstention_prompt.txt` — Missing or conflicting evidence handling.

## How to Use
Replace `{{PLACEHOLDERS}}` in Python or JavaScript before sending to `LLMClient.generate()` in `ai_modules/llm/client.py`.
