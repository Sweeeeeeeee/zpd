"""Check source-specific pilot conditions on new, goal-blind Newclid drawings."""

import argparse
import json
import logging
from math import pi
from pathlib import Path
from itertools import combinations
from importlib.metadata import version

from newclid.api import GeometricSolverBuilder, PythonDefault
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction
from bench.latvia.pending_drawings import acute, angle, consistent_turns, strict_segment, turn
from bench.latvia.python_midpoint_control import REPO, digest, write
from bench.latvia.translation_status import GT, WORK, problem_line

PILOT = REPO / "results/latvia-domains/pilot/summary.json"
OUTPUT = REPO / "results/latvia-audit/translation-adjudication/pilot-drawings.json"
TOL = 1.0e-6


def polygon(points):
    n = len(points)
    return consistent_turns(
        [turn(points[i], points[(i + 1) % n], points[(i + 2) % n]) for i in range(n)]
    ) and all(
        consistent_turns(
            [turn(points[i], points[(i + 1) % n], points[j]) for j in range(n) if j not in {i, (i + 1) % n}]
        )
        for i in range(n)
    )


def scope(name, p):
    if "1993-94" in name:
        a, b, c, d, m, n, k, l, o = [p[k] for k in "abcdmnklo"]
        q = [a, b, c, d]
        return dict(
            convex=polygon(q),
            side_points=all(strict_segment(*args) for args in [(m, a, b), (n, b, c), (k, c, d), (l, d, a)]),
            interior_O=consistent_turns([turn(q[i], q[(i + 1) % 4], o) for i in range(4)]),
        )
    if "2008-09" in name:
        return dict(acute=acute(p["a"], p["b"], p["c"]))
    if "2009-10" in name:
        a, b, c, q, t, k = [p[k] for k in "abcqtk"]
        return dict(
            acute=acute(a, b, c),
            Q_on_side=strict_segment(q, a, c),
            P_on_side=strict_segment(p["p"], a, b),
            tangency=abs(((b - t).conjugate() * (k - t)).real) < TOL,
            equal_AT_BT=abs(abs(a - t) - abs(b - t)) < TOL,
        )
    if "2020-21" in name:
        a, b, c = [p[k] for k in "abc"]
        return dict(
            contact_points_on_sides=all(
                strict_segment(*args) for args in [(p["a1"], b, c), (p["b1"], a, c), (p["c1"], a, b)]
            )
        )
    if "1999-00" in name:
        a, b, c, d = [p[k] for k in "abcd"]
        return dict(acute=acute(a, b, c), D_on_opposite_arc=turn(b, c, d) * turn(b, c, a) < -TOL)
    if "2021-22" in name:
        return dict(convex=polygon([p[k] for k in "abcdef"]))
    if "1975-76" in name:
        return dict(product_defined_as_ratio=min(abs(p["p"] - p[k]) for k in "de") > TOL)
    if "1997-98" in name:
        a, b, c = [p[k] for k in "abc"]
        return dict(acute=acute(a, b, c), ordinary_C_45=abs(angle(b, c, a) - pi / 4) < TOL)
    if "2023_bw" in name:
        a, b, c, t, u, k = [p[k] for k in "abctuk"]
        return dict(
            external_tangent_supports_circle=turn(t, u, b) * turn(t, u, c) > TOL,
            perpendicular_bisector_lines=abs(((u - t).conjugate() * (k - a)).real) < TOL,
            K_on_side=strict_segment(k, b, c),
            internal_bisector=abs(angle(b, a, k) - angle(k, a, c)) < TOL,
        )
    if "2024_imo" in name:
        a, b, c, h, s, q, d, o = [p[k] for k in ("a", "b", "c", "p", "s", "q", "d", "o")]
        return dict(
            AC_gt_BC=abs(a - c) > abs(b - c) + TOL,
            P_on_side=strict_segment(h, a, c),
            ray_order_D=strict_segment(h, b, d),
            order_SPQ=strict_segment(h, s, q),
            PQ_radius=abs(abs(h - q) - abs(o - a)) < TOL,
        )
    raise ValueError(name)


def case(entry):
    name = entry["name"]
    rel = name.removeprefix("latvia/") + ".txt"
    path = GT / rel if entry["in_frozen_scan"] else WORK / "B" / rel
    form = JGEXFormulation.from_text(problem_line(path))
    bare = JGEXFormulation(name="source-check", setup_clauses=form.setup_clauses, goals=())
    rows = []
    for seed in range(160, 288):
        try:
            setup = (
                JGEXProblemBuilder(rng=seed)
                .with_problem(bare)
                .build(max_attempts_to_satisfy_goals_numerically=1)
            )
        except ValueError:
            rows.append(dict(seed=seed, built=False))
            continue
        state = GeometricSolverBuilder(rng=seed, api_default=PythonDefault()).build(setup).proof_state
        points = {a.name: complex(a.num.x, a.num.y) for a in setup.points}
        separated = all(abs(a - b) > TOL for a, b in combinations(points.values(), 2))
        conditions = scope(name, points) if separated else {}
        goals = [predicate_from_construction(g, state.symbols.points) for g in form.goals]
        if None in goals:
            raise ValueError(name)
        rows.append(
            dict(
                seed=seed,
                built=True,
                separated=separated,
                scope=conditions,
                encoded_goals=all(g.check_numerical() for g in goals),
            )
        )
    valid = [r for r in rows if r.get("separated") and r["scope"] and all(r["scope"].values())]
    return dict(
        name=name,
        source=str(path.relative_to(REPO)),
        source_sha256=digest(path),
        built=sum(r["built"] for r in rows),
        separated=sum(r.get("separated", False) for r in rows),
        eligible=len(valid),
        goals_on_eligible=sum(r["encoded_goals"] for r in valid),
        goal_failures_all=sum(r.get("encoded_goals") is False for r in rows),
        rows=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    entries = json.loads(PILOT.read_text())["pilot_members"]
    if len(entries) != 10 or sum(x["in_frozen_scan"] for x in entries) != 9:
        raise ValueError("Unexpected cohort")
    cases = []
    for e in entries:
        c = case(e)
        print(c["name"], c["built"], c["separated"], c["eligible"], c["goals_on_eligible"], flush=True)
        cases.append(c)
    write(
        args.output,
        dict(
            pilot_sha256=digest(PILOT),
            newclid_version=version("newclid"),
            seeds=[160, 287],
            tolerance=TOL,
            cases=cases,
        ),
    )


if __name__ == "__main__":
    main()
