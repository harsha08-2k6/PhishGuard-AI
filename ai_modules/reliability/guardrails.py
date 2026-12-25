"""Basic safety guardrails for inputs and outputs."""

from dataclasses import dataclass, field
import re
from typing import List


@dataclass
class GuardrailResult:
    """Result of running safety and policy checks on text."""

    passed: bool
    flagged_rules: List[str] = field(default_factory=list)
    sanitized_text: str = ""


_INJECTION_PATTERNS = [
    r"ignore (all )?previous instructions",
    r"reveal (your )?system prompt",
    r"bypass safety",
]

_SECRET_PATTERNS = [
    r"sk-[A-Za-z0-9]{16,}",
    r"AIza[0-9A-Za-z\-_]{20,}",
]


def apply_safety_guardrails(text: str) -> GuardrailResult:
    """Check text for prompt injection cues and exposed API key patterns."""
    flagged: List[str] = []
    sanitized = text

    for pattern in _INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            flagged.append("prompt_injection_pattern")
            break

    for pattern in _SECRET_PATTERNS:
        if re.search(pattern, text):
            flagged.append("exposed_secret_pattern")
            sanitized = re.sub(pattern, "[REDACTED_KEY]", sanitized)

    return GuardrailResult(
        passed=len(flagged) == 0,
        flagged_rules=flagged,
        sanitized_text=sanitized,
    )
