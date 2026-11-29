"""Reconstruct circular AR line justifications on the 2007–08 auxiliary figure."""

import argparse
from itertools import combinations
import os
import signal
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.justifications.justification import Assumption, DirectConsequence, justify_dependency
from newclid.deductors.deductor_interface import ARDeduction
from bench.latvia.python_midpoint_control import REPO, digest, read, write
from bench.latvia.sas_ratio_matching import checked_proof, make_predicate
from bench.latvia.trapezoid_trace import NATIVE, OUTPUT, expire
from ddar.engine import build_solver
from ddar.rule_config import DDARConfig


def collinear_components(assumptions):
    groups = []
    for p in assumptions:
        tokens = [p.predicate_type.value, *map(str, p.to_tokens())]
        if tokens[0] == "coll":
            groups.append((set(tokens[1:]), {p}))
    changed = True
    while changed:
        changed = False
        for i, j in combinations(range(len(groups)), 2):
            a, why = groups[i]
            b, other = groups[j]
            if len(a & b) >= 2:
                groups[i] = (a | b, why | other)
                groups.pop(j)
                changed = True
                break
    return groups


def recover(state, target, groups, assumptions):
    graph = state.graph.hyper_graph
    parts = [target.predicate_type.value, *map(str, target.to_tokens())]
    if parts[0] not in ("perp", "para"):
        raise ValueError(f"Unsupported circular fact {target}: {parts}")
    endpoints = (set(parts[1:3]), set(parts[3:5]))

    def line_reason(one, two):
        if one == two:
            return set()
        return next((why for points, why in groups if (one | two) <= points), None)

    candidates = []
    if parts[0] == "para":
        reasons = line_reason(*endpoints)
        if reasons is not None:
            candidates.append(reasons)
    for premise in assumptions:
        ref = [premise.predicate_type.value, *map(str, premise.to_tokens())]
        if ref[0] != parts[0] or target == premise:
            continue
        other = (set(ref[1:3]), set(ref[3:5]))
        for first, second in (other, other[::-1]):
            left = line_reason(endpoints[0], first)
            right = line_reason(endpoints[1], second)
            if left is not None and right is not None:
                candidates.append(left | right | {premise})
    if not candidates:
        raise ValueError(f"No input establishes {target}")
    given = min(candidates, key=lambda x: (len(x), sorted(map(str, x))))
    points = sorted(set().union(*endpoints, *[set(map(str, p.to_tokens())) for p in given]))
    distinct = [make_predicate(state, f"diff {i} {j}") for i, j in combinations(points, 2)]
    if not all(x.check_numerical() for x in distinct):
        raise ValueError("A line substitution involves coincident points")
    premises = tuple(sorted(given, key=str)) + tuple(distinct)
    old = graph.get(target)
    if not isinstance(old, ARDeduction):
        raise ValueError("Expected a circular algebraic deduction")
    old_premises = justify_dependency(old, state)
    graph[target] = DirectConsequence(predicate=target, premises=premises)
    return dict(
        fact=str(target),
        previous_premises=list(map(str, old_premises)),
        verified_assumptions=sorted(map(str, given)),
        drawing_distinctness=list(map(str, distinct)),
    )


def reconstruct(seed=0, seconds=240):
    native = read(NATIVE)
    cfg = DDARConfig.from_json(REPO / "ddar/configs/domains/full.json")
    labels = native["cells"]["m"]["rules_in_proof"]
    cfg.enabled_rules = [r for r in cfg.rule_ids() if r in labels]
    text = native["inputs"]["texts"]["m"]
    setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(text).build()
    solver = build_solver(setup, cfg, seed=seed)
    state = solver.proof_state
    assumptions = {p for p, j in state.graph.hyper_graph.items() if isinstance(j, Assumption)}
    groups = collinear_components(assumptions)
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(seconds)
    try:
        if not solver.run():
            raise ValueError("The restricted search saturated")
    finally:
        signal.alarm(0)
    edits = []
    for _ in range(32):
        proof, error = checked_proof(solver)
        if proof:
            if "AD = AH : Proved" not in proof or "r19 Hypotenuse" not in proof:
                raise ValueError("Unexpected target transcript")
            return dict(
                proof=proof,
                rebuilt=edits,
                source_sha256=digest(NATIVE),
                seed=seed,
                rules=cfg.rule_ids(),
                engine_sha256=digest(REPO / "ddar/engine.py"),
                search_limit_s=seconds,
                initial_assumptions=sorted(map(str, assumptions)),
                cpu=sorted(os.sched_getaffinity(0)),
            )
        if not error or not error.startswith("Traceback cycle: "):
            raise ValueError(error)
        names = error.removeprefix("Traceback cycle: ").split(" -> ")
        if len(set(names)) != 1:
            raise ValueError(error)
        (fact,) = [p for p in state.graph.hyper_graph if str(p) == names[0]]
        edits.append(recover(state, fact, groups, assumptions))
        print("Reconstructed", fact, flush=True)
    raise ValueError("Unexpected number of circular justifications")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--seconds", type=int, default=240)
    args = parser.parse_args()
    result = reconstruct(args.seed, args.seconds)
    write(OUTPUT / f"reconstructed-{args.seed}.json", result)
    print("Rendered acyclic transcript with", len(result["rebuilt"]), "line substitutions")
