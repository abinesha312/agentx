"""One-tool subprocess worker. JSON lines on stdin/stdout. Exit on EOF or {\"op\":\"quit\"}."""

from __future__ import annotations

import argparse
import json
import sys

from agentx.plugins import default_registry


def serve(tool_name: str) -> int:
    tool = default_registry().get(tool_name)
    stdin = sys.stdin
    stdout = sys.stdout
    while True:
        line = stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("op") == "quit":
            stdout.write(json.dumps({"ok": True, "op": "quit"}) + "\n")
            stdout.flush()
            break
        payload = msg.get("payload") or {}
        result = tool.invoke(payload)
        stdout.write(json.dumps(result) + "\n")
        stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AgentX single-tool worker")
    parser.add_argument("--tool", required=True)
    args = parser.parse_args(argv)
    return serve(args.tool)


if __name__ == "__main__":
    raise SystemExit(main())
