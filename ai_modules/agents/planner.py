"""Task planning utilities for breaking goals into ordered steps."""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class PlanStep:
    """Represents a single planned action."""

    step_number: int
    action: str
    tool_name: str = ""
    tool_args: Dict[str, Any] = field(default_factory=dict)


class Planner:
    """Creates a bounded, ordered plan for a user goal."""

    def create_plan(self, goal: str, available_tools: List[str]) -> List[PlanStep]:
        """Generate a simple deterministic plan; extend with LLM planning as needed."""
        steps: List[PlanStep] = []
        lowered = goal.lower()

        if "calculate" in lowered or "sum" in lowered or "count" in lowered:
            if "calculator" in available_tools:
                steps.append(
                    PlanStep(
                        step_number=1,
                        action="Run calculation tool",
                        tool_name="calculator",
                        tool_args={"expression": "2 + 2"},
                    )
                )

        if "search" in lowered or "lookup" in lowered or "find" in lowered:
            if "keyword_lookup" in available_tools:
                steps.append(
                    PlanStep(
                        step_number=len(steps) + 1,
                        action="Lookup relevant knowledge",
                        tool_name="keyword_lookup",
                        tool_args={"query": goal},
                    )
                )

        if not steps:
            steps.append(
                PlanStep(
                    step_number=1,
                    action=f"Synthesize direct response for: {goal}",
                    tool_name="",
                )
            )
        return steps
