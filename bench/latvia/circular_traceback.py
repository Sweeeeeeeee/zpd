"""Recover earlier algebra premises in the six cyclic development transcripts."""

import argparse
import json
import logging
import time
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import lcm
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from sympy import Matrix, factorint

from bench.latvia.ar_audit import angle_implication
from ddar.domains import domain_config
from ddar.engine import build_solver
from ddar.rule_config import DDARConfig
from newclid.deductors.deductor_interface import ARCoefficient, ARDeduction, ARPremise
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.justifications.justification import justify_dependency
from newclid.proof_data import proof_justifications_to_proof_data
from newclid.proof_writing import write_proof
from newclid.tools import str_to_fraction


def coeff(positives, negatives):
    row = Counter(positives)
    row.subtract(negatives)
    return {name: value for name, value in row.items() if value}


def equations(predicate):
    op = predicate.predicate_type.value
    args = tuple(str(t) for t in predicate.to_tokens())
    if op == "coll":
        sides = list(combinations(sorted(args), 2))
        return "angle", [(coeff([side], [sides[0]]), Fraction(0)) for side in sides[1:]]
    if op in ("para", "perp", "eqangle", "aconst"):
        pts = args[:-1] if op == "aconst" else args
        lines = [tuple(sorted(p)) for p in zip(pts[::2], pts[1::2], strict=True)]
        if any(a == b for a, b in lines):
            return None
        if op == "eqangle":
            first, second, third, fourth = lines
            return "angle", [(coeff([second, third], [first, fourth]), Fraction(0))]
        first, second = lines
        const = str_to_fraction(args[-1]) % 1 if op == "aconst" else Fraction(op == "perp", 2)
        return "angle", [(coeff([second], [first]), const)]
    if op in ("cong", "eqratio", "rconst", "lconst"):
        pts = args[:-1] if op in ("rconst", "lconst") else args
        lines = [("length", *sorted(p)) for p in zip(pts[::2], pts[1::2], strict=True)]
        if any(a == b for _, a, b in lines):
            return None
        const = str_to_fraction(args[-1]) if op in ("rconst", "lconst") else Fraction(1)
        if const <= 0:
            return None
        powers = Counter(factorint(const.numerator))
        powers.subtract(factorint(const.denominator))
        const_coefficients = {("factor", prime): -power for prime, power in powers.items() if power}
        pos, neg = {"cong": (lines[:1], lines[1:]), "rconst": (lines[:1], lines[1:]),
                    "lconst": (lines, []), "eqratio": (lines[::3], lines[1:3])}[op]
        return "ratio", [({**coeff(pos, neg), **const_coefficients}, Fraction(0))]
    return None


def audit(kind, premises, goal):
    if kind == "angle":
        return angle_implication([*premises, goal]) == "follows"
    keys = sorted(set().union(*(row for row, _ in [*premises, goal])))
    if not keys:
        return True
    rows = Matrix([[row.get(key, 0) for key in keys] for row, _ in [*premises, goal]])
    given = rows[:-1, :]
    lengths = [i for i, key in enumerate(keys) if key[0] == "length"]
    return given[:, lengths].rank() == given.rank() == rows.rank()


def select_support(kind, candidates, goal, *, time_limit=0.4):
    if audit(kind, [], goal):
        return []
    if not candidates:
        return None
    # Keep only the component touching the target's symbols, excluding constants.
    if kind == "angle":
        keys = set(goal[0])
        connected, remaining = [], candidates
        while keys and remaining:
            added, other = [], []
            for item in remaining:
                (added if keys.intersection(item[1][0]) else other).append(item)
            if not added:
                break
            connected.extend(added)
            keys.update(*(row for _, (row, _) in added))
            remaining = other
        candidates = connected
    if not candidates:
        return None
    keys = sorted(set().union(goal[0], *(row for _, (row, _) in candidates)))
    if kind == "angle":
        denominator = lcm(goal[1].denominator, *(rhs.denominator for _, (_, rhs) in candidates))
        cols = [[*(row.get(key, 0) for key in keys), int(-rhs * denominator)] for _, (row, rhs) in candidates]
        cols.append([0] * len(keys) + [denominator])
        target = [*(goal[0].get(key, 0) for key in keys), int(-goal[1] * denominator)]
    else:
        cols = [[row.get(key, 0) for key in keys] for _, (row, _) in candidates]
        target = [goal[0].get(key, 0) for key in keys]
    # Optimization chooses a small witness. Exact implication below decides validity.
    matrix = np.asarray(cols).T
    signed = np.column_stack((matrix, -matrix))
    n = len(cols)
    # Newclid can initialize the shared HiGHS scheduler during proof search.
    # Keep its existing thread setting so this subsequent solve can start.
    result = milp(np.ones(2 * n), integrality=np.ones(2 * n) if kind == "angle" else None,
                  bounds=Bounds(0, np.inf), constraints=LinearConstraint(signed, target, target),
                  options={"time_limit": time_limit})
    if result.x is None:
        return None
    selected = list(dict.fromkeys(source for i, (source, _) in enumerate(candidates)
                                  if abs(result.x[i] - result.x[i + n]) > 1e-7))
    if audit(kind, [row for source, row in candidates if source in selected], goal):
        return selected
    return None


def recover_data(state, *, seconds=15, explain_failures=True):
    deadline = time.monotonic() + seconds
    # Materialize requested goals before freezing the order of native deductions.
    for goal in state.goals:
        state.justify(goal)
    graph = dict(state.graph.hyper_graph)
    order = {fact: i for i, fact in enumerate(graph)}
    rows = []
    for fact in graph:
        if time.monotonic() >= deadline:
            return None, {"success": False, "graph_size": len(graph), "reason": "Recovery time limit."}
        if result := equations(fact):
            kind, equations_for_fact = result
            rows.extend((fact, kind, row) for row in equations_for_fact)
    good = {}
    failures = {}
    active = set()
    checked = {}

    def prove(p):
        if p in good:
            return True
        if time.monotonic() >= deadline or p in failures or p in active or p not in graph:
            return False
        active.add(p)
        j = graph[p]
        if isinstance(j, ARDeduction):
            target = equations(p)
            if target is None:
                failures[p] = "unsupported AR target"
            else:
                kind, goals = target
                cited = []
                for goal in goals:
                    all_rows = [(q, row) for q, family, row in rows if family == kind and order[q] < order[p]]
                    witness = None
                    for add_ar in (False, True):
                        pool = [(q, row) for q, row in all_rows
                                if q not in failures and (add_ar or not isinstance(graph[q], ARDeduction))]
                        while (remaining := deadline - time.monotonic()) > 0:
                            witness = select_support(kind, pool, goal, time_limit=min(0.4, remaining))
                            if witness is None:
                                break
                            bad = {q for q in witness if not prove(q)}
                            if not bad:
                                cited.extend(witness)
                                break
                            pool = [(q, row) for q, row in pool if q not in bad and q not in failures]
                        else:
                            witness = None
                        if witness is not None:
                            break
                    if witness is None:
                        reason = f"no earlier witness recovered (prefix {order[p]})"
                        if explain_failures and time.monotonic() < deadline:
                            prefix = [row for _, row in all_rows]
                            if kind == "angle":
                                exact = angle_implication([*prefix, goal])
                            else:
                                exact = "follows" if audit(kind, prefix, goal) else "does_not_follow"
                            reason += f", full prefix: {exact}"
                        failures[p] = reason
                        break
                if p not in failures:
                    cited = list(dict.fromkeys(cited))
                    # Confirm the complete selected set independently through the matrix test.
                    cited_rows = [row for q, family, row in rows if q in cited and family == kind]
                    if not all(audit(kind, cited_rows, goal) for goal in goals):
                        failures[p] = f"inconsistent earlier {kind} evidence"
                    else:
                        checked[p] = cited
                        good[p] = ARDeduction(predicate=p, ar_reason=j.ar_reason, ar_premises=tuple(
                            ARPremise(predicate=q, coefficient=ARCoefficient(lhs_terms={}, coeff=Fraction(1)))
                            for q in cited))
        else:
            q = justify_dependency(j, state)
            missing = [x for x in q if order.get(x, len(order)) >= order[p] or not prove(x)]
            if missing:
                failures[p] = "unavailable earlier native premises: " + str([str(x) for x in missing])
            else:
                good[p] = j
        active.remove(p)
        return p in good

    success = all(prove(p) for p in state.goals)
    report = {"graph_size": len(graph), "success": success, "goals": [str(p) for p in state.goals]}
    if not success:
        report["failures"] = [{"at": order[p], "fact": str(p), "reason": reason} for p, reason in failures.items()]
        return None, report
    needed = {}

    def collect(p):
        if p in needed:
            return
        j = good[p]
        for q in justify_dependency(j, state):
            collect(q)
        needed[p] = j

    for p in state.goals:
        collect(p)
    data = proof_justifications_to_proof_data(proof_justifications=needed.values(), proof_state=state,
                                             goal_is_proven=dict.fromkeys(state.goals, True))
    report.update(algebra=[{"fact": str(p), "order": order[p],
                  "premises": [{"fact": str(q), "order": order[q]} for q in checked[p]]}
                  for p in needed if p in checked], numerical_checks=len(data.numerical_checks),
                  steps=len(data.proof_steps))
    return data, report


def recover(state):
    data, report = recover_data(state)
    if data is not None:
        report["proof"] = write_proof(data)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="the saved development extraction review")
    parser.add_argument("output", type=Path, help="a new JSON file for the recovered transcripts")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("The output must be a new file.")
    cases = json.loads(args.archive.read_text(encoding="utf-8"))["inputs"]
    config = DDARConfig.from_dict(domain_config("circles", "all"))
    logging.disable(logging.WARNING)
    results = []
    for case in cases:
        started = time.monotonic()
        setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(case["input"]).build()
        solver = build_solver(setup, config, 0)
        if not solver.run():
            raise RuntimeError(f"Deduction did not reach the archived goal for {case['id']}.")
        report = recover(solver.proof_state)
        results.append({"id": case["id"], "input": case["input"], **report})
        print(case["id"], report["success"], report.get("steps"), round(time.monotonic() - started, 2), flush=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)
        file.write("\n")


if __name__ == "__main__":
    main()
