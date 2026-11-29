"""Trace stage boundaries on the ordinary historical worker under its own watchdog."""
import argparse
from dataclasses import asdict
from functools import wraps
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic
from unittest.mock import patch

from native_rule_replay import OUTPUT as PRIMARY, TRANSFER, selected_cases
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "historical-stage-timing"
FRONT = DOMAIN / "native-trace-frontier"


def observe(out_path, events_path):
    # The archive is the working directory and module search root of a normal solve.
    sys.path.insert(0, str(Path.cwd()))
    from ddar import runner
    import newclid.proof_data as pd
    from newclid.api import GeometricSolver
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from pipeline import solve

    base = monotonic()
    with events_path.open("w", buffering=1) as stream:
        def log(stage, phase, **data):
            row = dict(stage=stage, phase=phase, elapsed_s=round(monotonic()-base, 4), **data)
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")

        def watch(owner, attr, label):
            original = getattr(owner, attr)

            @wraps(original)
            def wrapped(*args, **kwargs):
                log(label, "begin")
                try:
                    value = original(*args, **kwargs)
                except BaseException as exc:
                    log(label, "exception", error=type(exc).__name__, message=str(exc)[:180])
                    raise
                details = {}
                if label == "deduction":
                    details = dict(goal_check=bool(value), graph_size=len(args[0].proof_state.graph.hyper_graph))
                log(label, "end", **details)
                return value
            setattr(owner, attr, wrapped)

        watch(JGEXProblemBuilder, "build", "figure")
        watch(runner, "build_solver", "create_solver")
        watch(GeometricSolver, "run", "deduction")
        watch(runner, "complete_ar_traceback", "prepare_traceback")
        watch(pd, "proof_data_from_state", "extract_proof_dependencies")
        watch(GeometricSolver, "proof", "render_proof")
        solve._child(out_path)


def driver(lane, checkout, selected=None):
    cpu = 5 + 4 * lane
    plan = dict(read(TRANSFER), cpu_affinity=[cpu])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    config, solve = frozen_solver(checkout, "original", plan)
    popen = subprocess.Popen
    for index, (name, case) in enumerate(selected_cases().items()):
        if index % 2 != lane or (selected and name != selected):
            continue
        state_path = FRONT / "records" / (name + ".json")
        full_path = PRIMARY / "records" / name / "full.json"
        state = read(state_path)
        full = read(full_path)
        if state["result"]["outcome"] != "goal_reached" or full["result"]["solved"]:
            continue
        if state["inputs"]["problem_sha256"] != full["inputs"]["problem_sha256"]:
            raise ValueError(name)
        inputs = dict(name=name, cpu=cpu, frontier_sha256=digest(state_path), primary_sha256=digest(full_path),
                      code_sha256=digest(Path(__file__)), protocol_sha256=digest(OUTPUT / "protocol.md"))
        path = OUTPUT / "records" / (name + ".json")
        if path.exists():
            if read(path)["inputs"] != inputs:
                raise ValueError(path)
            continue
        with tempfile.TemporaryDirectory() as temp:
            events = Path(temp) / "events.jsonl"

            def traced(argv, **kwargs):
                if argv[1:4] != ["-m", "pipeline.solve", "--_child"] or Path(kwargs["cwd"]) != checkout:
                    raise ValueError("Unexpected historical worker invocation")
                return popen([argv[0], str(Path(__file__).resolve()), "--child", argv[4],
                              "--events", str(events)], **kwargs)

            with patch.object(subprocess, "Popen", traced):
                result = asdict(solve(case["text"], config))
            log = [json.loads(line) for line in events.read_text().splitlines()]
            if not log:
                raise ValueError("The observer captured no pipeline events")
        write(path, dict(inputs=inputs, result=result, events=log))
        print(name, result["failure_reason"] or "proved", log[-1]["stage"], log[-1]["phase"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--selected")
    parser.add_argument("--child")
    parser.add_argument("--events", type=Path)
    args = parser.parse_args()
    if args.child:
        observe(args.child, args.events)
    else:
        driver(args.lane, args.checkout.resolve(), args.selected)


if __name__ == "__main__":
    main()
