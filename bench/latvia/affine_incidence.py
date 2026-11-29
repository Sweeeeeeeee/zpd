"""Find exact signed-area certificates directly from affine construction clauses."""
from pathlib import Path

import sympy as sp

from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, write

NAME = "latvia/national/1984-85_35/extra/grade08-09/p4"
OUTPUT = DOMAIN / "affine-incidence"


def determinant(a, b, c):
    u, v = b-a, c-a
    return sp.expand(u[0]*v[1] - u[1]*v[0])


def encode(text, origin=None):
    construction, goal = text.split("?")
    points, equations = {}, {}

    def fresh(name):
        if name in points:
            raise ValueError(f"Redefined point {name}")
        points[name] = sp.zeros(2,1) if name == origin else sp.Matrix(sp.symbols(f"{name}_x {name}_y"))

    for group in construction.split(";"):
        names, definitions = group.split("=")
        names = names.strip().split()
        for definition in definitions.split(","):
            op, *args = definition.split()
            if op == "quadrangle" and args == names:
                for name in names:
                    fresh(name)
                continue
            name, left, right = args
            if names != [name]:
                raise ValueError(definition)
            if op == "on_line":
                if name not in points:
                    fresh(name)
                equations[definition.strip()] = determinant(points[name], points[left], points[right])
            elif op in ("midpoint", "mirror") and name not in points:
                points[name] = ((points[left]+points[right])/2 if op == "midpoint" else 2*points[right]-points[left])
            else:
                raise ValueError(definition)
    op, *names = goal.split()
    if op != "coll" or len(names) != 3:
        raise ValueError(goal)
    return equations, determinant(*(points[name] for name in names))


def certify(equations, goal):
    scalars = sorted(set().union(*(p.free_symbols for p in [goal, *equations.values()])), key=str)
    polynomials = [sp.Poly(p, *scalars) for p in [*equations.values(), goal]]
    monomials = sorted(set().union(*(p.monoms() for p in polynomials)))
    matrix = sp.Matrix([[p.coeff_monomial(term) for p in polynomials] for term in monomials])
    coeffs, target = matrix[:, :-1], matrix[:, -1]
    solutions = sp.linsolve((coeffs, target))
    if solutions == sp.EmptySet:
        return dict(in_span=False, hypothesis_rank=coeffs.rank(), augmented_rank=matrix.rank())
    weights, = solutions
    if any(w.free_symbols for w in weights):
        weights = [w.subs({s: 0 for s in w.free_symbols}) for w in weights]
    residual = sp.expand(goal - sum(w*v for w,v in zip(weights, equations.values())))
    if residual != 0:
        raise ValueError("Nonzero certificate residual")
    return dict(in_span=True, weights={key:str(w) for key,w in zip(equations,weights)}, residual=str(residual))


def main():
    source = REPO / "problems/latvia/geometry_translated" / (NAME.removeprefix("latvia/")+".txt")
    text, = [s.strip() for s in source.read_text().splitlines() if s.strip() and not s.startswith("#")]
    hypotheses, goal = encode(text)
    full = certify(hypotheses, goal)
    shifted = certify(*encode(text, origin="o"))
    controls = {key:certify({k:v for k,v in hypotheses.items() if key!=k},goal) for key in hypotheses}
    changed_text = text.split("?")[0]+"? coll e e1 b"
    changed = certify(*encode(changed_text))
    if not (full["in_span"] and shifted["in_span"]) or changed["in_span"] or any(c["in_span"] for c in controls.values()):
        raise ValueError("Certificate controls differ from the specified expectations")
    result = dict(name=NAME, input_sha256=digest(source), text=text, method_sha256=digest(Path(__file__)),
                  protocol_sha256=digest(OUTPUT/"protocol.md"), goal=str(goal),
                  hypotheses={k:str(v) for k,v in hypotheses.items()}, certificate=full, translated=shifted,
                  omissions=controls, altered_goal=dict(text=changed_text, **changed))
    write(OUTPUT/"certificate.json",result)
    print(full)


if __name__=="__main__":
    main()
