# agentx

Installable Python starter for **AgentX** tool hosting: the same 2–3 local tools run as **(a)** one in-process / monolithic host and **(b)** one OS process per tool (distributed).

## Paper

Tokal et al., *AgentX: Towards Orchestrating Robust Agentic Workflow Patterns with FaaS-hosted MCP Services*, [arXiv:2509.07595](https://arxiv.org/abs/2509.07595).

The paper proposes two FaaS MCP layouts (Fig. 2): a **monolithic** function that fuses MCP servers, and a **distributed** function per MCP server. Quote of the exact leftover this package implements:

> “In this article, we evaluate the distributed MCP deployment model and **leave the experimental comparison with a monolithic approach as future work**.” (§4)

This repo is a **local, no-cloud, no-paid-API** analogue of that leftover: measure latency and success of the *same* tools under both hosting models.

## Tools (plugin API)

Tools implement `agentx.plugins.Tool` (`name`, `description`, `invoke(payload) -> dict`) and can be registered on a `ToolRegistry` or advertised as `[project.entry-points."agentx.tools"]`.

Built-ins (no network):

| name | role |
| --- | --- |
| `echo` | return text |
| `wordcount` | token count |
| `reverse` | reverse text |

Tiny task: `"hello world from agentx"` through `echo` → `wordcount` → `reverse`. Success = reverse equals the original reversed and word count is 4.

## Install and run

```bash
cd /workspace/pocs/agentx
python -m pip install -e ".[dev]"
agentx compare
# or
python -m agentx.cli compare --json
pytest
```

Workers are subprocesses (`python -m agentx.worker --tool <name>`) and are sent `quit` then `wait`/`kill` so none are left behind.

## License

MIT
