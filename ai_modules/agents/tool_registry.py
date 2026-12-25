"""Safe tool registration and execution registry."""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass
class ToolDefinition:
    """Metadata and callable for a registered agent tool."""

    name: str
    description: str
    func: Callable[..., Any]


class ToolRegistry:
    """Registry that stores and safely invokes tools by name."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, name: str, description: str, func: Callable[..., Any]) -> None:
        if not name or not callable(func):
            raise ValueError("Tool requires a non-empty name and callable function.")
        self._tools[name] = ToolDefinition(name=name, description=description, func=func)

    def list_tools(self) -> List[Dict[str, str]]:
        return [{"name": t.name, "description": t.description} for t in self._tools.values()]

    def invoke(self, name: str, **kwargs: Any) -> Dict[str, Any]:
        """Invoke a registered tool safely and return a structured result."""
        tool = self._tools.get(name)
        if tool is None:
            return {"success": False, "tool": name, "error": f"Tool '{name}' is not registered."}
        try:
            output = tool.func(**kwargs)
            return {"success": True, "tool": name, "output": output, "error": None}
        except Exception as exc:
            return {"success": False, "tool": name, "output": None, "error": str(exc)}
