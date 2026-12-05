"""Risinātāja iznākums un laika, procesora un atmiņas ierobežojumi."""

import time
import pytest

from pipeline.solve import Budget, solve
from pipeline.tools import Tool
from tests.conftest import ORTHOCENTER

DDAR_ONLY = "pipeline/configs/ddar_only.json"


class WaitingTool(Tool):
    def run(self, state):
        time.sleep(10)


def test_direct_proof_returns_measurements_without_calling_enabled_heuristics():
    r = solve(ORTHOCENTER, "pipeline/configs/heuristics_only.json", Budget(time_s=60, memory_mb=2000))
    assert r.solved and r.failure_reason is None
    assert "perp" in r.proof.lower() or "⟂" in r.proof
    assert r.depth == 0
    assert r.tools_used == ["ddar"] and r.ddar_calls == 1
    assert "r43" in r.rules_in_proof and r.rules_fired
    assert r.wall_time > 0 and r.peak_memory_mb > 10 and r.cpu_time > 0


def test_unsolved_problem_reports_reason():
    # Without its orthocenter rule (r43) and with no proposers, DDAR cannot finish.
    config = {
        "tools": {"ddar": {"options": {"config": "ddar/configs/no_orthocenter.json"}}},
        "proposer_order": [],
        "search": {"max_depth": 0},
    }
    r = solve(ORTHOCENTER, config, Budget(time_s=60))
    assert not r.solved and r.failure_reason == "DDAR saturated and no proposer tools are enabled"
    assert r.proof is None and "r43" not in r.rules_fired
    assert r.depth == 0 and r.aux == [] and r.tools_used == ["ddar"]


def test_time_limit_is_enforced():
    # Reāls apakšprocess, kas meklēšanas posmā gaida ilgāk par atļauto laiku.
    config = {"tools": {"ddar": {"class": "tests.test_solve:WaitingTool"}}}
    r = solve(ORTHOCENTER, config, Budget(time_s=0.1))
    assert not r.solved
    assert r.failure_reason.startswith("time limit")
    assert 0 <= r.wall_time - r.load_time < 5


def test_memory_limit_is_enforced():
    r = solve(ORTHOCENTER, DDAR_ONLY, Budget(time_s=60, memory_mb=30))
    assert not r.solved
    assert r.failure_reason.startswith("memory limit")


def test_cpu_limit_is_enforced():
    r = solve(ORTHOCENTER, DDAR_ONLY, Budget(time_s=60, cpu_s=0.2))
    assert not r.solved
    assert r.failure_reason.startswith("CPU limit")


def test_preloaded_symbolic_child_is_still_stopped_by_wall_limit(monkeypatch):
    import os
    import time
    from pathlib import Path
    from pipeline import solve as pipeline

    if not Path("/proc/self/task").is_dir() or len(os.listdir("/proc/self/task")) != 1:
        pytest.skip("This hosted execution path requires a single-threaded Linux process.")

    def stalled_child(path, request):
        Path(path + ".loaded").write_text(str(time.monotonic()))
        time.sleep(10)

    monkeypatch.setattr(pipeline, "_child", stalled_child)
    result = pipeline.solve("fixture", {}, pipeline.Budget(time_s=1, load_s=3, memory_mb=0, cpu_s=3),
                            reuse_imports=True)
    assert result.failure_reason == "time limit (1s)"
    assert not result.solved
