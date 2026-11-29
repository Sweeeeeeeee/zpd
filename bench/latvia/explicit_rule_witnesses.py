"""Trace an archived mapper's premise indices and test a supplied native-step assignment."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import signal
import sys
from time import monotonic
from unittest.mock import patch

from frontier_rule_check import OUTPUT as INSPECTIONS
from mapper_transfer import Expired, expire, measure
from native_rule_replay import TRANSFER, selected_cases
from native_trace_frontier import OUT as FRONTIERS
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "explicit-rule-witnesses"


def indices(state, rule, mapping):
    import newclid.rule_matching.mapping_matcher as mm

    parts = []
    initialize = mm.PartialMapping.__init__

    def observe(partial, *args, **kwargs):
        initialize(partial, *args, **kwargs)
        parts.append(partial)

    def skip_enumeration(**_):
        return iter(())

    points = [p.name for p in state.symbols.points]
    with (
        patch.object(mm.PartialMapping, "__init__", observe),
        patch.object(mm, "iterate_mappings", skip_enumeration),
    ):
        # The original mapper builds all symbolic indices before requesting candidate assignments.
        next(mm.FilterMapper().mappings(rule, points, state), None)
    result = []
    for p in parts:
        candidates = p.permutation_idxs_compatible_with_partial_assignment.copy()
        for var in p.vars_to_assign:
            candidates.intersection_update(p.lookup_dict[var].get(mapping[var], set()))
        result.append(
            dict(
                predicate=p.predicate_name,
                variables=list(p.vars_to_assign),
                indexed_tuples=len(p.valid_arg_permutations),
                compatible=len(candidates),
            )
        )
    expected = [p for p in rule.premises if p.name in mm.SYMBOLIC_PREDICATE_TYPES_NAMES]
    points_only = [
        mapping[v] for v in rule.variables if v in mapping and str(v)[0].isalpha()
    ]
    return dict(
        premises=result,
        expected_symbolic=len(expected),
        index_complete=len(result) == len(expected),
        allow_repetition=rule.allow_point_repetition,
        repeat_in_assignment=len(points_only) != len(set(points_only)),
        outside_drawing={
            v: str(mapping[v])
            for v in rule.variables
            if v in mapping and mapping[v] not in points
        },
    )


def evaluate(name, lane, checkout):
    plan = dict(read(TRANSFER), cpu_affinity=[5 + 4 * lane])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    frozen_solver(checkout, "original", plan)
    from ddar.engine import build_solver, prepare_rule
    from ddar.rule_config import DDARConfig, RULES_BY_ID
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicate_types import PredicateArgument
    from newclid.predicates import predicate_from_construction
    from newclid.problem import PredicateConstruction
    from newclid.rule_matching.mapping_matcher import MappingMatcher

    old = read(INSPECTIONS / "records" / (name + ".json"))["result"]
    state_ref = read(FRONTIERS / "records" / (name + ".json"))["result"]
    step = state_ref["steps"][old["step"]]
    rule = prepare_rule(RULES_BY_ID[old["rule"]])
    mapping = {
        k: PredicateArgument(v) for k, v in old["check"]["valid"]["mapping"].items()
    }
    problem = selected_cases()[name]["text"]
    solver = build_solver(
        JGEXProblemBuilder(rng=0).with_problem_from_txt(problem).build(),
        DDARConfig.from_json(checkout / "ddar/configs/domains/full.json"),
        seed=0,
    )
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(60)
    start = monotonic()
    try:
        outcome = "goal_reached" if solver.run() else "saturated"
    except Expired:
        outcome = "time_limit"
    except Exception as error:
        outcome = f"{type(error).__name__}: {str(error)[:160]}"
    finally:
        signal.alarm(0)
    state = solver.proof_state
    graph = state.graph.hyper_graph
    target = predicate_from_construction(
        PredicateConstruction(string=step["expression"]), state.symbols.points
    )
    if target is None or str(target) != old["check"]["target"]:
        raise ValueError("The selected target changed")
    result = dict(
        outcome=outcome,
        elapsed_s=round(monotonic() - start, 3),
        rule=old["rule"],
        target=str(target),
        graph_size_before=len(graph),
        stored_before=target in graph,
    )
    signal.alarm(15)
    try:
        result["indices"] = indices(state, rule, mapping)
    except Expired:
        result["index_error"] = "time_limit"
    except Exception as error:
        result["index_error"] = f"{type(error).__name__}: {str(error)[:160]}"
    finally:
        signal.alarm(0)
    if len(graph) != result["graph_size_before"]:
        raise ValueError("Reading the index changed the graph")

    class SuppliedMapper:
        def mappings(self, *_, **__):
            yield mapping

    signal.alarm(15)
    try:
        output = MappingMatcher(SuppliedMapper()).match_theorem(rule, state)
        matched = [d for d in output if d.predicate == target]
        result["supplied"] = dict(
            status="returned",
            target_returned=bool(matched),
            premises=[list(map(str, d.premises)) for d in matched],
        )
    except Expired:
        result["supplied"] = dict(status="time_limit")
    except Exception as error:
        result["supplied"] = dict(
            status="exception", exception=f"{type(error).__name__}: {str(error)[:180]}"
        )
    finally:
        signal.alarm(0)
    result.update(stored_after=target in graph, graph_size_after=len(graph))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    args = parser.parse_args()
    if args.one:
        print(
            json.dumps(
                evaluate(args.one, args.lane, args.checkout.resolve()),
                ensure_ascii=False,
            )
        )
        return
    cases = {}
    for i, name in enumerate(selected_cases()):
        lane = i % 2
        if args.lane is not None and args.lane != lane:
            continue
        step = read(FRONTIERS / "records" / (name + ".json"))["result"]
        if not step["frontier"]:
            continue
        source = INSPECTIONS / "records" / (name + ".json")
        previous = read(source)["result"].get("check", {})
        if not previous.get("valid"):
            continue
        key = dict(
            source_sha256=digest(source),
            protocol_sha256=digest(OUTPUT / "protocol.md"),
            code_sha256=digest(Path(__file__)),
            name=name,
            cpu=5 + 4 * lane,
        )
        path = OUTPUT / "records" / (name + ".json")
        if args.lane is not None and not path.exists():
            checkout = args.checkout.resolve()
            cmd = [
                sys.executable,
                str(Path(__file__).resolve()),
                "--lane",
                str(lane),
                "--checkout",
                str(checkout),
                "--one",
                name,
            ]
            result, peak = measure(cmd, checkout)
            write(
                path, dict(inputs=key, result=result, peak_mib=round(peak / 1024**2, 2))
            )
        row = read(path)
        if row["inputs"] != key:
            raise ValueError(path)
        result = row["result"]
        supplied = result.get("supplied", {})
        status = (
            "already_stored"
            if result.get("stored_before")
            else "target_returned"
            if supplied.get("target_returned")
            else "cached_during_check"
            if result.get("stored_after")
            else supplied.get("status", result["outcome"])
        )
        detail = result.get("indices", {})
        missing = [
            p["predicate"] for p in detail.get("premises", []) if not p["compatible"]
        ]
        cases[name] = dict(
            status=status,
            ordinary_target_count=previous["matcher"].get("matched"),
            ordinary_status=previous["matcher"]["outcome"],
            missing_index=missing,
            outside_drawing=detail.get("outside_drawing"),
            rule=result.get("rule"),
            index_complete=detail.get("index_complete"),
            repeat_forbidden=(
                detail.get("repeat_in_assignment")
                and not detail.get("allow_repetition")
            ),
            index_error=result.get("index_error"),
            sha256=digest(path),
        )
        if args.lane is not None:
            print(name, status, missing, flush=True)
    if args.lane is None:
        write(
            OUTPUT / "summary.json",
            dict(
                counts=dict(Counter(v["status"] for v in cases.values())), cases=cases
            ),
        )


if __name__ == "__main__":
    main()
