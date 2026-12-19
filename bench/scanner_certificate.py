"""Replay a small rational-coordinate construction without the DD-AR proof graph."""

import json
import multiprocessing
import os
import subprocess
import sys
from collections import defaultdict, deque
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.construction import expand_intersection, second_intersection


ROOT = Path(__file__).resolve().parents[1]
TIME_LIMIT = 6
HOSTED_WALL_LIMIT = 12  # The shared server may suspend the process between CPU slices.
INITIAL = {"segment", "between", "triangle", "acute_triangle", "r_triangle", "ieq_triangle", "iso_triangle0",
           "quadrangle", "trapezoid", "eq_quadrangle", "eqdia_quadrangle"}
DERIVED = {"free", "segment", "midpoint", "circle", "circumcenter", "foot", "orthocenter", "on_circle", "on_circum",
           "parallelogram", "reflect", "mirror", "between_bound", "shift", "eqdistance", "simtri", "simtrir", "contri", "contrir"}
LINE_OPERATIONS = {"on_line", "on_pline", "on_pline0", "on_tline", "on_bline", "on_aline", "on_aline0", "lc_tangent",
                   "iso_triangle_vertex", "iso_triangle_vertex_angle"}
TRIANGLE_GOALS = {"simtri", "simtrir", "contri", "contrir"}
GOALS = {"coll", "midp", "para", "perp", "cong", "cyclic", "circle", "eqangle", "eqratio"} | TRIANGLE_GOALS


def side(a, b):
    return tuple(sorted((a, b)))


def given_lengths(setup):
    """Keep the original construction that justifies each equality."""
    sides = defaultdict(list)
    midpoints = {}

    def equal(left, right, source):
        sides[left].append((right, source))
        sides[right].append((left, source))

    for clause in setup.split("; "):
        for expression in clause.split(" = ")[1].split(", "):
            cmd, *args = expression.split()
            if cmd == "midpoint":
                m, a, b = args
                midpoints[m] = side(a, b)
                equal(side(m, a), side(m, b), expression)
            elif cmd == "on_circle":
                x, o, a = args
                equal(side(o, x), side(o, a), expression)
            elif cmd in ("circle", "circumcenter"):
                o, a, b, c = args
                equal(side(o, a), side(o, b), expression)
                equal(side(o, a), side(o, c), expression)
            elif cmd == "mirror":
                x, a, o = args
                equal(side(o, x), side(o, a), expression)
            elif cmd == "eqdistance":
                x, o, a, b = args
                equal(side(o, x), side(a, b), expression)
    return sides, midpoints


def equal_length_steps(sides, start, end):
    queue, previous = deque([start]), {start: None}
    while queue and end not in previous:
        node = queue.popleft()
        for other, source in sides[node]:
            if other not in previous:
                previous[other] = node, source
                queue.append(other)
    if end not in previous:
        return None
    chain, node = [], end
    while node != start:
        parent, reason = previous[node]
        chain.append(f"|{' '.join(parent)}| = |{' '.join(node)}| by {reason}")
        node = parent
    return list(reversed(chain))


def perpendicular_bisector(setup, goal):
    """Prove a perpendicular-bisector goal from explicitly given radii and a midpoint."""
    op, *names = goal.split()
    if op != "perp" or len(set(names)) != 4:
        return None
    sides, midpoints = given_lengths(setup)
    for direction, base in ((names[:2], names[2:]), (names[2:], names[:2])):
        a, b = base
        for m, x in (direction, direction[::-1]):
            if midpoints.get(m) != side(a, b):
                continue
            steps = equal_length_steps(sides, side(x, a), side(x, b))
            if steps is None:
                continue
            steps.extend([f"{m} = ({a} + {b})/2 by the input midpoint definition.",
                          f"2({x} − {m})·({b} − {a}) = |{x} − {a}|² − |{x} − {b}|² by expansion."])
            return {"status": "verified", "method": "Perpendicular-bisector identity", "goal": goal, "steps": steps,
                    "assumptions": ["The input construction holds and both lines in the goal have distinct endpoints."],
                    "criterion": "Difference of the two squared distances", "residuals": ["0"]}
    return None


def construction_length_chain(setup, goal):
    op, *names = goal.split()
    if op != "cong":
        return None
    sides, _ = given_lengths(setup)
    steps = equal_length_steps(sides, side(*names[:2]), side(*names[2:]))
    if steps is None:
        return None
    return {"status": "verified", "method": "Construction-length chain", "goal": goal, "steps": steps,
            "assumptions": ["The input construction holds and the goal segments have distinct endpoints."],
            "criterion": "Difference of the two squared distances", "residuals": ["0"]}


def construction_ratio_chain(setup, goal):
    op, *names = goal.split()
    if op != "eqratio":
        return None
    u, v, w, z = (side(a, b) for a, b in zip(names[::2], names[1::2], strict=True))
    sides, _ = given_lengths(setup)
    for matches in (((u, w), (v, z)), ((u, v), (w, z))):
        chains = [equal_length_steps(sides, a, b) for a, b in matches]
        if all(chain is not None for chain in chains):
            steps = [step for chain in chains for step in chain]
            steps.append("Substitution in the two ratios gives equal values.")
            return {"status": "verified", "method": "Construction-length ratios", "goal": goal, "steps": steps,
                    "assumptions": ["The input construction holds and the denominator segments have distinct endpoints."],
                    "criterion": "Equality of the two ratios after substituting exact length identities", "residuals": ["0"]}
    return None


def tangent_length_certificate(setup, goal, noncollinear):
    op, *names = goal.split()
    if op != "cong":
        return None
    goal_sides = {side(*names[:2]), side(*names[2:])}
    for clause in setup.split("; "):
        _, _, contents = clause.partition(" = ")
        tokens = contents.split()
        if len(tokens) != 6 or tokens[0] != "tangent":
            continue
        _, x, y, a, o, b = tokens
        if len(set((x, y, a, o, b))) != 5 or goal_sides != {side(a, x), side(a, y)}:
            continue
        support = {
            frozenset((o,x,y)): "Distinct tangent points of equal radius cannot be antipodal because both tangents pass through one finite external point.",
            frozenset((a,x,y)): "A tangent at one point of a positive-radius circle cannot contain its second distinct point.",
        }
        checks = [{"points": list(triple), "conditions": [support[frozenset(triple)]]}
                  for triple in noncollinear if frozenset(triple) in support]
        return {"status": "verified", "method": "Equal tangent lengths", "goal": goal,
                "assumptions": [f"{x} and {y} are distinct points of the circle with center {o} through {b}, and both tangent lines pass through {a}."],
                "steps": [f"Both tangent radii have length |{o}{b}|.",
                          f"The squared tangent lengths are both |{a}{o}|² − |{o}{b}|² by the right triangles."],
                "criterion": "Difference of the two squared tangent lengths", "residuals": ["0"],
                "noncollinear": checks}
    return None


def secant_product_certificate(setup, goal):
    op, *names = goal.split()
    if op != "eqratio":
        return None
    u, v, w, z = (side(a, b) for a, b in zip(names[::2], names[1::2], strict=True))
    products = {frozenset((u, z)), frozenset((v, w))}
    circles = defaultdict(set)
    secants = []
    for clause in setup.split("; "):
        _, _, contents = clause.partition(" = ")
        calls = [call.split() for call in contents.split(", ")]
        if len(calls) == 1:
            operation, *args = calls[0]
            if operation == "on_circle":
                vertex, center, radius = args
                circles[(center, radius)].update((vertex, radius))
            elif operation == "intersection_ll":
                secants.append(tuple(args))
        elif len(calls) == 2 and all(call[0] == "on_line" for call in calls):
            (_, p, a, b), (_, q, c, d) = calls
            if p == q:
                secants.append((p, a, b, c, d))
    for p, a, b, c, d in secants:
        if len({p, a, b, c, d}) != 5:
            continue
        chord_products = {frozenset((side(p, a), side(p, b))), frozenset((side(p, c), side(p, d)))}
        if products != chord_products:
            continue
        for (center, radius), vertices in circles.items():
            if not {a, b, c, d} <= vertices:
                continue
            return {"status": "verified", "method": "Circle secant product", "goal": goal,
                    "assumptions": [f"The two secants meet at {p}. Their endpoints lie on the circle with center {center} through {radius}.",
                                    "The named points are distinct and both denominator lengths are nonzero."],
                    "steps": ["Use signed distance u along either secant with a unit direction vector v.",
                              f"The circle equation has constant term |{p} − {center}|² − |{radius} − {center}|².",
                              "Vieta's formula gives the same product of the two signed distances on each secant.",
                              "Taking absolute values and dividing by the two denominator lengths gives the stated ratio."],
                    "criterion": "Equality of the two absolute secant products", "residuals": ["0"]}
    return None


def _bounded_calculation(request):
    import resource

    memory = 512 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    resource.setrlimit(resource.RLIMIT_CPU, (TIME_LIMIT, TIME_LIMIT))
    if request.startswith("{"):
        payload = json.loads(request)
        return calculate(payload["problem"], payload["noncollinear"], payload.get("orientations", ()),
                         payload.get("distinct", ()))
    return calculate(request)


def _save_certificate(problem, path):
    path.write_text(json.dumps(_bounded_calculation(problem)), encoding="utf-8")


def _hosted_certificate(problem):
    # Share the already loaded modules. This child never reads the solver's
    # proof, state or answer. A file avoids pipe-buffer stalls on large proofs.
    with TemporaryDirectory() as directory:
        path = Path(directory) / "coordinates.json"
        worker = multiprocessing.get_context("fork").Process(target=_save_certificate, args=(problem, path))
        worker.start()
        try:
            worker.join(HOSTED_WALL_LIMIT)
            if worker.is_alive():
                raise subprocess.TimeoutExpired("coordinate calculation", HOSTED_WALL_LIMIT)
            if worker.exitcode != 0:
                raise subprocess.CalledProcessError(worker.exitcode, "coordinate calculation")
            return json.loads(path.read_text(encoding="utf-8"))
        finally:
            if worker.is_alive():
                worker.kill()
            worker.join()
            worker.close()


def goal_certificate(problem, *, reuse_imports=False, noncollinear=(), orientations=(), distinct=()):
    """Check validated, normalized scanner input with a separate bounded process."""
    setup, goal = problem.split(" ? ")
    secant_certificate = secant_product_certificate(setup, goal)
    if secant_certificate and not noncollinear and not orientations and not distinct:
        return secant_certificate
    clauses = [[call for text in clause.split(" = ")[1].split(", ") for call in expand_intersection(text.split())]
               for clause in setup.split("; ")]
    operations = [tuple(call[0] for call in clause) for clause in clauses]
    # Diagram uses the same unit-segment gauge for two independent free points.
    free_segment = operations[:2] == [("free",), ("free",)]
    if (goal.split()[0] not in GOALS or len(clauses) > 10 or len(operations[0]) != 1
            or (operations[0][0] not in INITIAL and not free_segment) or not all(
                len(ops) == 1 and ops[0] in DERIVED | LINE_OPERATIONS
                or len(ops) == 2 and (set(ops) <= LINE_OPERATIONS or second_intersection(calls))
                for ops, calls in zip(operations[1:], clauses[1:])
            )):
        metric = (perpendicular_bisector(setup, goal) or construction_length_chain(setup, goal)
                  or construction_ratio_chain(setup, goal) or tangent_length_certificate(setup, goal, noncollinear))
        if metric or secant_certificate:
            return metric or secant_certificate
        return {"status": "outside_scope", "reason": "This construction or goal is outside the coordinate checker."}
    request = problem
    if noncollinear or orientations or distinct:
        request = json.dumps({"problem": problem, "noncollinear": noncollinear, "orientations": orientations,
                              "distinct": distinct})
    try:
        if reuse_imports and len(os.listdir("/proc/self/task")) == 1:
            result = _hosted_certificate(request)
        else:
            run = subprocess.run(
                [sys.executable, "-m", "bench.scanner_certificate"], input=request, cwd=ROOT,
                capture_output=True, text=True, timeout=TIME_LIMIT, check=True,
            )
            result = json.loads(run.stdout)
        return result if result["status"] == "verified" else secant_certificate or result
    except subprocess.TimeoutExpired as exc:
        return secant_certificate or {"status": "limit", "reason": f"The independent calculation reached its {exc.timeout}-second wall limit."}
    except (subprocess.CalledProcessError, ValueError):
        return secant_certificate or {"status": "unavailable", "reason": "The independent checker could not finish this calculation."}


def noncollinear_certificates(diagram, triples, required_nonzero, circle_parameters):
    """Prove nonzero determinants from exact factors and construction conditions."""
    from sympy import factor_list, fraction

    from bench.latvia.exact_coordinates import det, reduced

    def numerator_factors(expression):
        numerator, _ = fraction(reduced(expression))
        coefficient, factors = factor_list(numerator)
        if coefficient == 0:
            return None
        return [factor for factor, _ in factors if factor.is_nonzero is not True]

    involved = set().union(*(set(triple) for triple in triples))
    for a, b in combinations(sorted(involved & diagram.points.keys()), 2):
        difference = diagram.points[a] - diagram.points[b]
        required_nonzero.append((difference.dot(difference), f"{a} and {b} are distinct"))
    # Nonzero identities need both charts. Continuity alone only extends a
    # zero identity to the point omitted by the first parametrization.
    charts = ({},)
    if len(circle_parameters) == 1:
        parameter, = circle_parameters
        charts = ({}, {parameter: 1 / parameter})
    elif len(circle_parameters) > 1:
        charts = ()
    known_by_chart = []
    for chart in charts:
        known = {}
        for expression, reason in required_nonzero:
            for factor in numerator_factors(expression.subs(chart)) or ():
                known.setdefault(factor, reason)
        known_by_chart.append(known)

    def equal_radii(triple):
        points = [diagram.points[name] for name in triple]
        for name, center in diagram.points.items():
            if name in triple:
                continue
            shifts = [point - center for point in points]
            radii = [shift.dot(shift) for shift in shifts]
            if all(reduced(radius - radii[0]) == 0 for radius in radii[1:]):
                return f"{', '.join(triple)} are distinct points of the same circle centered at {name}."
        return None

    def certify_triple(triple):
        a, b, c = (diagram.points[name] for name in triple)
        determinant = reduced(det(b - a, c - a))
        if determinant == 0:
            return None
        used = set()
        for chart, known in zip(charts, known_by_chart, strict=True):
            factors = numerator_factors(determinant.subs(chart))
            if factors is None or any(factor not in known for factor in factors):
                break
            used.update(known[factor] for factor in factors)
        else:
            if charts:
                return {"determinant": str(determinant), "conditions": sorted(used)}
        if reason := equal_radii(triple):
            return {"determinant": str(determinant), "conditions": [reason]}
        return None

    certificates = []
    for group in triples:
        if len(group) not in (3, 4) or len(set(group)) != len(group) or not set(group) <= diagram.points.keys():
            continue
        for triple in combinations(group, 3):
            proof = certify_triple(triple)
            if proof is not None:
                if len(group) > 3:
                    proof["witness"] = list(triple)
                certificates.append({"points": list(group), **proof})
                break
    return certificates


def orientation_certificates(diagram, orientations, noncollinear):
    from bench.latvia.exact_coordinates import det, reduced

    def area(names):
        a, b, c = (diagram.points[name] for name in names)
        return det(b - a, c - a)

    triangles = {tuple(proof["points"]) for proof in noncollinear if len(proof["points"]) == 3}
    checked = []
    for left, right in orientations:
        if tuple(sorted(left)) not in triangles or tuple(sorted(right)) not in triangles:
            continue
        ratio = reduced(area(left) / area(right))
        # Both signed areas were independently shown to be nonzero.
        if ratio.is_nonnegative:
            sign = 1
        elif ratio.is_nonpositive:
            sign = -1
        else:
            # A similarity can have a symbolic scale whose expanded square is
            # hard to classify. A ratio of squared side lengths is positive.
            u = diagram.points[left[0]] - diagram.points[left[1]]
            v = diagram.points[right[0]] - diagram.points[right[1]]
            length_ratio = u.dot(u) / v.dot(v)
            sign = next((candidate for candidate in (1, -1) if reduced(ratio - candidate * length_ratio) == 0), None)
        if sign is not None:
            checked.append({"triangles": [left, right], "sign": sign, "determinant_ratio": str(ratio)})
    return checked


def distinct_certificates(diagram, noncollinear, requested):
    """Use an independently noncollinear affine basis to prove distinct endpoints."""
    from bench.latvia.exact_coordinates import det, reduced

    bases = {tuple(proof.get("witness", proof["points"])) for proof in noncollinear}
    bases = sorted(basis for basis in bases if len(basis) == 3)
    known = {side(*pair) for basis in bases for pair in combinations(basis, 2)}
    result = []
    for pair in requested:
        if len(pair) != 2 or pair[0] == pair[1] or not set(pair) <= diagram.points.keys():
            continue
        pair = side(*pair)
        if pair in known:
            continue
        delta = diagram.points[pair[1]] - diagram.points[pair[0]]
        for basis in bases:
            a, b, c = (diagram.points[name] for name in basis)
            u, v = b - a, c - a
            area = det(u, v)
            x, y = reduced(det(delta, v) / area), reduced(det(u, delta) / area)
            if x.is_Rational and y.is_Rational and (x != 0 or y != 0):
                result.append({"points": list(pair), "basis": list(basis), "coefficients": [str(x), str(y)]})
                break
    return result


def calculate(problem, noncollinear=(), orientations=(), distinct=()):
    from bench.latvia.exact_coordinates import Diagram, Degenerate, Unsupported, det, parse, reduced

    clauses, (goal,) = parse(problem)
    initial = clauses[0][1][0][0]
    diagram = Diagram((1,) if initial == "ieq_triangle" else ())
    cyclic = tuple(sorted(goal[1:])) if goal[0] == "cyclic" else None
    triangle_pair = (tuple(goal[1:4]), tuple(goal[4:])) if goal[0] in TRIANGLE_GOALS else None
    orientations = tuple(tuple(tuple(group) for group in pair) for pair in orientations)
    if triangle_pair is not None and triangle_pair not in orientations:
        orientations = (*orientations, triangle_pair)
    orientation_triangles = (tuple(sorted(group)) for pair in orientations for group in pair)
    triples = tuple(dict.fromkeys([*(tuple(group) for group in noncollinear), *orientation_triangles]))
    if cyclic and cyclic not in triples:
        triples = (*triples, cyclic)
    conditions = ["The first two vertices are distinct. A Euclidean similarity places them at (0, 0) and (1, 0)."]
    if initial in ("between", "iso_triangle0"):
        conditions = ["A Euclidean similarity fixes the length and direction of the original base segment."]
    if initial == "acute_triangle":
        conditions.append("The source triangle is acute. The identity is tested on all nondegenerate triangles for which the constructions are defined.")
    if initial == "ieq_triangle":
        conditions.append("Reflection places the equilateral triangle above its first side. The supported constructions and goals are invariant under reflection of the whole figure.")
    chart_ops = ("on_circle", "on_circum", "eqdistance", "eq_quadrangle", "eqdia_quadrangle", "contri", "contrir")
    if any(len(calls) == 1 and calls[0][0] in chart_ops for _, calls in clauses):
        conditions.append("The rational circle parametrization omits one point. The identity extends there by continuity whenever the subsequent constructions are defined.")
    if any(call[0] == "between_bound" for _, calls in clauses for call in calls):
        conditions.append("A point between the endpoints lies on the full line used for the calculation.")
    steps = []
    required_nonzero = []
    circle_parameters = []
    try:
        for names, calls in clauses:
            for op, *args in calls:
                parents = args[len(names):]
                if op in ("circle", "circumcenter", "on_circum", "foot", "orthocenter", "on_aline", "parallelogram") or op in TRIANGLE_GOALS:
                    if op == "on_aline":
                        parents = parents[2:]
                    elif op in TRIANGLE_GOALS:
                        parents = parents[:3]
                    a, b, c = (diagram.points[n] for n in parents)
                    determinant = reduced(det(b - a, c - a))
                    if determinant == 0:
                        raise Degenerate("the three input points are identically collinear")
                    conditions.append(" ".join(parents) + " must be noncollinear for " + op + ".")
                    if triples:
                        required_nonzero.append((determinant, conditions[-1]))
            if len(calls) == 2 and all(call[0] in LINE_OPERATIONS for call in calls):
                conditions.append(f"The two lines defining {names[0]} must meet at a unique point.")
                if triples:
                    _, first = diagram.line(calls[0][0], [diagram.points[n] for n in calls[0][2:]])
                    _, second = diagram.line(calls[1][0], [diagram.points[n] for n in calls[1][2:]])
                    required_nonzero.append((det(first, second), conditions[-1]))
            diagram.clause(names, calls)
            if diagram.intersection_witness:
                conditions.append(f"{names[0]} is the second intersection, distinct from {diagram.intersection_witness}.")
            if len(calls) == 1 and calls[0][0] in chart_ops:
                circle_parameters.append(diagram.parameters[-1])
            construction = ", ".join(" ".join([op, *args[len(names):]]) for op, *args in calls)
            for name in names:
                coordinates = diagram.points[name]
                for other, p in diagram.points.items():
                    if name != other and all(reduced(e) == 0 for e in coordinates - p):
                        raise Degenerate(f"{name} and {other} coincide identically")
                x, y = map(str, coordinates)
                if len(x) + len(y) > 1200:
                    return {"status": "limit", "reason": "The coordinate expressions exceed the display limit."}
                steps.append(f"{name} = ({x}, {y})   [{construction}]")
        if goal[0] in ("coll", "midp") and len(set(goal[1:])) != 3:
            raise Degenerate("the goal needs three distinct points")
        if goal[0] in ("circle", "cyclic") and len(set(goal[1:])) != 4:
            raise Degenerate("a circle goal needs four distinct points")
        if triples and goal[0] in ("para", "perp", "eqangle"):
            for a, b in zip(goal[1::2], goal[2::2], strict=True):
                direction = diagram.points[a] - diagram.points[b]
                required_nonzero.append((direction.dot(direction), f"The goal line {a}{b} has distinct endpoints."))
        if triangle_pair is not None:
            residuals = triangle_length_residuals(diagram, triangle_pair, congruent=goal[0].startswith("contri"))
        else:
            residuals = diagram.residuals(goal)
        residuals = [reduced(value) for value in residuals]
    except (Degenerate, Unsupported) as exc:
        return {"status": "inapplicable", "reason": str(exc)}
    if any(value != 0 for value in residuals):
        return {"status": "unverified", "reason": "The coordinate expression for the goal is not identically zero."}
    conditions.append("Use nondegenerate figures with distinct named points and defined lines.")
    criterion = {
        "cong": "Squared length of the first segment minus squared length of the second",
        "midp": "Twice the proposed midpoint minus the sum of the endpoints, coordinate by coordinate",
        "perp": "Dot product of the two direction vectors",
        "para": "Determinant of the two direction vectors (parallel directions include coincident lines)",
        "eqangle": "Determinant of the two pairs of dot and cross products, comparing angles modulo π",
        "eqratio": "Difference of the cross-products of squared segment lengths",
        "coll": "Determinant of the two vectors from the first point",
        "cyclic": "Circle determinant for four distinct points with a proved noncollinear triple",
        "circle": "Differences of squared distances from the center to three distinct vertices",
    }
    result = {
        "status": "verified", "method": "Exact coordinates", "goal": " ".join(goal), "steps": steps, "assumptions": conditions,
        "criterion": criterion.get(goal[0], "Corresponding side lengths and the exact orientation of both triangles"),
        "residuals": [str(v) for v in residuals],
        "parameters": [str(t) for t in diagram.parameters],
    }
    if triples:
        if initial in ("triangle", "acute_triangle", "r_triangle", "ieq_triangle", "iso_triangle0"):
            a, b, c = (diagram.points[name] for name in clauses[0][0])
            required_nonzero.append((det(b - a, c - a), "The original triangle is nondegenerate."))
        proofs = noncollinear_certificates(diagram, triples, required_nonzero, circle_parameters)
        if cyclic and not any(set(proof["points"]) == set(cyclic) for proof in proofs):
            return {"status": "unverified", "reason": "The calculation could not prove a noncollinear triple on the circle."}
        result["noncollinear"] = proofs
        if distinct and not circle_parameters:
            result["distinct"] = distinct_certificates(diagram, proofs, distinct)
        if orientations:
            result["orientations"] = orientation_certificates(diagram, orientations, proofs)
        if triangle_pair is not None:
            sign = -1 if goal[0].endswith("r") else 1
            if not any(tuple(map(tuple, proof["triangles"])) == triangle_pair and proof["sign"] == sign
                       for proof in result["orientations"]):
                return {"status": "unverified", "reason": "The calculation could not prove the required triangle orientation."}
    return result


def triangle_length_residuals(diagram, triangles, *, congruent):
    def squared_sides(names):
        vertices = [diagram.points[name] for name in names]
        return [(b - a).dot(b - a) for a, b in combinations(vertices, 2)]

    left, right = map(squared_sides, triangles)
    if congruent:
        return [a - b for a, b in zip(left, right, strict=True)]
    return [left[i] * right[0] - right[i] * left[0] for i in (1, 2)]


if __name__ == "__main__":
    print(json.dumps(_bounded_calculation(sys.stdin.read())))
