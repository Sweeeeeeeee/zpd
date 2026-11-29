"""Exact certificates for three contextual gaps in the 1998–99 grade 12 transcript."""
import argparse
import hashlib
import json
from pathlib import Path

import sympy as sp

CASE = "latvia/national/1998-99_49/grade12/p2"
TARGETS = {4: "∠(AT,AZ) = ∠(MO₂,O₂Z)", 14: "∠(BX,BY) = ∠(O₁X,MO₁)", 18: "XY = TZ"}


def certificates(audit):
    proof, = audit["cases"][CASE]["distinct_proofs"].values()
    for i, target in TARGETS.items():
        row, = [r for r in proof if r["step"] == i]
        if row["goal"] != target or row["outcome"] != "needs_context":
            raise ValueError(f"Unexpected printed target for step {i}")
    m, h, x, y = sp.symbols("m h x y", real=True)
    plus, minus, vertex = m + sp.I*h, m - sp.I*h, x + sp.I*y
    circle = x*x + y*y - m*m - h*h

    def phase(first, second):
        return second * sp.conjugate(first)

    # O is the origin and the chord midpoint is real. Roots are m ± ih.
    # Two directed line angles agree modulo pi if their phases have real quotient.
    phase_pairs = {4: (phase(minus-vertex, plus-vertex), phase(-m, plus)),
                   14: (phase(plus-vertex, minus-vertex), phase(plus, -m))}
    result = {}
    for step, (lhs, rhs) in phase_pairs.items():
        polynomial = sp.expand(sp.im(lhs * sp.conjugate(rhs)))
        quotient, remainder = sp.div(polynomial, circle, y)
        off_circle = polynomial.subs({m: 2, h: 1, x: 1, y: 1})
        if remainder != 0 or off_circle == 0:
            raise ValueError("Circle identity or off-circle control failed")
        result[step] = dict(goal=TARGETS[step], circle=str(circle), multiplier=str(quotient),
                            remainder=str(remainder), off_circle_control=str(off_circle))
    # Common points A=(0,a), B=(0,b) put both centers on y=(a+b)/2.
    a, b, u, v, w = sp.symbols("a b u v w", real=True)
    center_y = (a+b)/2

    def half_chord_squared(center_x):
        radius_squared = center_x**2 + (a-center_y)**2
        return radius_squared - ((w-center_x)**2 + (m-center_y)**2)

    difference = sp.factor(half_chord_squared(u) - half_chord_squared(v))
    on_line = difference.subs(w, 0)
    off_line = difference.subs({a: -5, b: 5, m: 1, u: 1, v: 3, w: 1})
    if on_line != 0 or off_line == 0:
        raise ValueError("Common-chord identity or off-line control failed")
    result[18] = dict(goal=TARGETS[18], half_chord_squared_difference=str(difference),
                      on_AB=str(on_line), off_AB_control=str(off_line))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("appendix_audit", type=Path)
    data = parser.parse_args().appendix_audit.read_bytes()
    print(json.dumps(dict(appendix_audit_sha256=hashlib.sha256(data).hexdigest(),
                          certificates=certificates(json.loads(data))), indent=2,ensure_ascii=False))
