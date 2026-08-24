"""Plugin API for AgentX tools (MCP-server analogue)."""

from __future__ import annotations

import importlib.metadata
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class Tool(Protocol):
    """A named, invocable tool. Implementations must be importable and picklable."""

    name: str
    description: str

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Run the tool. Must return a JSON-serializable dict."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    impl: Tool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not getattr(tool, "name", None):
            raise ValueError("tool must have a non-empty name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise KeyError(f"unknown tool {name!r}; have {sorted(self._tools)}") from exc

    def names(self) -> list[str]:
        return list(self._tools.keys())

    def specs(self) -> list[ToolSpec]:
        return [ToolSpec(t.name, t.description, t) for t in self._tools.values()]

    def load_entry_points(self, group: str = "agentx.tools") -> int:
        """Load tools advertised via importlib.metadata entry points."""
        loaded = 0
        try:
            eps = importlib.metadata.entry_points(group=group)
        except TypeError:  # pragma: no cover - py3.9-style
            eps = importlib.metadata.entry_points().get(group, [])
        for ep in eps:
            cls = ep.load()
            self.register(cls() if callable(cls) else cls)
            loaded += 1
        return loaded


def default_registry() -> ToolRegistry:
    from agentx.tools import builtin_tools

    reg = ToolRegistry()
    for tool in builtin_tools():
        reg.register(tool)
    return reg
