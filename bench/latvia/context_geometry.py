"""Audit the remaining angle steps using the complete frozen constructions."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict, deque
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from newclid.deductors.sympy_ar.ar_table import ARTable, SympySymbol
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction
from newclid.symbols.points_registry import PointsRegisty
from sympy import I, Rational, expand, simplify, sqrt, symbols

from bench.latvia.ar_audit import POINT
from bench.latvia.context_followup import (
    STUDY,
    check_implication,
    dependencies,
    direct_term,
    distinct,
    geometry_equations,
    minimal_support,
    term,
    witness,
)
from bench.latvia.proof_catalog import catalog
from bench.latvia.scan import accepted_cases, write_json
from bench.latvia.scan_plan import sha256

SOURCE = STUDY / "context-followup" / "results.json"
DESTINATION = SOURCE.parent / "construction-audit" / "results.json"
MIDPOINT = re.compile(rf"({POINT}) is the midpoint of ({POINT})({POINT})")
CIRCUMCENTER = re.compile(rf"({POINT}) is the circumcenter of the circle ●({POINT})({POINT})({POINT})")
CONGRUENCE = re.compile(rf"({POINT})({POINT}) = ({POINT})({POINT})")
OPEN_CASE = "latvia/open/2001-02_29/grade10/p4"
SCHOOL_CASE = "latvia/school/2001-02_52/grade08/p2"
NUMERICAL_TOLERANCE = 1e-7


def segment(a, b):
    return tuple(sorted((a, b)))


def names_of_segment(a, b):
    return "".join(segment(a, b))


def displayed_fact(predicate, raw):
    statement, primitive = str(predicate), str(raw)
    # Newclid may print either side of a symmetric length equality first.
    # Stabilize this supplementary evidence without editing the frozen trace.
    if match := CONGRUENCE.fullmatch(statement):
        a, b, c, d = match.groups()
        statement = " = ".join(sorted((names_of_segment(a, b), names_of_segment(c, d))))
        a, b, c, d = raw.args
        primitive = "cong " + " ".join(point for endpoints in sorted((segment(a, b), segment(c, d)))
                                       for point in endpoints)
    return statement, primitive


def construct(text, seed=0):
    """Build a drawing with the goal removed before the constructor runs."""
    parsed = JGEXFormulation.from_text(text)
    setup = JGEXFormulation(name="angle-audit", setup_clauses=parsed.setup_clauses, goals=())
    builder = JGEXProblemBuilder(rng=seed).with_problem(setup)
    diagram = builder.build()
    return builder, diagram


def construction_facts(text):
    builder, diagram = construct(text)
    points = PointsRegisty()
    for point in diagram.points:
        points.add_point(point)
    result = {}
    for clause_index, (clause, consequences) in enumerate(builder.clauses_consequences.items(), 1):
        for source, actual in zip(clause.constructions, consequences.construction_consequences, strict=True):
            for raw in actual.to_assumptions():
                predicate = predicate_from_construction(raw, points)
                if predicate is None:
                    raise ValueError(f"Invalid construction predicate {raw}")
                fact, primitive = displayed_fact(predicate, raw)
                result.setdefault(fact, {"predicate": fact, "clause": clause_index,
                                         "constructor": str(source), "primitive": primitive})
    return {f"J{i}": value for i, value in enumerate(result.values(), 1)}


def geometry_term(spelling, premises, rule):
    refs = list(dict.fromkeys(ref for ref, _ in premises))
    source = list(dict.fromkeys(text for _, text in premises))
    return {**term(",".join(refs), " & ".join(source), spelling, rule), "sources": refs}


def shared_triangle_midsegments(midpoints):
    for (m, endpoints, fact), (n, other, next_fact) in combinations(midpoints, 2):
        if len(endpoints & other) == 1 and m != n:
            a, b = sorted(endpoints ^ other)
            yield geometry_term(f"{names_of_segment(m, n)} ∥ {names_of_segment(a, b)}",
                                [fact, next_fact], "midsegment")


class EqualLengths:
    """Keep the input predicates used to link equal segment lengths."""

    def __init__(self):
        self.links = defaultdict(dict)

    def add(self, a, b, premise):
        self.links[a].setdefault(b, premise)
        self.links[b].setdefault(a, premise)

    def groups(self):
        seen = set()
        for seed in self.links:
            if seed in seen:
                continue
            group, pending = set(), [seed]
            while pending:
                current = pending.pop()
                if current not in group:
                    group.add(current)
                    pending.extend(self.links[current])
            yield sorted(group)
            seen.update(group)

    def support(self, start, end):
        pending, seen = deque([(start, ())]), {start}
        while pending:
            current, previous = pending.popleft()
            if current == end:
                return previous
            for target, predicate in self.links[current].items():
                if target not in seen:
                    pending.append((target, (*previous, predicate)))
                    seen.add(target)
        raise ValueError(f"Unlinked segments {start} and {end}")


def length_equations(lengths, collinear):
    bisectors = defaultdict(list)
    for group in lengths.groups():
        neighbors = defaultdict(set)
        for a, b in group:
            neighbors[a].add(b)
            neighbors[b].add(a)
        for o, adjacent in neighbors.items():
            points = sorted(adjacent)
            for a, b in combinations(points, 2):
                support = lengths.support(segment(a, o), segment(b, o))
                ab, ao, bo = (names_of_segment(*s) for s in ((a, b), (a, o), (b, o)))
                yield geometry_term(f"∠({ao},{ab}) = ∠({ab},{bo})", support, "isosceles")
                bisectors[a, b].append((o, support))
                diameter = next((entry for names, entry in collinear if {a, o, b} <= names), None)
                if diameter:
                    for p in points:
                        if p not in (a, b):
                            radius = lengths.support(segment(a, o), segment(p, o))
                            yield geometry_term(f"{names_of_segment(a, p)} ⟂ {names_of_segment(b, p)}",
                                                [*support, *radius, diameter], "diameter")
            for cyclic in combinations(points, 4):
                support = [entry for p in cyclic[1:] for entry in
                           lengths.support(segment(cyclic[0], o), segment(p, o))]
                for equation, _ in geometry_equations("Angle", f"{''.join(cyclic)} are cyclic"):
                    yield geometry_term(equation, support, "common_circle")
    for (a, b), centers in bisectors.items():
        for (o, support), (p, other) in combinations(centers, 2):
            if o != p:
                yield geometry_term(f"{names_of_segment(o, p)} ⟂ {names_of_segment(a, b)}",
                                    [*support, *other], "perpendicular_bisector")


def angle_equations(facts):
    midpoints, collinear = [], []
    lengths = EqualLengths()
    for fact in facts:
        ref, text = fact
        if direct := direct_term("Angle", ref, text):
            yield {**direct, "sources": [ref]}
        for equation, rule in geometry_equations("Angle", text):
            yield geometry_term(equation, [fact], rule)
        if text.endswith(" are collinear"):
            collinear.append((set(re.findall(POINT, text)), fact))
        if match := MIDPOINT.fullmatch(text):
            m, a, b = match.groups()
            midpoints.append((m, {a, b}, fact))
            lengths.add(segment(a, m), segment(b, m), fact)
        if match := CIRCUMCENTER.fullmatch(text):
            o, *points = match.groups()
            for a, b in combinations(points, 2):
                lengths.add(segment(a, o), segment(b, o), fact)
        if match := CONGRUENCE.fullmatch(text):
            a, b, c, d = match.groups()
            lengths.add(segment(a, b), segment(c, d), fact)
    yield from shared_triangle_midsegments(midpoints)
    yield from length_equations(lengths, collinear)


def local_certificate(goal, assumptions, previous):
    for step_scope, facts in (("construction", assumptions), ("earlier_steps", assumptions + previous)):
        terms = distinct(angle_equations(facts))
        if check_implication("Angle", terms, goal) == "follows":
            return step_scope, witness("Angle", minimal_support("Angle", terms, goal), goal)
    return None, None


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def determinant(a, b):
    return a[0] * b[1] - a[1] * b[0]


def difference(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def vector_sum(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def scale(coefficient, point):
    return tuple(coefficient * x for x in point)


def phase_identities():
    u, v, w, t = symbols("u v w t", nonzero=True)
    # For unit complex z, conjugate(z) = 1/z. The ratio z/conjugate(z)
    # describes an undirected line. Either z+w or z-w has phase ±zw.
    if simplify((u + v) / (1 / u + 1 / v) - u * v) != 0:
        raise ValueError("Internal bisector phase identity failed")
    if simplify((u - v) / (1 / u - 1 / v) + u * v) != 0:
        raise ValueError("External bisector phase identity failed")
    if simplify((u * v) * (w * t) - (v * w) * (t * u)) != 0:
        raise ValueError("Four bisector phases failed to cancel")
    if simplify((t * w) / (t * u) - (v * w) / (u * v)) != 0:
        raise ValueError("Equal-edge quadrilateral phase identity failed")


def tangent_identity():
    a, conjugate, o, w, z = symbols("a a_bar o w z", nonzero=True)
    # Multiplying the tangent equation for z by z-o and using the big circle's
    # equation gives a quadratic in z whose two roots are B and C.
    q = expand((conjugate - w) * z * (z - o) + (a - w) * o * z - a * conjugate * (z - o))
    if q.coeff(z, 2) != conjugate - w or q.coeff(z, 0) != a * conjugate * o:
        raise ValueError("The circle and tangent eliminate to the wrong polynomial")
    radical = simplify(o * a * conjugate / (conjugate - w) / (a * a) - o / w)
    if simplify(radical.subs({conjugate: w * a / (a - w)})) != 0:
        raise ValueError("The tangent chord product must have real ratio o/w to a²")


def orthocenter_identity():
    x, y = symbols("x y", real=True, nonzero=True)
    a, b = (0, 0), (2, 0)
    h = (x, x * (2 - x) / y)
    o1 = (1, (y - h[1]) / 2)
    o2 = (1, -o1[1])
    ha, aa = difference(h, o2), difference(a, o2)
    ca, oa = difference((x, y), o1), difference(a, o1)
    if simplify(dot(ha, ha) - dot(aa, aa)) != 0 or simplify(dot(ca, ca) - dot(oa, oa)) != 0:
        raise ValueError("Reflected circumcenter has incorrect squared radius")
    if determinant(difference(o1, a), difference(o2, b)) != 0:
        raise ValueError("The corresponding radius lines must be parallel")


def acute_angle_identities():
    m, n, t = symbols("m n t", positive=True)
    a, c = m + t, n + t
    # For cos(MBN)=1/2, there are no orientation choices left in this basis.
    line_residual = m * n * (a + c) - (m + n - t) * a * c
    center_residual = (-n * (a + c) + 2 * a * c - a**2) / 2
    triangle_residual = t**2 - (m**2 + n**2 - m * n)
    if expand(line_residual - t * triangle_residual) != 0:
        raise ValueError("The excenter collinearity reduction failed")
    if expand(center_residual - triangle_residual / 2) != 0:
        raise ValueError("The circumcenter collinearity reduction failed")


def obtuse_counterexample():
    """An exact construction satisfying the directed line angle on the obtuse ray."""
    r = 1 + sqrt(3)
    b, m, n = (0, 0), (1, 0), (-Rational(1, 2), -sqrt(3) / 2)
    a, c = scale(r, m), scale(r, n)
    e = scale(2 + sqrt(3), vector_sum(m, n))
    o = vector_sum(a, c)
    line_angle_dot = dot(m, n)
    line_angle_det = determinant(m, n)
    if simplify(line_angle_dot + Rational(1, 2)) != 0 or simplify(line_angle_det - sqrt(3) * line_angle_dot) != 0:
        raise ValueError("The obtuse ray does not give the required directed line angle")
    if simplify(dot(difference(m, n), difference(m, n)) - 3) != 0:
        raise ValueError("The reflection uses the wrong distance from M to N")
    # The two perpendicular-bisector conditions identify the reflections.
    for p, q, center in ((a, n, m), (c, m, n)):
        if simplify(dot(difference(p, q), difference(e, center))) != 0:
            raise ValueError("The reflected chord must be perpendicular to its mirror axis")
        if simplify(dot(difference(p, center), difference(p, center)) -
                    dot(difference(q, center), difference(q, center))) != 0:
            raise ValueError("The reflection must preserve distance to the mirror-axis point")
    for p in (a, c):
        if simplify(dot(difference(o, p), difference(o, p)) - dot(o, o)) != 0:
            raise ValueError("The proposed circumcenter is incorrect")
    residual = {"A_E_C": simplify(determinant(difference(a, e), difference(c, e))),
                "A_N_O": simplify(determinant(difference(n, a), difference(o, a))),
                "C_M_O": simplify(determinant(difference(m, c), difference(o, c)))}
    if any(value == 0 for value in residual.values()):
        raise ValueError("The exact example needs three nonzero determinants")
    return {"points": {name: [str(simplify(v)) for v in p] for name, p in
                       zip("abcemno", (a, b, c, e, m, n, o), strict=True)},
            "nonzero_determinants": {name: str(value) for name, value in residual.items()}}


def equilateral_branches():
    t, c, epsilon = symbols("t c epsilon", real=True)
    # Independent signs square out of both lengths. Show each branch
    # explicitly in order to preserve the assumptions used by the angle goal.
    for first in (1, -1):
        for second in (1, -1):
            m = (t / 2, first * sqrt(3) * t / 2)
            n = ((t + c) / 2, second * sqrt(3) * (c - t) / 2)
            cm = difference(m, (c, 0))
            if expand(dot(n, n) - dot(cm, cm)) != 0:
                raise ValueError("The length goal must hold for both equilateral orientations")
    z = 1 + I * sqrt(3) * epsilon
    b = -1 + I * sqrt(3) * epsilon
    for first in (1, -1):
        for second in (1, -1):
            phase_bn = z.subs(epsilon, second) / z.subs(epsilon, -second)
            phase_bm = b.subs(epsilon, first) / b.subs(epsilon, -first)
            if (simplify(phase_bn * phase_bm - 1) == 0) != (first == second):
                raise ValueError("The printed angle step must depend on the orientation match")
    return {"points": {"a": ["0", "0"], "b": ["1", "0"], "c": ["3", "0"],
                       "m": ["1/2", "sqrt(3)/2"], "n": ["2", "-sqrt(3)"]},
            "both_goal_squared_lengths": "7"}


IDENTITIES = {
    ("latvia/national/1976-77_27/grade09/p1", 12): "four_external_bisectors",
    ("latvia/national/1982-83_33/grade11/p5", 3): "tangent_chord_product",
    ("latvia/regional/2021-22_72/grade12/p3", 3): "equal_edge_bisector_phases",
    ("latvia/school/1999-00_50/grade10/p4", 5): "orthocenter_reflection",
    (OPEN_CASE, 4): "sixty_degree_ray_excenter",
    (OPEN_CASE, 15): "sixty_degree_ray_circumcenter",
    (SCHOOL_CASE, 0): "matching_equilateral_orientations",
}
BRANCH_IDS = {OPEN_CASE, SCHOOL_CASE}


def structural_checks(cases):
    """Bind the supplemental identities to the constructors that supply their premises."""
    expected = {
        "latvia/national/1976-77_27/grade09/p1": (
            "p = incenter p d a b", "q = incenter q a b c", "r = incenter r b c d", "s = incenter s c d a",
            "w = on_tline w a a p, on_tline w b b q", "x = on_tline x b b q, on_tline x c c r",
            "y = on_tline y c c r, on_tline y d d s", "z = on_tline z d d s, on_tline z a a p",
        ),
        "latvia/national/1982-83_33/grade11/p5": (
            "w = on_line w p o", "a = on_circle a w p", "b = on_tline b a w a, on_circle b o p",
            "c = intersection_lc c a o b",
        ),
        "latvia/regional/2021-22_72/grade12/p3": (
            "c = on_circle c b a", "d = on_circle d c b", "e = on_line e a c, on_line e b d",
            "x = angle_bisector x b a d, angle_bisector x a d c",
        ),
        "latvia/school/1999-00_50/grade10/p4": (
            "h = orthocenter h a b c", "o1 = circle o1 a b c", "o2 = circle o2 a b h",
        ),
        OPEN_CASE: ("n = s_angle m b n 60o", "e = excenter e b m n", "a = reflect a n m e",
                    "c = reflect c m n e", "o = circle o a b c"),
        SCHOOL_CASE: ("b = on_line b a c", "m = eq_triangle m a b", "n = eq_triangle n b c"),
    }
    for name, relevant_clauses in expected.items():
        clauses = {line.strip() for line in cases[name].partition("?")[0].split(";")}
        if not set(relevant_clauses) <= clauses:
            raise ValueError(f"Geometry witness does not match the constructors for {name}")
    phase_identities()
    tangent_identity()
    orthocenter_identity()
    acute_angle_identities()
    return expected


def has_same_direction(x, y):
    return abs((x * y.conjugate()).imag) <= NUMERICAL_TOLERANCE * abs(x) * abs(y)


def observed_branch(name, coordinates):
    if name == OPEN_CASE:
        a, b, c, e, m, n, o = (coordinates[p] for p in "abcemno")
        return {
            "branch": "ordinary_60" if ((n - b) / (m - b)).real > 0 else "ordinary_120",
            "step_4": has_same_direction(a - e, c - e),
            "step_15": has_same_direction(n - a, o - a),
            "first_goal": has_same_direction(n - a, o - a),
            "second_goal": has_same_direction(m - c, o - c),
        }
    a, b, c, m, n = (coordinates[p] for p in "abcmn")
    first = ((m - a) / (b - a)).imag
    second = ((n - b) / (c - b)).imag
    step = has_same_direction((n - b) / (b - a), (c - b) / (m - b))
    return {"branch": "same_orientation" if first * second > 0 else "opposite_orientation", "step_0": step,
            "goal": abs(abs(n - a) - abs(c - m)) <= NUMERICAL_TOLERANCE}


def branch_drawings(cases, seeds=range(60)):
    result = {}
    for name in sorted(BRANCH_IDS):
        rows = []
        for seed in seeds:
            try:
                _, diagram = construct(cases[name], seed)
            except ValueError:
                row = {"branch": "unbuilt"}
            else:
                coordinates = {p.name: complex(p.num.x, p.num.y) for p in diagram.points}
                row = observed_branch(name, coordinates)
            rows.append({"seed": seed, **row})
        result[name] = {"counts": dict(sorted(Counter(r["branch"] for r in rows).items())), "rows": rows}
    return result


def engine_traceback_example():
    """Show why an eliminated variable's defining predicate can be missing."""
    x, y, z = (SympySymbol(name) for name in ("x", "y", "z"))
    table = ARTable()
    table.add_expr(x - y, "first")
    replaced, kept = (x, y) if table.v2e[x] != x else (y, x)
    table.add_expr(replaced - z, "second")
    cited = table.why_expr(kept - z)
    wrong_constant = x - y - Fraction(1, 2)
    constant_result = str(table.substitute_in_existing_expressions(wrong_constant))
    only_checks_constant = table.expr_delta(wrong_constant)
    if cited != ("second",) or not only_checks_constant or constant_result != "-1/2":
        raise ValueError("The installed AR table differs from the traced example")
    return {"original_rows": ["x = y", "replaced variable = z"],
            "queried_relation": "kept variable = z", "cited_labels": list(cited),
            "nonzero_constant_residual": constant_result, "expr_delta": only_checks_constant}


def analyze():
    baseline = STUDY.parent / "full-deduction.jsonl"
    audit_path = STUDY / "ar-steps.jsonl"
    historical = json.loads(SOURCE.read_text())
    for path in (baseline, audit_path):
        if sha256(path) != historical["inputs_sha256"][path.name]:
            raise ValueError("Proof sources differ from the previous contextual AR audit")
    audits = [json.loads(line) for line in audit_path.read_text().splitlines()]
    proofs, _ = catalog(baseline, audits)
    source_cases = accepted_cases()
    selected = [record for record in historical["cases"] if record["outcome"] == "needs_context"]
    names = sorted({record["name"] for record in selected})
    manifest = json.loads((STUDY.parent / "completed" / "original-inputs.json").read_text())["problems"]
    hashes = {name: hashlib.sha256(source_cases[name].encode()).hexdigest() for name in names}
    if any(digest != manifest[name] for name, digest in hashes.items()):
        raise ValueError("A selected construction differs from the original run")
    expected = structural_checks(source_cases)
    constructors = {name: construction_facts(source_cases[name]) for name in names}
    cases = []
    for record in selected:
        name, step, goal = (record[key] for key in ("name", "step", "goal"))
        proof = proofs[name]
        if record["kind"] != "Angle" or proof["steps"][str(step)]["conclusion"] != goal:
            raise ValueError(f"Invalid historical target {name} at step {step}")
        assumptions = [(ref, text) for ref, text in proof["initial"] if ref.startswith("C")]
        assumptions += [(ref, fact["predicate"]) for ref, fact in constructors[name].items()]
        previous = [(ref, desc["conclusion"]) for ref, desc in proof["steps"].items() if int(ref) < step]
        scope, certificate = local_certificate(goal, assumptions, previous)
        result = {key: record[key] for key in ("name", "step", "goal")}
        if certificate:
            used = [ref for item in certificate["terms"] for ref in item["sources"]]
            certificate.update(dependencies(proof["steps"], used, {}))
            result.update(outcome="integer_lattice", equation_scope=scope, certificate=certificate)
        elif (name, step) in IDENTITIES:
            result.update(outcome="branch_only" if name in BRANCH_IDS else "geometry_identity",
                          method=IDENTITIES[name, step], clauses=list(expected[name]))
        else:
            result.update(outcome="needs_context")
        cases.append(result)
    return {"inputs_sha256": {p.name: sha256(p) for p in (SOURCE, baseline, audit_path)},
            "formalization_sha256": hashes, "outcomes": dict(sorted(Counter(c["outcome"] for c in cases).items())),
            "construction_facts": constructors, "cases": cases,
            "branch_counterexamples": {OPEN_CASE: obtuse_counterexample(), SCHOOL_CASE: equilateral_branches()},
            "goal_blind_drawings": branch_drawings(source_cases), "engine_example": engine_traceback_example()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DESTINATION)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = analyze()
    if args.check:
        if json.loads(args.output.read_text()) != result:
            raise SystemExit("Saved construction audit differs from the reproduced report")
    else:
        write_json(args.output, result)
    print(result["outcomes"])


if __name__ == "__main__":
    main()
