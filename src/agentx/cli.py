"""CLI: run the same 3 tools as monolithic vs one-process-per-tool and print latency/success."""

from __future__ import annotations

import argparse
import json
import sys

from agentx.runtime import DEFAULT_PIPELINE, DEFAULT_TASK, compare_modes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentx",
        description=(
            "Compare AgentX tool hosting: in-process monolithic vs one subprocess per tool "
            "(paper leftover: distributed MCP vs monolithic)."
        ),
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    cmp = sub.add_parser("compare", help="Run both modes on a tiny local task (no paid API)")
    cmp.add_argument("--task", default=DEFAULT_TASK)
    cmp.add_argument("--json", action="store_true", help="Print machine-readable report")
    args = parser.parse_args(argv)

    if args.cmd == "compare":
        results = compare_modes(task=args.task, pipeline=DEFAULT_PIPELINE)
        if args.json:
            print(json.dumps({k: v.to_dict() for k, v in results.items()}, indent=2))
        else:
            print("AgentX tool-hosting comparison (same tools, same task)")
            print(f"  task: {args.task!r}")
            print(f"  tools: {list(DEFAULT_PIPELINE)}")
            for name, r in results.items():
                print(f"\n[{name}]")
                print(f"  success: {r.success}")
                print(f"  e2e latency_s: {r.latency_s:.6f}")
                if r.error:
                    print(f"  error: {r.error}")
                for c in r.calls:
                    print(
                        f"  - {c.tool}: latency_s={c.latency_s:.6f} success={c.success}"
                    )
        return 0 if all(r.success for r in results.values()) else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
