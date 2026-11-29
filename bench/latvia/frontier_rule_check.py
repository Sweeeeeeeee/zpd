"""Compare explicit valid rule substitutions with the archived matcher at a missing step."""

import argparse
from collections import Counter
from functools import lru_cache
from itertools import permutations, product
import json
import os
from pathlib import Path
import re
import signal
import sys
from time import monotonic
import unicodedata

from mapper_transfer import Expired, expire, measure
from native_rule_replay import TRANSFER, selected_cases
from native_trace_frontier import POINT, native_result
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

BASE = DOMAIN / "native-trace-frontier"
OUTPUT = DOMAIN / "frontier-rule-check"


def step_points(proof, step):
    statements = {tag: text for tag, text in re.findall(r"^\[([CN]\d+)\] : (.+)$", proof, flags=re.M)}
    for line in proof.split("# Proof:")[1].split("# Appendix")[0].splitlines():
        found = re.match(r"^\d+\. \| .*? =\(.+?\)> (.+) \[(\d+)\]$", line)
        if found:
            statements[found[2]] = found[1]
    labels = [*step["initial_refs"], *map(str, step["parents"])]
    texts = [step["goal"], *(statements[i] for i in labels)]
    return sorted(
        {s.lower() for line in texts for s in re.findall(POINT, unicodedata.normalize("NFKC", line))}
    )


def inspect_rule(state, rule, step, points):
    from newclid.deductors.deductor_interface import check_from_deductors
    from newclid.predicate_types import PredicateArgument
    from newclid.predicates import predicate_from_construction
    from newclid.predicates._index import PredicateType
    from newclid.problem import PredicateConstruction
    from newclid.rule_matching.mapping_matcher import MappingMatcher
    from ddar.engine import SkipDegenerateMapper

    registry = state.symbols.points
    graph = state.graph.hyper_graph
    target = predicate_from_construction(PredicateConstruction(string=step["expression"]), registry)

    @lru_cache(maxsize=None)
    def make(name, args):
        try:
            construct = PredicateConstruction.from_predicate_type_and_args(PredicateType(name), args)
            return predicate_from_construction(construct, registry)
        except (ValueError, KeyError):
            return None

    @lru_cache(maxsize=None)
    def available(fact):
        if fact is None or not fact.check_numerical():
            return False
        if fact in graph:
            return True
        direct = fact.check(state)
        return bool(check_from_deductors(fact, state.deductors, state.symbols) if direct is None else direct)

    if target is None:
        raise ValueError("Invalid selected predicate")
    result = dict(
        target=str(target),
        already_available=available(target),
        points=points,
        candidates=0,
        inspected=0,
        valid=None,
        closest=None,
        matcher=None,
        rule_premises=list(rule.premises_txt),
        rule_conclusions=list(rule.conclusions_txt),
    )
    if result["already_available"]:
        return result
    original_size = len(graph)
    _, *args = step["expression"].split()
    goal_values = tuple(x for x in args if x[0].isalpha())
    constants = {
        x: PredicateArgument(x)
        for part in rule.premises + rule.conclusions
        for x in part.variables
        if not x[0].isalpha()
    }
    point_values = tuple(PredicateArgument(p) for p in points)
    variables = sorted(
        {x for part in rule.premises + rule.conclusions for x in part.variables if x[0].isalpha()}
    )

    def substitutions():
        seen = set()
        for part in rule.conclusions:
            slots = [v for v in part.variables if v[0].isalpha()]
            if str(part.name) != step["expression"].split()[0] or len(slots) != len(goal_values):
                continue
            for values in sorted(set(permutations(goal_values))):
                mapping = dict(constants)
                for var, value in zip(slots, values, strict=True):
                    mapping[var] = PredicateArgument(value)
                if any(mapping[v] != x for v, x in zip(slots, values, strict=True)):
                    continue
                if make(part.name, tuple(mapping[v] for v in part.variables)) != target:
                    continue
                free = [v for v in variables if v not in mapping]
                for extra in product(point_values, repeat=len(free)):
                    fused = mapping | dict(zip(free, extra, strict=True))
                    key = tuple(fused[v] for v in variables)
                    if key not in seen:
                        seen.add(key)
                        yield fused

    best = None
    signal.alarm(15)
    try:
        for mapping in substitutions():
            result["candidates"] += 1
            tested = [make(part.name, tuple(mapping[v] for v in part.variables)) for part in rule.premises]
            if any(fact is None for fact in tested):
                continue
            result["inspected"] += 1
            missing = [str(f) for f in tested if not available(f)]
            if best is None or len(missing) < best:
                best = len(missing)
                result["closest"] = dict(mapping=mapping, missing=missing, premises=list(map(str, tested)))
            if not missing:
                result["valid"] = dict(mapping=mapping, premises=list(map(str, tested)))
                break
        result["explicit_status"] = "witness" if result["valid"] else "exhausted"
    except Expired:
        result["explicit_status"] = "time_limit"
    finally:
        signal.alarm(0)
    if original_size != len(graph):
        raise ValueError("Explicit substitution search changed stored graph membership")
    signal.alarm(15)
    try:
        derived = MappingMatcher(SkipDegenerateMapper()).match_theorem(rule, state)
        matched = [j for j in derived if j.predicate == target]
        result["matcher"] = dict(
            outcome="returned",
            total=len(derived),
            matched=len(matched),
            premises=[list(map(str, j.premises)) for j in matched],
        )
    except Expired:
        result["matcher"] = {"outcome": "time_limit"}
    except Exception as e:
        result["matcher"] = {"outcome": "exception", "exception": f"{type(e).__name__}: {str(e)[:180]}"}
    finally:
        signal.alarm(0)
    result["graph_sizes"] = [original_size, len(graph)]
    return result


def one(lane, name, checkout):
    plan = dict(read(TRANSFER), cpu_affinity=[5 + 4 * lane])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    frozen_solver(checkout, "original", plan)
    from ddar.engine import build_solver, prepare_rule
    from ddar.rule_config import DDARConfig, RULES_BY_ID
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    case = selected_cases()[name]
    base = read(BASE / "records" / (name + ".json"))["result"]
    step = base["steps"][base["frontier"][0]]
    r = step["rule"].split()[0]
    cfg = DDARConfig.from_json(checkout / "ddar/configs/domains/full.json")
    if r not in cfg.rule_ids():
        raise ValueError("The analyzed rule is absent from the domain")
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(case["text"]).build()
    solver = build_solver(setup, cfg, seed=0)
    signal.signal(signal.SIGALRM, expire)
    started = monotonic()
    signal.alarm(60)
    try:
        outcome = "goal_reached" if solver.run() else "saturated"
    except Expired:
        outcome = "time_limit"
    except Exception as e:
        outcome = f"{type(e).__name__}: {str(e)[:140]}"
    finally:
        signal.alarm(0)
    elapsed = round(monotonic() - started, 3)
    check = inspect_rule(
        solver.proof_state, prepare_rule(RULES_BY_ID[r]), step, step_points(native_result(name, case), step)
    )
    return dict(outcome=outcome, elapsed_s=elapsed, rule=r, step=step["step"], check=check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    args = parser.parse_args()
    if args.one:
        print(json.dumps(one(args.lane, args.one, args.checkout.resolve()), ensure_ascii=False))
        return
    cases = {}
    for idx, (name, _) in enumerate(selected_cases().items()):
        lane = idx % 2
        if args.lane is not None and args.lane != lane:
            continue
        source = BASE / "records" / (name + ".json")
        if not read(source)["result"].get("frontier"):
            continue
        path = OUTPUT / "records" / (name + ".json")
        inputs = dict(
            name=name,
            cpu=5 + 4 * lane,
            state_sha256=digest(source),
            code_sha256=digest(Path(__file__)),
            protocol_sha256=digest(OUTPUT / "protocol.md"),
        )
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
            write(path, dict(inputs=inputs, result=result, peak_mib=round(peak / 1024**2, 2)))
        row = read(path)
        if row["inputs"] != inputs:
            raise ValueError(path)
        c = row["result"].get("check", {})
        if c.get("already_available"):
            status = "already_available"
        elif c.get("matcher", {}).get("matched"):
            status = "ordinary_matcher_generates_target"
        elif c.get("valid") and c.get("matcher", {}).get("outcome") == "returned":
            status = "valid_mapping_omitted_by_matcher"
        elif c.get("valid"):
            status = "valid_mapping_matcher_unresolved"
        elif not c:
            status = row["result"]["outcome"]
        elif c.get("explicit_status") == "time_limit" or c.get("matcher", {}).get("outcome") != "returned":
            status = "inspection_censored_or_error"
        else:
            status = "no_valid_mapping_among_cited_points"
        cases[name] = dict(status=status, rule=row["result"].get("rule"), sha256=digest(path))
        if args.lane is not None:
            print(name, status, flush=True)
    if args.lane is None:
        write(
            OUTPUT / "summary.json",
            dict(counts=dict(Counter(r["status"] for r in cases.values())), cases=cases),
        )


if __name__ == "__main__":
    main()
