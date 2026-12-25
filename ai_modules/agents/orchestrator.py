"""Simple orchestrator with a runnable tool-registration example."""

import ast
import operator
from typing import Dict

from ai_modules.agents.base_agent import AgentResult, BaseAgent
from ai_modules.agents.tool_registry import ToolRegistry

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def safe_calculator(expression: str) -> float:
    """Safely evaluate simple arithmetic expressions without eval()."""
    node = ast.parse(expression, mode="eval").body

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_eval(n.left), _eval(n.right))
        raise ValueError(f"Unsupported expression: {expression}")

    return _eval(node)


class Orchestrator:
    """Coordinates agent execution and tool wiring."""

    def __init__(self, agent: BaseAgent):
        self.agent = agent

    def execute(self, goal: str) -> AgentResult:
        return self.agent.run(goal)


def build_demo_orchestrator() -> Orchestrator:
    """Create a ready-to-use orchestrator with safe sample tools registered."""
    registry = ToolRegistry()
    registry.register(
        name="calculator",
        description="Safely evaluate basic arithmetic expressions (e.g. '2 + 2').",
        func=safe_calculator,
    )
    registry.register(
        name="keyword_lookup",
        description="Return a sample knowledge snippet for a query.",
        func=lambda query: f"Lookup result for '{query}': Starter kit supports RAG, FastAPI, and React.",
    )
    agent = BaseAgent(name="HackathonAgent", tool_registry=registry, max_steps=4)
    return Orchestrator(agent)


if __name__ == "__main__":
    orchestrator = build_demo_orchestrator()
    res: AgentResult = orchestrator.execute("Calculate 2 + 2")
    print(f"Stopped: {res.stopped_reason} | Steps: {res.steps_executed}")
    print(res.final_output)
