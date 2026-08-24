import os
import subprocess
import sys
import time

from agentx.runtime import compare_modes, run_distributed, run_monolithic

TASK = "hello world from agentx"


def _worker_pids() -> set[int]:
    """PIDs of leftover agentx.worker children of this process (best-effort)."""
    me = os.getpid()
    leftover = set()
    try:
        # /proc scan — Linux box
        for name in os.listdir("/proc"):
            if not name.isdigit():
                continue
            pid = int(name)
            stat = f"/proc/{pid}/stat"
            cmdline = f"/proc/{pid}/cmdline"
            try:
                with open(stat) as f:
                    parts = f.read().split()
                ppid = int(parts[3])
                with open(cmdline, "rb") as f:
                    cmd = f.read().replace(b"\x00", b" ")
            except OSError:
                continue
            if ppid == me and b"agentx.worker" in cmd:
                leftover.add(pid)
    except FileNotFoundError:
        pass
    return leftover


def test_monolithic_success_and_latency():
    r = run_monolithic(TASK)
    assert r.success
    assert r.error is None
    assert r.latency_s >= 0
    assert r.final["text"] == TASK[::-1]
    assert any(c.result.get("count") == 4 for c in r.calls)


def test_distributed_success_and_latency():
    r = run_distributed(TASK)
    assert r.success, r.error
    assert r.latency_s >= 0
    assert r.final["text"] == TASK[::-1]


def test_compare_both_succeed():
    both = compare_modes(TASK)
    assert both["monolithic"].success
    assert both["distributed"].success
    # Same tools, same final reverse
    assert both["monolithic"].final["text"] == both["distributed"].final["text"]


def test_no_leftover_worker_processes():
    before = _worker_pids()
    run_distributed(TASK)
    time.sleep(0.15)
    after = _worker_pids()
    assert after <= before, f"leftover workers: {after - before}"


def test_cli_compare():
    env = {**os.environ, "PYTHONPATH": "src"}
    proc = subprocess.run(
        [sys.executable, "-m", "agentx.cli", "compare"],
        cwd=os.path.join(os.path.dirname(__file__), ".."),
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "monolithic" in proc.stdout
    assert "distributed" in proc.stdout
    assert "success: True" in proc.stdout
