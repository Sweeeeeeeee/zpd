"""Compare an ordinary matcher and a supplied assignment on forked historical states."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import tempfile

from explicit_rule_witnesses import OUTPUT as WITNESSES, indices
from frontier_continuation import measure, timed
from frontier_rule_check import OUTPUT as INSPECTIONS
from mapper_transfer import CPUS, expire
from native_rule_replay import TRANSFER, selected_cases
from native_trace_frontier import OUT as FRONTIERS
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "matched-mapper-omissions"


def check_copy(state, rule, target, assignment, arm):
    from ddar.engine import SkipDegenerateMapper
    from newclid.rule_matching.mapping_matcher import MappingMatcher

    graph = state.graph.hyper_graph
    result = dict(initial_size=len(graph), stored_before=target in graph)
    if arm == "indices":
        info, stop, elapsed = timed(lambda: indices(state, rule, assignment), 15)
        result["indices"] = info
    else:
        counts = dict(inspected=0, exact_assignment=0)

        class Observed:
            def mappings(self, rule, points, proof):
                candidates = (assignment,) if arm == "supplied" else SkipDegenerateMapper().mappings(rule, points, proof)
                for mapping in candidates:
                    counts["inspected"] += 1
                    counts["exact_assignment"] += mapping == assignment
                    yield mapping

        derived, stop, elapsed = timed(lambda: MappingMatcher(Observed()).match_theorem(rule, state), 15)
        result.update(counts)
        result.update(total_returned=None if derived is None else len(derived),
                      target_returned=None if derived is None else any(d.predicate == target for d in derived))
    return dict(result, stop=stop, elapsed_s=elapsed, final_size=len(graph), stored_after=target in graph)


def fork_check(state, rule, target, assignment, arm):
    with tempfile.TemporaryFile(mode="w+t") as stream:
        pid = os.fork()
        if pid == 0:
            try:
                data = check_copy(state, rule, target, assignment, arm)
            except Exception as error:
                data = {"error": f"{type(error).__name__}: {error}"}
            stream.write(json.dumps(data))
            stream.flush()
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        if status:
            raise ValueError(f"Matcher child returned wait status {status}")
        stream.seek(0)
        data = json.load(stream)
        if "error" in data:
            raise ValueError(data["error"])
        return data


def capture(name, lane, repeat, checkout):
    frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
    from ddar.engine import build_solver, prepare_rule
    from ddar.rule_config import DDARConfig, RULES_BY_ID
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicate_types import PredicateArgument
    from newclid.predicates import predicate_from_construction
    from newclid.problem import PredicateConstruction

    old = read(INSPECTIONS / "records" / (name + ".json"))["result"]
    step = read(FRONTIERS / "records" / (name + ".json"))["result"]["steps"][old["step"]]
    assignment = {k: PredicateArgument(v) for k, v in old["check"]["valid"]["mapping"].items()}
    solver = build_solver(JGEXProblemBuilder(rng=0).with_problem_from_txt(selected_cases()[name]["text"]).build(),
                          DDARConfig.from_json(checkout / "ddar/configs/domains/full.json"), seed=0)
    signal.signal(signal.SIGALRM, expire)
    won, stop, elapsed = timed(solver.run, 60)
    state = solver.proof_state
    rule = prepare_rule(RULES_BY_ID[old["rule"]])
    target = predicate_from_construction(PredicateConstruction(string=step["expression"]), state.symbols.points)
    if target is None or str(target) != old["check"]["target"]:
        raise ValueError("Selected intermediate target changed")
    graph = state.graph.hyper_graph
    before = sorted(map(str, graph))
    result = dict(rule=old["rule"], target=str(target), assignment=assignment, initial_stop=stop,
                  initial_goal=won, initial_s=elapsed, stored=target in graph, graph_size=len(graph),
                  graph_members_sha256=hashlib.sha256(json.dumps(before).encode()).hexdigest(), arms={})
    order = ["ordinary", "supplied", "indices"]
    for arm in order if repeat == 1 else reversed(order):
        row = fork_check(state, rule, target, assignment, arm)
        if (row["initial_size"] != len(before) or row["stored_before"] != result["stored"]
                or sorted(map(str, graph)) != before):
            raise ValueError("Forked state changed across arms")
        result["arms"][arm] = row
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one", type=int, choices=(1, 2))
    args = parser.parse_args()
    analysis = WITNESSES / "index-analysis.json"
    cases = sorted(n for n, r in read(analysis)["cases"].items()
                   if r["ordinary"] == "valid_mapping_omitted_by_matcher"
                   and r["explanation"] == "assignment_compatible_with_inspected_indices")
    if len(cases) != 2:
        raise ValueError("Expected exactly the two unresolved assignments")
    if args.one:
        print(json.dumps(capture(cases[args.lane], args.lane, args.one, args.checkout.resolve())))
        return
    summary = {}
    for lane, name in enumerate(cases):
        if args.lane is not None and lane != args.lane:
            continue
        for repeat in (1, 2):
            path = OUTPUT / "records" / name / f"repeat-{repeat}.json"
            inputs = dict(name=name, repeat=repeat, cpu=CPUS[lane], selection_sha256=digest(analysis),
                          assignment_sha256=digest(INSPECTIONS / "records" / (name + ".json")),
                          code_sha256=digest(Path(__file__)), protocol_sha256=digest(OUTPUT / "protocol.md"))
            if not path.exists() and args.lane is not None:
                checkout = args.checkout.resolve()
                cmd = [sys.executable, str(Path(__file__).resolve()), "--checkout", str(checkout),
                       "--lane", str(lane), "--one", str(repeat)]
                result, peak = measure(cmd, checkout)
                write(path, dict(inputs=inputs, result=result, peak_mib=round(peak / 1024**2, 3)))
            row = read(path)
            if row["inputs"] != inputs:
                raise ValueError(path)
            result = row["result"]
            summary[f"{name}/{repeat}"] = dict(sha256=digest(path), stored=result.get("stored"),
                arms={k: {"stop": v["stop"], "target_returned": v.get("target_returned"),
                          "exact_assignment": v.get("exact_assignment")} for k, v in result.get("arms", {}).items()},
                status=result.get("status", "checked"))
            if args.lane is not None:
                print(name, repeat, summary[f"{name}/{repeat}"], flush=True)
    if args.lane is None:
        write(OUTPUT / "summary.json", summary)


if __name__ == "__main__":
    main()
