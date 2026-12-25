"""Deterministic workflow engine with ordered steps, validation, and execution logs."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class WorkflowStep:
    """Single deterministic step in a workflow pipeline."""

    name: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    required_keys: List[str] = field(default_factory=list)


@dataclass
class StepLog:
    """Execution record for a single workflow step."""

    step_name: str
    status: str  # success | failed | skipped
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class WorkflowResult:
    """Final result of running a workflow."""

    success: bool
    context: Dict[str, Any]
    logs: List[StepLog] = field(default_factory=list)
    failed_step: Optional[str] = None


class WorkflowEngine:
    """Executes ordered steps, passing shared context and validating inputs."""

    def __init__(self, steps: Optional[List[WorkflowStep]] = None):
        self.steps: List[WorkflowStep] = steps or []

    def add_step(self, step: WorkflowStep) -> None:
        self.steps.append(step)

    def run(self, initial_input: Optional[Dict[str, Any]] = None) -> WorkflowResult:
        context: Dict[str, Any] = dict(initial_input or {})
        logs: List[StepLog] = []

        for step in self.steps:
            # Validate required input keys before executing step
            missing = [k for k in step.required_keys if k not in context]
            if missing:
                err = f"Missing required context keys: {missing}"
                logs.append(StepLog(step_name=step.name, status="failed", error=err))
                return WorkflowResult(
                    success=False,
                    context=context,
                    logs=logs,
                    failed_step=step.name,
                )

            try:
                step_output = step.handler(context)
                if not isinstance(step_output, dict):
                    raise TypeError(f"Step '{step.name}' must return a dict.")
                context.update(step_output)
                logs.append(StepLog(step_name=step.name, status="success", output=step_output))
            except Exception as exc:
                logs.append(StepLog(step_name=step.name, status="failed", error=str(exc)))
                return WorkflowResult(
                    success=False,
                    context=context,
                    logs=logs,
                    failed_step=step.name,
                )

        return WorkflowResult(success=True, context=context, logs=logs)
