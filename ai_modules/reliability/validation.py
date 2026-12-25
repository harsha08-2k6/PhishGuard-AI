"""Structured output validation utilities."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Type


@dataclass
class ValidationResult:
    """Outcome of validating a structured dictionary output."""

    is_valid: bool
    missing_fields: List[str] = field(default_factory=list)
    type_errors: List[str] = field(default_factory=list)


def validate_structured_output(
    data: Dict[str, Any],
    required_schema: Dict[str, Type[Any]],
) -> ValidationResult:
    """Validate that a dict contains all required keys with expected Python types."""
    if not isinstance(data, dict):
        return ValidationResult(is_valid=False, type_errors=["Output is not a dictionary."])

    missing: List[str] = []
    type_errors: List[str] = []

    for field_name, expected_type in required_schema.items():
        if field_name not in data or data[field_name] is None:
            missing.append(field_name)
        elif not isinstance(data[field_name], expected_type):
            type_errors.append(
                f"Field '{field_name}' expected {expected_type.__name__}, got {type(data[field_name]).__name__}."
            )

    return ValidationResult(
        is_valid=(not missing and not type_errors),
        missing_fields=missing,
        type_errors=type_errors,
    )
