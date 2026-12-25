"""Reusable backend utility functions."""

import json
from typing import Any, Dict, Optional


def safe_json_loads(raw: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Safely parse a JSON string, returning a default dict on failure."""
    fallback = default if default is not None else {}
    if not raw:
        return fallback
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else fallback
    except (json.JSONDecodeError, TypeError):
        return fallback
