"""AgentX POC: monolithic vs distributed (one-process-per-tool) MCP-style tools."""

from agentx.plugins import Tool, ToolRegistry, default_registry
from agentx.runtime import compare_modes, run_distributed, run_monolithic

__version__ = "0.1.0"
__all__ = [
    "Tool",
    "ToolRegistry",
    "default_registry",
    "compare_modes",
    "run_distributed",
    "run_monolithic",
    "__version__",
]
