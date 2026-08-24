"""Run the same tool pipeline in-process (monolithic) or one subprocess per tool (distributed)."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from agentx.plugins import ToolRegistry, default_registry

DEFAULT_TASK = "hello world from agentx"
DEFAULT_PIPELINE = ("echo", "wordcount", "reverse")


@dataclass
class CallRecord:
    tool: str
    latency_s: float
    success: bool
    result: dict[str, Any]


@dataclass
class ModeResult:
    mode: str
    task: str
    pipeline: list[str]
    success: bool
    latency_s: float
    calls: list[CallRecord] = field(default_factory=list)
    final: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


def _pipeline_payloads(task: str, pipeline: tuple[str, ...]) -> list[tuple[str, dict[str, Any]]]:
    """Tiny sequential task: echo task, count words, reverse the original text."""
    steps: list[tuple[str, dict[str, Any]]] = []
    for name in pipeline:
        if name == "echo":
            steps.append((name, {"text": task}))
        elif name == "wordcount":
            steps.append((name, {"text": task}))
        elif name == "reverse":
            steps.append((name, {"text": task}))
        else:
            steps.append((name, {"text": task}))
    return steps


def run_monolithic(
    task: str = DEFAULT_TASK,
    pipeline: tuple[str, ...] = DEFAULT_PIPELINE,
    registry: ToolRegistry | None = None,
) -> ModeResult:
    """All tools in this process (paper Fig. 2b analogue: fused / monolithic)."""
    reg = registry or default_registry()
    steps = _pipeline_payloads(task, pipeline)
    calls: list[CallRecord] = []
    t0 = time.perf_counter()
    last: dict[str, Any] | None = None
    try:
        for name, payload in steps:
            tool = reg.get(name)
            c0 = time.perf_counter()
            last = tool.invoke(payload)
            dt = time.perf_counter() - c0
            ok = bool(last.get("ok"))
            calls.append(CallRecord(name, dt, ok, last))
            if not ok:
                return ModeResult(
                    "monolithic",
                    task,
                    list(pipeline),
                    False,
                    time.perf_counter() - t0,
                    calls,
                    last,
                    "tool reported failure",
                )
        expected = _expected(task)
        ok = last is not None and last.get("text") == expected["reverse"]
        ok = ok and any(c.result.get("count") == expected["count"] for c in calls)
        return ModeResult(
            "monolithic",
            task,
            list(pipeline),
            ok,
            time.perf_counter() - t0,
            calls,
            last,
            None if ok else "output mismatch",
        )
    except Exception as exc:  # noqa: BLE001 — surface to report
        return ModeResult(
            "monolithic",
            task,
            list(pipeline),
            False,
            time.perf_counter() - t0,
            calls,
            last,
            str(exc),
        )


class _ToolProcess:
    def __init__(self, tool_name: str) -> None:
        self.tool_name = tool_name
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "agentx.worker", "--tool", tool_name],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def invoke(self, payload: dict[str, Any], timeout: float = 15.0) -> dict[str, Any]:
        if self.proc.stdin is None or self.proc.stdout is None:
            raise RuntimeError("worker pipes closed")
        self.proc.stdin.write(json.dumps({"payload": payload}) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"worker {self.tool_name} died: {err}")
        return json.loads(line)

    def close(self) -> None:
        try:
            if self.proc.poll() is None and self.proc.stdin:
                try:
                    self.proc.stdin.write(json.dumps({"op": "quit"}) + "\n")
                    self.proc.stdin.flush()
                except BrokenPipeError:
                    pass
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
        finally:
            for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass


def run_distributed(
    task: str = DEFAULT_TASK,
    pipeline: tuple[str, ...] = DEFAULT_PIPELINE,
) -> ModeResult:
    """One OS process per tool (paper Fig. 2c analogue: distributed MCP)."""
    steps = _pipeline_payloads(task, pipeline)
    workers: dict[str, _ToolProcess] = {}
    calls: list[CallRecord] = []
    t0 = time.perf_counter()
    last: dict[str, Any] | None = None
    try:
        for name in pipeline:
            if name not in workers:
                workers[name] = _ToolProcess(name)
        for name, payload in steps:
            c0 = time.perf_counter()
            last = workers[name].invoke(payload)
            dt = time.perf_counter() - c0
            ok = bool(last.get("ok"))
            calls.append(CallRecord(name, dt, ok, last))
            if not ok:
                return ModeResult(
                    "distributed",
                    task,
                    list(pipeline),
                    False,
                    time.perf_counter() - t0,
                    calls,
                    last,
                    "tool reported failure",
                )
        expected = _expected(task)
        ok = last is not None and last.get("text") == expected["reverse"]
        ok = ok and any(c.result.get("count") == expected["count"] for c in calls)
        return ModeResult(
            "distributed",
            task,
            list(pipeline),
            ok,
            time.perf_counter() - t0,
            calls,
            last,
            None if ok else "output mismatch",
        )
    except Exception as exc:  # noqa: BLE001
        return ModeResult(
            "distributed",
            task,
            list(pipeline),
            False,
            time.perf_counter() - t0,
            calls,
            last,
            str(exc),
        )
    finally:
        for w in workers.values():
            w.close()


def _expected(task: str) -> dict[str, Any]:
    return {"count": len(task.split()), "reverse": task[::-1]}


def compare_modes(
    task: str = DEFAULT_TASK,
    pipeline: tuple[str, ...] = DEFAULT_PIPELINE,
) -> dict[str, ModeResult]:
    return {
        "monolithic": run_monolithic(task, pipeline),
        "distributed": run_distributed(task, pipeline),
    }
