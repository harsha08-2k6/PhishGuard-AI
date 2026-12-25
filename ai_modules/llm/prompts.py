"""Reusable system and user prompt templates."""

from typing import Dict

SYSTEM_PROMPTS: Dict[str, str] = {
    "default": "You are a helpful, accurate AI assistant. Be concise and factual.",
    "rag_grounded": (
        "You are a grounded assistant. Answer ONLY using the provided evidence. "
        "Cite source IDs like [S1], [S2]. If the evidence is insufficient, explicitly abstain."
    ),
    "structured_json": (
        "You are a structured data extractor. Respond ONLY with valid JSON matching the requested schema."
    ),
    "planner": (
        "You are a task planner. Break the goal into clear, ordered, minimal steps."
    ),
}

USER_PROMPTS: Dict[str, str] = {
    "rag_qa": (
        "Evidence:\n{evidence}\n\n"
        "Question: {question}\n\n"
        "Instructions: Answer using only the evidence above and include source references."
    ),
    "summarize": "Summarize the following text in {max_bullets} bullet points:\n\n{text}",
    "classify": "Classify the following input into one of [{labels}]:\n\n{text}",
}


def render_prompt(template_name: str, **kwargs: object) -> str:
    """Render a named user prompt template with provided variables."""
    template = USER_PROMPTS.get(template_name)
    if template is None:
        raise KeyError(f"Unknown prompt template: '{template_name}'")
    return template.format(**kwargs)
