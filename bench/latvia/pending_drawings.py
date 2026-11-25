"""Reproduce the coordinate observations in the ten-case pending source review."""

import argparse
import json
import logging
import math
import os
import platform
from importlib.metadata import version
from pathlib import Path

from newclid.api import GeometricSolverBuilder, PythonDefault
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction

from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.translation_status import WORK, problem_line

TOLERANCE = 1e-6


def turn(a, b, c):
    return ((b - a).conjugate() * (c - a)).imag


def strict_segment(point, a, b):
    return (abs(turn(a, b, point)) < TOLERANCE
            and ((point - a).conjugate() * (point - b)).real < -TOLERANCE)


def consistent_turns(turns):
    return min(turns) > TOLERANCE or max(turns) < -TOLERANCE


def acute(a, b, c):
    return all(((u - v).conjugate() * (w - v)).real > TOLERANCE
               for u, v, w in ((a, b, c), (b, c, a), (c, a, b)))


def angle(a, b, c):
    u, v = a - b, c - b
    cosine = (u.conjugate() * v).real / abs(u) / abs(v)
    return math.acos(max(-1.0, min(1.0, cosine)))


def squares(p):
    c, d, g, m = (p[k] for k in "cdgm")
    return {
        "CM_perpendicular_DG": abs(((m - c).conjugate() * (g - d)).real) < TOLERANCE,
        "CM_half_DG": abs(abs(m - c) - abs(g - d) / 2) < TOLERANCE,
        "CM_perpendicular_CD": abs(((m - c).conjugate() * (d - c)).real) < TOLERANCE,
        "CM_half_CD": abs(abs(m - c) - abs(d - c) / 2) < TOLERANCE,
    }


def exterior_isosceles(p):
    a, b, c, m, n, k = (p[key] for key in "abcmnk")
    return {
        "both_apices_exterior": (turn(a, b, m) * turn(a, b, c) < -TOLERANCE
                                 and turn(b, c, n) * turn(b, c, a) < -TOLERANCE),
        "apex_angle_sum_180": abs(angle(a, m, b) + angle(b, n, c) - math.pi) < TOLERANCE,
        "printed_MNK_right": abs(angle(m, n, k) - math.pi / 2) < TOLERANCE,
        "corrected_MKN_right": abs(angle(m, k, n) - math.pi / 2) < TOLERANCE,
    }


def diameter_tangents(p):
    a, b, c, m, n = (p[key] for key in "abcmn")
    return {"ABC_acute": acute(a, b, c), "M_inside_AC": strict_segment(m, a, c),
            "N_inside_BC": strict_segment(n, b, c)}


def baltic_rays(p):
    a, b, c, d, x, y, m, n = (p[key] for key in "abcdxymn")
    return {
        "ABC_acute": acute(a, b, c),
        "D_inside_BC": strict_segment(d, b, c),
        "X_inside_ABC": consistent_turns([turn(a, b, x), turn(b, c, x), turn(c, a, x)]),
        "Y_inside_ABC": consistent_turns([turn(a, b, y), turn(b, c, y), turn(c, a, y)]),
        "X_between_B_and_M": strict_segment(x, b, m),
        "Y_between_C_and_N": strict_segment(y, c, n),
        "XM_equals_AC": abs(abs(x - m) - abs(a - c)) < TOLERANCE,
        "YN_equals_AB": abs(abs(y - n) - abs(a - b)) < TOLERANCE,
        "length_sum_matches": abs(abs(c - d) + abs(a - y) - abs(b - d) - abs(a - x)) < TOLERANCE,
        "X_angle_matches": abs(angle(b, x, a) + angle(a, c, b) - math.pi) < TOLERANCE,
        "Y_angle_matches": abs(angle(c, y, a) + angle(a, b, c) - math.pi) < TOLERANCE,
        "BXM_absolute_error_radians": abs(angle(b, x, m) - math.pi),
        "AM_AN_absolute_distance_difference": abs(abs(a - m) - abs(a - n)),
    }


def acute_tangency(p):
    a, b, c = (p[k] for k in "abc")
    return {"ABC_acute": acute(a, b, c), "AB_equals_AC": abs(abs(a - b) - abs(a - c)) < TOLERANCE}


def ordered_cyclic_quadrilateral(p):
    a, b, c, d, x = (p[key] for key in "abcdx")
    return {
        "convex_ABCD": consistent_turns([turn(a, b, c), turn(b, c, d), turn(c, d, a), turn(d, a, b)]),
        "X_on_line_AD": abs(turn(a, d, x)) < TOLERANCE,
        "X_inside_AD": strict_segment(x, a, d),
    }


CASES = (
    ("national/1979-80_30/grade09/p4", "AB", 32, squares),
    ("open/2001-02_29/grade12/p3", "AB", 32, exterior_isosceles),
    ("national/2005-06_56/grade12/p4", "AB", 32, diameter_tangents),
    ("tst/2024_bw/day2/p9", "A", 12, baltic_rays),
    ("national/2009-10_60/grade11/p3", "B", 32, acute_tangency),
    ("national/2024-25_75/grade12/p2", "A", 32, ordered_cyclic_quadrilateral),
)


def measure_case(name, variant, seeds, predicates):
    path = WORK / variant / f"{name}.txt"
    text = problem_line(path)
    if not text:
        raise ValueError(f"Expected a candidate line for {name} {variant}")
    form = JGEXFormulation.from_text(text)
    if not form.goals:
        raise ValueError(f"Expected encoded goals for {name} {variant}")
    bare = JGEXFormulation(name="official-hypotheses", setup_clauses=form.setup_clauses, goals=())
    checked = {}
    metrics, unbuilt, goal_failures = [], [], []
    for seed in range(seeds):
        try:
            setup = JGEXProblemBuilder(rng=seed).with_problem(bare).build(
                max_attempts_to_satisfy_goals_numerically=1
            )
        except ValueError:
            unbuilt.append(seed)
            continue
        state = GeometricSolverBuilder(rng=seed, api_default=PythonDefault()).build(setup).proof_state
        for goal in form.goals:
            predicate = predicate_from_construction(goal, state.symbols.points)
            if predicate is None or not predicate.check_numerical():
                goal_failures.append(seed)
                break
        coords = {p.name: complex(p.num.x, p.num.y) for p in setup.points}
        values = {"seed": seed}
        for key, value in predicates(coords).items():
            if isinstance(value, bool):
                satisfied = checked.setdefault(key, [])
                if value:
                    satisfied.append(seed)
            else:
                values[key] = round(value, 12)
        if len(values) > 1:
            metrics.append(values)
    return {"study_id": "latvia/" + name, "variant": variant, "path": str(path.relative_to(ROOT)),
            "candidate_sha256": sha256(path), "seeds_attempted": seeds, "unbuilt_seeds": unbuilt,
            "encoded_goal_failure_seeds": goal_failures, "satisfying_seeds": checked,
            **({"coordinate_residuals": metrics} if metrics else {})}


def measure():
    if os.getenv("PYTHONHASHSEED") != "0":
        raise ValueError("Run the pending drawings with PYTHONHASHSEED=0")
    return {
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("newclid", "numpy", "sympy", "pydantic")},
        "tolerance": TOLERANCE,
        "cases": [measure_case(name, variant, seeds, predicates)
                  for name, variants, seeds, predicates in CASES for variant in variants],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    args.output.write_text(json.dumps(measure(), indent=2, allow_nan=False) + "\n")
