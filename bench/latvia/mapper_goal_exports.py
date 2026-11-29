"""Inspect the goal dependencies of the two altered-matcher runs that could not print proofs."""

import argparse
from collections import deque
import json
import os
from pathlib import Path
import signal
import sys
from unittest.mock import patch

from mapper_transfer import CPUS, OUTPUT, design, measure, one as matched_run
from native_rule_replay import TRANSFER
from python_midpoint_control import digest, frozen_solver, read, write


def capture(name, arm, lane, checkout):
    if os.nice(0) < 10:
        os.setpriority(os.PRIO_PROCESS, 0, 10)
    frozen_solver(checkout, "revised", dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
    from ddar import engine
    from newclid.justifications.justification import Assumption, justify_dependency
    from newclid.problem import predicate_to_construction
    from sympy.utilities.iterables import strongly_connected_components

    saved = {}
    original = engine.build_solver

    def keep_solver(*args, **kwargs):
        solver = original(*args, **kwargs)
        saved["solver"] = solver
        saved["assumptions"] = sorted(
            str(f)
            for f, j in solver.proof_state.graph.hyper_graph.items()
            if isinstance(j, Assumption)
        )
        return solver

    with patch.object(engine, "build_solver", keep_solver):
        trial = matched_run(name, arm, lane, checkout)
    state = saved["solver"].proof_state
    graph = dict(
        outcome=trial["outcome"],
        elapsed_s=trial["elapsed_s"],
        export_error=trial["error"],
        ordinary_transcript=trial["proof"],
        goals=list(map(str, state.goals)),
        assumptions=saved["assumptions"],
        nodes={},
        cycles=[],
    )
    if trial["outcome"] != "goal_reached":
        return graph
    queue = deque(state.goals)
    seen = set()
    signal.alarm(30)
    try:
        while queue:
            fact = queue.popleft()
            if fact in seen:
                continue
            seen.add(fact)
            label = str(fact)
            if label in graph["nodes"]:
                raise ValueError("Ambiguous predicate label")
            why = state.justify(fact)
            parents = justify_dependency(why, state)
            graph["nodes"][label] = dict(
                expression=predicate_to_construction(fact).string,
                why=why.dependency_type.value,
                numerical=bool(fact.check_numerical()),
                rule=getattr(getattr(why, "rule", None), "id", None),
                parents=list(map(str, parents)),
            )
            queue.extend(parents)
        nodes = graph["nodes"]
        edges = [(v, p) for v, row in nodes.items() for p in row["parents"]]
        graph["cycles"] = [
            sorted(component)
            for component in strongly_connected_components((list(nodes), edges))
            if len(component) > 1 or component[0] in nodes[component[0]]["parents"]
        ]
        graph["extraction"] = "complete"
    except Exception as exc:
        graph["extraction"] = f"{type(exc).__name__}: {str(exc)[:150]}"
    finally:
        signal.alarm(0)
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--one")
    parser.add_argument("--arm")
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    args = parser.parse_args()
    if args.one:
        print(
            json.dumps(
                capture(args.one, args.arm, args.lane, args.checkout.resolve()),
                ensure_ascii=False,
            )
        )
        return
    summary = read(OUTPUT / "summary.json")["cases"]
    for i, (name, *_) in enumerate(design()):
        lane = i % 2
        if args.lane is not None and args.lane != lane:
            continue
        for arm, cell in summary[name].items():
            if cell["outcome"] != "goal_reached" or cell["transcript"]:
                continue
            path = OUTPUT / "exports" / name / (arm + ".json")
            inputs = dict(
                name=name,
                arm=arm,
                cpu=CPUS[lane],
                reference_sha256=cell["sha256"],
                code_sha256=digest(Path(__file__)),
                protocol_sha256=digest(OUTPUT / "export-protocol.md"),
            )
            if args.lane is not None and not path.exists():
                checkout = args.checkout.resolve()
                cmd = [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--one",
                    name,
                    "--arm",
                    arm,
                    "--lane",
                    str(lane),
                    "--checkout",
                    str(checkout),
                ]
                result, peak = measure(cmd, checkout)
                write(
                    path,
                    dict(
                        inputs=inputs, result=result, peak_mib=round(peak / 1024**2, 2)
                    ),
                )
            row = read(path)
            if row["inputs"] != inputs:
                raise ValueError(path)
            if args.lane is None and row["result"].get("extraction") == "complete":
                sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
                from bench.latvia.restore_historical_algebra import (
                    restore,
                    verify_equations,
                )

                restored = restore(row["result"])
                verify_equations(restored)
                write(
                    path.with_name(arm + "-restored.json"),
                    dict(source_sha256=digest(path), **restored),
                )
                print(
                    name,
                    arm,
                    restored["goals"],
                    len(restored["cycles"]),
                    len(restored["unresolved"]),
                )


if __name__ == "__main__":
    main()
