"""Base agent with execution limits, stop conditions, and trace logging."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ai_modules.agents.planner import PlanStep, Planner
from ai_modules.agents.tool_registry import ToolRegistry
from ai_modules.llm.client import LLMClient


@dataclass
class AgentResult:
    """Result of an agent execution loop."""

    goal: str
    final_output: str
    steps_executed: int
    stopped_reason: str
    trace: List[Dict[str, Any]] = field(default_factory=list)


class BaseAgent:
    """Bounded single-agent executor with safe tool invocation."""

    def __init__(
        self,
        name: str = "StarterAgent",
        tool_registry: Optional[ToolRegistry] = None,
        planner: Optional[Planner] = None,
        llm_client: Optional[LLMClient] = None,
        max_steps: int = 5,
    ):
        self.name = name
        self.tool_registry = tool_registry or ToolRegistry()
        self.planner = planner or Planner()
        self.llm_client = llm_client or LLMClient()
        self.max_steps = max_steps

    def run(self, goal: str) -> AgentResult:
        """Plan and execute steps up to max_steps or until a stop condition is met."""
        available = [t["name"] for t in self.tool_registry.list_tools()]
        plan: List[PlanStep] = self.planner.create_plan(goal, available)

        trace: List[Dict[str, Any]] = []
        observations: List[str] = []
        steps_executed = 0
        stopped_reason = "completed"

        for step in plan:
            if steps_executed >= self.max_steps:
                stopped_reason = "max_steps_reached"
                break

            steps_executed += 1
            if step.tool_name:
                tool_res = self.tool_registry.invoke(step.tool_name, **step.tool_args)
                trace.append({"step": step.step_number, "action": step.action, "result": tool_res})
                if not tool_res["success"]:
                    stopped_reason = f"tool_error:{tool_res['error']}"
                    break
                observations.append(f"{step.tool_name}: {tool_res['output']}")
            else:
                llm_res = self.llm_client.generate(prompt=goal)
                trace.append({"step": step.step_number, "action": step.action, "result": llm_res.text})
                observations.append(llm_res.text)

        final_output = "\n".join(observations) if observations else "No output produced."
        return AgentResult(
            goal=goal,
            final_output=final_output,
            steps_executed=steps_executed,
            stopped_reason=stopped_reason,
            trace=trace,
        )
