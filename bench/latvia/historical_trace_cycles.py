"""Inspect full goal ancestry without repeatedly expanding a circular dependency."""
import argparse
from collections import deque
import json
import os
from pathlib import Path
import signal
import sys
from time import monotonic

from mapper_transfer import Expired, expire, measure
from native_rule_replay import TRANSFER, selected_cases
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

STAGES = DOMAIN / "historical-stage-timing"
OUTPUT = DOMAIN / "historical-trace-cycles"


def one(lane, name, checkout):
    plan = dict(read(TRANSFER), cpu_affinity=[5 + 4 * lane])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    frozen_solver(checkout, "original", plan)
    from ddar.engine import build_solver, complete_ar_traceback
    from ddar.rule_config import DDARConfig
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.justifications.justification import Assumption, justify_dependency
    from newclid.problem import predicate_to_construction
    from sympy.utilities.iterables import strongly_connected_components

    text = selected_cases()[name]["text"]
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(text).build()
    cfg = DDARConfig.from_json(checkout / "ddar/configs/domains/full.json")
    solver = build_solver(setup, cfg, seed=0)
    state = solver.proof_state
    source = sorted(str(fact) for fact, why in state.graph.hyper_graph.items() if isinstance(why, Assumption))
    signal.signal(signal.SIGALRM, expire)
    started = monotonic()
    signal.alarm(60)
    try:
        outcome = "goal_reached" if solver.run() else "saturated"
    except Expired:
        outcome = "time_limit"
    except Exception as exc:
        outcome = f"{type(exc).__name__}: {str(exc)[:140]}"
    finally:
        signal.alarm(0)
    timings = {"deduction_s": round(monotonic() - started, 4)}
    result = dict(outcome=outcome, assumptions=source, goals=list(map(str, state.goals)), nodes={},
                  cycles=[], timings=timings)
    if outcome != "goal_reached":
        return result
    complete_ar_traceback(solver)
    queue = deque(state.goals)
    seen = set()
    nodes = result["nodes"]
    started = monotonic()
    signal.alarm(30)
    try:
        while queue:
            fact = queue.popleft()
            if fact in seen:
                continue
            seen.add(fact)
            label = str(fact)
            if label in nodes:
                raise ValueError("Distinct predicates share a printed label")
            dep = state.justify(fact)
            parents = justify_dependency(dep, state)
            nodes[label] = dict(expression=predicate_to_construction(fact).string,
                                why=dep.dependency_type.value, numerical=bool(fact.check_numerical()),
                                rule=getattr(getattr(dep, "rule", None), "id", None), parents=list(map(str, parents)))
            queue.extend(parents)
        edges = [(n, parent) for n, data in nodes.items() for parent in data["parents"]]
        result["cycles"] = [sorted(c) for c in strongly_connected_components((list(nodes), edges))
                            if len(c) > 1 or c[0] in nodes[c[0]]["parents"]]
        result["extraction"] = "complete"
    except Expired:
        result["extraction"] = "30s_limit"
    except Exception as exc:
        result["extraction"] = f"{type(exc).__name__}: {str(exc)[:180]}"
    finally:
        signal.alarm(0)
    timings["inspect_s"] = round(monotonic()-started, 4)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1), required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--one")
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    if args.one:
        print(json.dumps(one(args.lane, args.one, checkout), ensure_ascii=False))
        return
    for index, name in enumerate(selected_cases()):
        if index % 2 != args.lane:
            continue
        stage_path = STAGES / "records" / (name + ".json")
        if not stage_path.exists():
            continue
        stage = read(stage_path)
        last = stage["events"][-1]
        if last["stage"] != "extract_proof_dependencies" or last["phase"] != "begin":
            continue
        path = OUTPUT / "records" / (name + ".json")
        inputs = dict(name=name,stage_sha256=digest(stage_path),code_sha256=digest(Path(__file__)),
                      protocol_sha256=digest(OUTPUT / "protocol.md"), cpu=5 + 4*args.lane)
        if path.exists():
            if read(path)["inputs"] != inputs:
                raise ValueError(path)
            continue
        cmd = [sys.executable, str(Path(__file__).resolve()), "--lane", str(args.lane),
               "--checkout", str(checkout), "--one", name]
        result, peak = measure(cmd, checkout)
        write(path, dict(inputs=inputs,result=result,peak_mib=round(peak/1024**2, 2)))
        print(name,result["outcome"],result.get("extraction"),result.get("cycles"),flush=True)


if __name__ == "__main__":
    main()
