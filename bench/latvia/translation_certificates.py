"""Exact identities and fresh source-conditioned drawings for the translation decisions."""

import argparse
from pathlib import Path
from math import pi
import sympy as sp

from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.jgex.formulation import JGEXFormulation
from bench.latvia.pending_drawings import (
    WORK,
    angle,
    exterior_isosceles,
    ordered_cyclic_quadrilateral,
    squares,
    turn,
)
from bench.latvia.python_midpoint_control import REPO, digest, write
from bench.latvia.translation_status import problem_line

OUTPUT = REPO / "results/latvia-audit/translation-adjudication/evidence.json"


def dot(x, y):
    return (x.T * y)[0]


def exact():
    x, y, u, v, t = sp.symbols("x y u v t", real=True)
    b, e = sp.Matrix([x, y]), sp.Matrix([u, v])
    rot = sp.Matrix([[0, -1], [1, 0]])
    cm, dg = (b + e) / 2, -rot * (b + e)
    a, c = b, e
    km, kn = (t * rot * a - c) / 2, (-rot * c / t - a) / 2
    # Oriented convex ABCD, AD normalized to one. S=sin(A) and T=sin(D).
    s, h, ab = sp.symbols("S T AB", positive=True)
    position = h / (s + h)
    abdist = position * s
    dcdist = (1 - position) * h
    bcdist = (1 - position) * ab * h + position * (1 - ab) * s
    # O is between each pair of opposite vertices. The radial coefficients
    # are negative. Independent directions let us divide out each determinant.
    d, k, f = sp.symbols("d k f", real=True)
    det = lambda U, V: sp.det(sp.Matrix.hstack(U, V))
    # Ceva and the powers of B,C in a circle meeting BC at distinct M,L.
    aa, bb, cc, m = sp.symbols("a b c m", positive=True)
    n = cc - aa**2 * m / (bb + cc)
    ak = bb - aa**2 * (1 - m) / (bb + cc)
    ceva = n / (cc - n) * m / (1 - m) * (bb - ak) / ak
    proj = (aa**2 + cc**2 - bb**2) / (2 * aa**2)
    residuals = {
        "squares_perpendicular": dot(cm, dg),
        "squares_twice_length": 4 * dot(cm, cm) - dot(dg, dg),
        "exterior_supplementary_perpendicular": dot(km, kn),
        "exterior_quarter_turn_vector": sum(z * z for z in (kn - rot * km / t)),
        "ordered_cyclic_equal_outer_distances": abdist - dcdist,
        "ordered_cyclic_distance_to_BC": bcdist - abdist,
        "hexagon_AB_DE_parallel_coefficient": det(e - b, k * e - d * b) - (d - k) * det(b, e),
        "hexagon_CD_FA_parallel_coefficient": det(d * b - e, b - f * e) - (1 - d * f) * det(b, e),
        "ceva_equals_AN_over_AK": ceva - n / ak,
        "equal_radial_lengths_imply_projection": n - ak + 2 * aa**2 * (m - proj) / (bb + cc),
    }
    values = {key: str(sp.factor(val)) for key, val in residuals.items()}
    if any(val != "0" for val in values.values()):
        raise ValueError(values)
    # Printed right angle at N fails on an exact exterior configuration.
    B = sp.Matrix([0, 0])
    A = sp.Matrix([1, 0])
    C = sp.Matrix([0, 1])
    M = (A - rot * A) / 2
    N = (C + rot * C) / 2
    K = (A + C) / 2
    square_cm = sp.Matrix([1, -2])
    square_cd = sp.Matrix([0, 2])
    wrong = {
        "square_M_dot_CD": str(dot(square_cm, square_cd)),
        "square_four_CM_squared_minus_CD_squared": str(
            4 * dot(square_cm, square_cm) - dot(square_cd, square_cd)
        ),
        "printed_MNK_dot": str(dot(M - N, K - N)),
        "corrected_MKN_dot": str(dot(M - K, N - K)),
        "AMB_exterior_product": str(det(A - B, M - B) * det(A - B, C - B)),
        "BNC_exterior_product": str(det(C - B, N - B) * det(C - B, A - B)),
    }
    if wrong != {
        "square_M_dot_CD": "-4",
        "square_four_CM_squared_minus_CD_squared": "16",
        "printed_MNK_dot": "1",
        "corrected_MKN_dot": "0",
        "AMB_exterior_product": "-1/2",
        "BNC_exterior_product": "-1/2",
    }:
        raise ValueError(wrong)
    return dict(residuals=values, exact_examples=wrong)


def evaluate(name, predicate):
    path = WORK / "A" / (name + ".txt")
    form = JGEXFormulation.from_text(problem_line(path))
    neutral = JGEXFormulation(name="source-conditions", setup_clauses=form.setup_clauses, goals=())
    rows = []
    for seed in range(32, 160):
        try:
            setup = (
                JGEXProblemBuilder(rng=seed)
                .with_problem(neutral)
                .build(max_attempts_to_satisfy_goals_numerically=1)
            )
        except ValueError:
            rows.append(dict(seed=seed, built=False))
            continue
        p = {p.name: complex(p.num.x, p.num.y) for p in setup.points}
        separated = all(
            abs(a - b) > 1.0e-6 for i, a in enumerate(p.values()) for b in list(p.values())[i + 1 :]
        )
        source_holds, corrected, printed = predicate(p)
        rows.append(
            dict(
                seed=seed,
                built=True,
                separated=separated,
                source_conditions=bool(source_holds),
                solution_goal=bool(corrected),
                printed_goal=bool(printed),
            )
        )
    eligible = [r for r in rows if r.get("separated") and r["source_conditions"]]
    return dict(
        translation_sha256=digest(path),
        attempted=len(rows),
        built=sum(r["built"] for r in rows),
        source_eligible=len(eligible),
        solution_pass=sum(r["solution_goal"] for r in eligible),
        printed_pass=sum(r["printed_goal"] for r in eligible),
        rows=rows,
    )


def square_guard(p):
    c, b, d, e, g, a, f, m = (p[k] for k in "cbdegafm")
    q = squares(p)
    close = lambda x: abs(x) < 1.0e-6
    orient = turn(a, b, c) * turn(c, e, f) > 0
    given = (
        close(abs(b - c) - abs(d - c))
        and close(((b - c).conjugate() * (d - c)).real)
        and close(a - (b + d - c))
        and close(abs(e - c) - abs(g - c))
        and close(((e - c).conjugate() * (g - c)).real)
        and close(f - (e + g - c))
        and close(m - (b + e) / 2)
    )
    return (
        given and orient,
        q["CM_perpendicular_DG"] and q["CM_half_DG"],
        q["CM_perpendicular_CD"] and q["CM_half_CD"],
    )


def apex_guard(p):
    q = exterior_isosceles(p)
    a, b, c, m, n, k = (p[x] for x in "abcmnk")
    given = (
        abs(abs(a - m) - abs(b - m)) < 1.0e-6
        and abs(abs(b - n) - abs(c - n)) < 1.0e-6
        and abs(k - (a + c) / 2) < 1.0e-6
    )
    return (
        given and q["both_apices_exterior"] and q["apex_angle_sum_180"],
        q["corrected_MKN_right"],
        q["printed_MNK_right"],
    )


def cyclic_guard(p):
    a, b, c, d, x = (p[k] for k in "abcdx")
    q = ordered_cyclic_quadrilateral(p)
    inscribed = abs(angle(a, b, c) + angle(c, d, a) - pi) < 1.0e-6
    length = abs(abs(a - b) + abs(c - d) - abs(a - d)) < 1.0e-6
    # Verify both internal bisector rays before testing intersection with AD.
    internal = abs(angle(a, b, x) - angle(x, b, c)) < 1.0e-6 and abs(angle(b, c, x) - angle(x, c, d)) < 1.0e-6
    return q["convex_ABCD"] and inscribed and length and internal, q["X_inside_AD"], q["X_inside_AD"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    cases = {
        "national/1979-80_30/grade09/p4": square_guard,
        "open/2001-02_29/grade12/p3": apex_guard,
        "national/2024-25_75/grade12/p2": cyclic_guard,
    }
    data = dict(exact=exact(), newclid_seeds=[32, 159], cases={n: evaluate(n, f) for n, f in cases.items()})
    write(args.output, data)
    for name, r in data["cases"].items():
        print(name, r["built"], r["source_eligible"], r["solution_pass"], r["printed_pass"])


if __name__ == "__main__":
    main()
