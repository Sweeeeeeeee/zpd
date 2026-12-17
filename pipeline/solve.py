"""solve(problem, config, budget): run the pipeline in a child process under limits.

    from pipeline.solve import Budget, solve
    result = solve("a b c = triangle a b c; h = orthocenter h a b c ? perp a h b c",
                   "pipeline/configs/heuristics_only.json",
                   Budget(time_s=60, memory_mb=2000, cpu_s=60))
    print(result.solved, result.failure_reason, result.peak_memory_mb)

    python -m pipeline.solve --config pipeline/configs/ddar_only.json -s "..." --time 30

Limits are enforced from outside the solve: the child runs in its own process
group, and a watchdog polls /proc for the whole process tree (including the
yuclid binary). It kills the group when the wall time, the total RSS, or the
total CPU time (if limited) exceeds the budget. RLIMIT_CPU is also set on the
child as a backstop. Peak memory is the largest total RSS seen by the watchdog (sampled
every 50 ms) or the child's own ru_maxrss, whichever is larger. Linux only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Budget:
    time_s: float = 60.0  # wall clock
    memory_mb: float = 2048.0  # total RSS of the process tree; 0 = unlimited
    cpu_s: float = 0.0  # total CPU time of the process tree; 0 = unlimited
    load_s: float = 120.0  # loading the tools (models); time_s counts only after that


@dataclass
class SolveResult:
    solved: bool
    proof: str | None
    wall_time: float
    peak_memory_mb: float
    cpu_time: float
    depth: int
    rules_fired: dict[str, int] = field(default_factory=dict)
    rules_in_proof: dict[str, int] = field(default_factory=dict)
    tools_used: list[str] = field(default_factory=list)
    tool_calls: dict[str, int] = field(default_factory=dict)
    aux: list[dict] = field(default_factory=list)
    ddar_calls: int = 0
    failure_reason: str | None = None
    load_time: float = 0.0  # part of wall_time spent loading tools; solve time = wall_time - load_time
    traceback_recovered: bool = False


def config_budget(config: str | Path | dict, time_s: float | None = None, memory_mb: float | None = None,
                  cpu_s: float | None = None) -> Budget:
    """The budget a config asks for (its optional "budget" block), with explicit values taking precedence.

    A config without a "budget" block gets the defaults: 60 s, 2048 MB, no CPU limit.
    """
    if not isinstance(config, dict):
        path = Path(config)
        config = json.loads((path if path.is_absolute() else ROOT / path).read_text())
    budget = Budget(**config.get("budget", {}))
    for name, value in (("time_s", time_s), ("memory_mb", memory_mb), ("cpu_s", cpu_s)):
        if value is not None:
            setattr(budget, name, value)
    return budget


def solve(problem: str, config: str | Path | dict, budget: Budget | None = None,
          *, observations: dict | None = None, reuse_imports: bool = False) -> SolveResult:
    """Solve a JGEX problem with the pipeline config, inside `budget` (default: the config's own budget)."""
    if not isinstance(config, dict):
        path = Path(config)
        config = json.loads((path if path.is_absolute() else ROOT / path).read_text())
    budget = budget or config_budget(config)
    cpu_limit = budget.cpu_s
    request = {"problem": problem, "config": config, "capture_progress": observations is not None}

    with tempfile.TemporaryDirectory() as tmp:
        out_path = Path(tmp) / "result.json"
        err_path = Path(tmp) / "stderr.txt"
        t0 = time.monotonic()
        with open(err_path, "w") as err:
            if reuse_imports and len(os.listdir("/proc/self/task")) == 1:
                pid = _fork_symbolic_child(out_path, err.fileno(), request, cpu_limit)
            else:
                proc = subprocess.Popen(
                    [sys.executable, "-m", "pipeline.solve", "--_child", str(out_path)],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err,
                    cwd=ROOT, start_new_session=True,
                    preexec_fn=(lambda: _limit_cpu(cpu_limit)) if cpu_limit else None,
                )
                proc.stdin.write(json.dumps(request).encode())
                proc.stdin.close()
                pid = proc.pid
            loaded = Path(str(out_path) + ".loaded")
            killed, peak_kb, usage, tree_cpu = _watch(pid, budget, cpu_limit, t0, loaded)
        wall = time.monotonic() - t0
        load_time = (float(loaded.read_text()) - t0) if loaded.exists() else wall
        peak_mb = max(peak_kb, usage.ru_maxrss) / 1024
        cpu = max(tree_cpu, usage.ru_utime + usage.ru_stime)
        if observations is not None:
            figure_path = Path(str(out_path) + ".figure")
            observations["original_figure"] = json.loads(figure_path.read_text()) if figure_path.exists() else None
            starts_path = Path(str(out_path) + ".deductions")
            observations["deduction_starts_s"] = json.loads(starts_path.read_text()) if starts_path.exists() else []

        if killed is None and out_path.exists():
            data = json.loads(out_path.read_text())
            return SolveResult(
                solved=data["solved"], proof=data["proof"], wall_time=round(wall, 3),
                peak_memory_mb=round(peak_mb, 1), cpu_time=round(cpu, 2), depth=data["depth"],
                rules_fired=data["rules_fired"], rules_in_proof=data["rules_in_proof"],
                tools_used=data["tools_used"], tool_calls=data["tool_calls"], aux=data["aux"],
                ddar_calls=data["ddar_calls"], failure_reason=data["failure_reason"],
                load_time=round(load_time, 3), traceback_recovered=data.get("traceback_recovered", False),
            )
        if killed is None:
            lines = err_path.read_text().strip().splitlines() or ["no output"]
            killed = f"crashed: {lines[-1][:200]}"
        marker = Path(str(out_path) + ".goal")
        if observations is not None and marker.exists():
            saved = json.loads(marker.read_text())
            return SolveResult(
                solved=False, proof=None, wall_time=round(wall, 3), peak_memory_mb=round(peak_mb, 1),
                cpu_time=round(cpu, 2), depth=len(saved["aux"]), aux=saved["aux"], ddar_calls=saved["calls"],
                failure_reason="goal reached before extraction stopped: " + killed, load_time=round(load_time, 3),
            )
        return SolveResult(
            solved=False, proof=None, wall_time=round(wall, 3), peak_memory_mb=round(peak_mb, 1),
            cpu_time=round(cpu, 2), depth=0, failure_reason=killed, load_time=round(load_time, 3),
        )


def _fork_symbolic_child(out_path, error_fd, request, cpu_limit):
    """Reuse read-only imports in the single-threaded hosted worker, keeping each search isolated."""
    pid = os.fork()
    if pid != 0:
        # Either parent or child can run first. Establish the process group
        # before the watchdog can signal it, including on an overloaded host.
        try:
            os.setpgid(pid, pid)
        except ProcessLookupError:
            pass
        return pid
    try:
        os.setpgid(0, 0)
        os.chdir(ROOT)
        os.dup2(error_fd, 2)
        with open(os.devnull, "r+") as null:
            os.dup2(null.fileno(), 0)
            os.dup2(null.fileno(), 1)
        if cpu_limit:
            _limit_cpu(cpu_limit)
        _child(str(out_path), request)
    except BaseException:
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()
        os._exit(1)
    os._exit(0)


def _limit_cpu(seconds: float) -> None:
    # Backstop for the child itself; the watchdog covers the whole tree.
    limit = int(seconds) + 2
    resource.setrlimit(resource.RLIMIT_CPU, (limit, limit + 1))


def _watch(pid: int, budget: Budget, cpu_limit: float, t0: float, loaded: Path):
    """Poll until the child exits; kill its process group if over budget.

    The time limit counts from when the child has loaded its tools (it writes
    `loaded`); loading itself is capped by budget.load_s."""
    killed, peak_kb, tree_cpu = None, 0, 0.0
    t_solve = None
    tick = os.sysconf("SC_CLK_TCK")
    while True:
        done, status, usage = os.wait4(pid, os.WNOHANG)
        if done:
            if killed is None and os.WIFSIGNALED(status):
                sig = os.WTERMSIG(status)
                if sig in (signal.SIGXCPU, signal.SIGKILL):
                    killed = f"CPU limit ({cpu_limit:.0f}s)"
            return killed, peak_kb, usage, tree_cpu
        rss_kb, cpu = _tree_usage(pid, tick)
        peak_kb = max(peak_kb, rss_kb)
        tree_cpu = max(tree_cpu, cpu)
        if t_solve is None and loaded.exists():
            try:
                t_solve = float(loaded.read_text())
            except ValueError:  # being written
                pass
        if killed is None:
            now = time.monotonic()
            if t_solve is None and now - t0 > budget.load_s:
                killed = f"load limit ({budget.load_s:.0f}s)"
            elif t_solve is not None and now - t_solve > budget.time_s:
                killed = f"time limit ({budget.time_s:.0f}s)"
            elif budget.memory_mb and rss_kb / 1024 > budget.memory_mb:
                killed = f"memory limit ({budget.memory_mb:.0f} MB)"
            elif cpu_limit and cpu > cpu_limit:
                killed = f"CPU limit ({cpu_limit:.0f}s)"
            if killed:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        time.sleep(0.05)


def _tree_usage(root: int, tick: int) -> tuple[int, float]:
    """(total RSS in kB, total CPU seconds) of `root` and its descendants."""
    rss, cpu, todo, seen = 0, 0.0, [root], set()
    while todo:
        pid = todo.pop()
        if pid in seen:
            continue
        seen.add(pid)
        try:
            with open(f"/proc/{pid}/stat") as f:
                fields = f.read().rsplit(")", 1)[1].split()
            cpu += (int(fields[11]) + int(fields[12])) / tick  # utime + stime
            rss += int(fields[21]) * os.sysconf("SC_PAGE_SIZE") // 1024
            for task in os.listdir(f"/proc/{pid}/task"):
                with open(f"/proc/{pid}/task/{task}/children") as f:
                    todo.extend(int(c) for c in f.read().split())
        except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
            continue
    return rss, cpu


def _child(out_path: str, request=None) -> None:
    from pipeline.search import SearchLimits, load_tools, search

    if request is None:
        request = json.load(sys.stdin)
    config = request["config"]
    ddar, proposers = load_tools(config)
    if request.get("capture_progress"):
        from pipeline.tools import DDARTool

        if not isinstance(ddar, DDARTool):
            raise ValueError("Goal capture requires the DD-AR tool.")

        def save_goal(state):
            path = Path(out_path + ".goal.tmp")
            path.write_text(json.dumps({"aux": [asdict(a) for a in state.aux], "calls": ddar.calls}))
            path.replace(out_path + ".goal")

        def save_figure(setup):
            coords = [[str(p.name), float(p.num.x), float(p.num.y)] for p in setup.points]
            if all(math.isfinite(x) and math.isfinite(y) for _, x, y in coords):
                path = Path(out_path + ".figure.tmp")
                path.write_text(json.dumps(coords))
                path.replace(out_path + ".figure")

        deduction_starts = []

        def save_deduction_start():
            deduction_starts.append(round(time.monotonic() - started, 6))
            path = Path(out_path + ".deductions.tmp")
            path.write_text(json.dumps(deduction_starts))
            path.replace(out_path + ".deductions")

        ddar.on_goal_reached = save_goal
        ddar.on_original_figure = save_figure
        ddar.on_deduction_start = save_deduction_start
    tmp = Path(out_path + ".loaded.tmp")
    started = time.monotonic()
    tmp.write_text(repr(started))
    tmp.rename(out_path + ".loaded")  # atomic: the watchdog never reads half a number
    result = search(request["problem"], ddar, proposers, SearchLimits(**config.get("search", {})))
    Path(out_path).write_text(json.dumps(asdict(result)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--_child", help=argparse.SUPPRESS)
    ap.add_argument("--config", default="pipeline/configs/default.json")
    ap.add_argument("-s", "--problem")
    ap.add_argument("--time", type=float, help="wall-clock limit, seconds (default: the config's budget, else 60)")
    ap.add_argument("--memory", type=float, help="memory limit, MB, 0 = none (default: the config's budget, else 2048)")
    ap.add_argument("--cpu", type=float, help="CPU limit, seconds, 0 = none (default: the config's budget, else none)")
    args = ap.parse_args()
    if args._child:
        _child(args._child)
        return
    if not args.problem:
        ap.error("-s/--problem is required")
    result = solve(args.problem, args.config, config_budget(args.config, args.time, args.memory, args.cpu))
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
