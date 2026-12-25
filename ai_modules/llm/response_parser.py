"""Utilities for parsing and cleaning LLM outputs into structured data."""

import json
import re
from typing import Any, Dict, List, Optional


def extract_json_block(text: str) -> str:
    """Extract JSON from markdown code fences or raw text."""
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()

    brace_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if brace_match:
        return brace_match.group(1).strip()
    return text.strip()


def parse_structured_response(
    text: str, default: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Parse an LLM string into a dict, returning a safe fallback if invalid."""
    fallback = default if default is not None else {"raw_text": text, "parse_error": True}
    cleaned = extract_json_block(text)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        return {"items": parsed}
    except (json.JSONDecodeError, TypeError):
        return fallback


def safe_parse_list(text: str) -> List[str]:
    """Parse a bulleted or newline-separated LLM response into a clean list."""
    lines = []
    for line in text.splitlines():
        cleaned = re.sub(r"^[\-\*\d\.\)\s]+", "", line).strip()
        if cleaned:
            lines.append(cleaned)
    return lines
