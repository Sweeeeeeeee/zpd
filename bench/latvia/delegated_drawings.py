"""Check the printed domains of the six presampled translations on fresh drawings."""
import logging
from importlib.metadata import version
from itertools import combinations
from math import pi
from pathlib import Path

from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder

from bench.latvia.human_review import load_cases
from bench.latvia.pending_drawings import acute, angle, strict_segment, turn
from bench.latvia.pilot_source_conditions import polygon
from bench.latvia.python_midpoint_control import REPO, digest, write
from bench.latvia.translation_status import problem_line

OUT = REPO / "results/latvia-audit/delegated-review/source-drawings.json"
TOL = 1e-6


def separated(points):
    return all(abs(a - b) > TOL for a, b in combinations(points, 2))


def cross(a, b):
    return (a.conjugate() * b).imag


def simple_quad(p):
    a, b, c, d = p
    if not separated(p) or any(abs(turn(x, y, z)) <= TOL for x, y, z in combinations(p, 3)):
        return False

    def intersect(x, y, z, w):
        return turn(x, y, z) * turn(x, y, w) < 0 and turn(z, w, x) * turn(z, w, y) < 0
    return not (intersect(a, b, c, d) or intersect(b, c, d, a))


def conditions(name, p):
    def pts(names):
        return [p[k] for k in names]

    if "2021-22" in name:
        a, b, c, d, m, n, o = pts("abcdmno")
        normals = [d-a, c-b, n-m]
        return dict(simple_quadrilateral=simple_quad([a,b,c,d]),
                    bisectors_defined=all(abs(v) > TOL for v in normals),
                    unique_intersection=any(abs(cross(x,y)) > TOL for x,y in combinations(normals,2)),
                    common_point=all(abs(abs(o-x)-abs(o-y)) < TOL for x,y in [(a,d),(b,c),(m,n)]))
    if "1987-88" in name:
        return dict(convex=polygon(pts("abcd")),
                    no_three_midpoints_collinear=all(abs(turn(*triple)) > TOL for triple in combinations(pts("mnpk"),3)))
    if "2008-09" in name:
        return dict(acute=acute(*pts("abc")))
    if "2007-08" in name:
        return dict(convex_trapezoid=polygon(pts("abcd")), E_on_AB=strict_segment(*pts("eab")),
                    H_on_CE=strict_segment(*pts("hce")))
    if "2025_bw" in name:
        a,b,c,o,m,d,h,i = pts("abcomdhi")
        return dict(open_minor_arc=turn(b,c,a)*turn(b,c,o) < -TOL and turn(b,c,m)*turn(b,c,o) < -TOL,
                    angle_120=abs(angle(b,a,c)-2*pi/3) < TOL,
                    second_intersection=abs(d-m) > TOL,
                    lines_defined=abs(a-d) > TOL and abs(h-i) > TOL)
    if "2015-16" in name:
        return dict(convex=polygon(pts("abcd")), E_inside_diagonals=all(strict_segment(*pts(t)) for t in ["eac","ebd"]),
                    F_distinct_from_E=abs(p["e"]-p["f"]) > TOL)
    raise ValueError(name)


def main():
    logging.disable(logging.WARNING)
    cases, _ = load_cases()
    rows = {}
    for name, entry in cases.items():
        if "audit" not in entry.purposes:
            continue
        form = JGEXFormulation.from_text(problem_line(entry.audit_file))
        bare = JGEXFormulation(name="domain-check", setup_clauses=form.setup_clauses, goals=())
        draws = []
        for seed in range(320,384):
            try:
                fig = JGEXProblemBuilder(rng=seed).with_problem(bare).build(max_attempts_to_satisfy_goals_numerically=1)
            except ValueError:
                draws.append(dict(seed=seed, built=False))
                continue
            points = {q.name: complex(q.num.x,q.num.y) for q in fig.points}
            draws.append(dict(seed=seed,built=True,checks=conditions(name,points)))
        built = [r["checks"] for r in draws if r["built"]]
        rows[name] = dict(input_sha256=digest(entry.audit_file), attempted=len(draws), built=len(built),
                          passing_all=sum(all(checks.values()) for checks in built),
                          failed={k:sum(not checks[k] for checks in built) for k in built[0]} if built else {},
                          draws=draws)
        print(name, len(built), rows[name]["passing_all"], flush=True)
    write(OUT,dict(newclid=version("newclid"), tolerance=TOL, seed_range_inclusive=[320,383],
                   driver_sha256=digest(Path(__file__)), cases=rows))


if __name__ == "__main__":
    main()
