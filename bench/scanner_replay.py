"""Replay supported geometric and algebraic steps from their cited premises."""

import re
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations

from sympy import Matrix, factorint

from bench.latvia.ar_audit import ANGLE, CONSTANT, angle_implication, parse_appendix
from bench.latvia.construction import expand_intersection


PRINTED_POINT = re.compile(r"[A-Z](?:_[a-z_]|[₀-₉])*")
REFERENCE = re.compile(r"(.+?) \[([A-Z]*[0-9]+)\]")
STEP = re.compile(r"(\d+)\.\s*\|\s*(.*?) =\((r\d+ (?:[^()\r\n]|\([^()\r\n]*\))+|AR Deduction|Direct consequence)\)> (.+)")
ORIENTATION = re.compile(r"▲(\S+) has the same orientation as ▲(\S+)")
TRIANGLE_RELATION = re.compile(r"▲(\S+) ([≡≅]) ▲(\S+)")
TRIANGLE_TARGETS = {"simtri": ("similar", 1), "simtrir": ("similar", -1),
                    "contri": ("congruent", 1), "contrir": ("congruent", -1)}
TRIANGLE_RULES = {"r34", "r35", "r36", "r37", "r52", "r53", "r62", "r63", "r64", "r65", "r66", "r67", "r77", "r78"}


def printed(name):
    subscripts = "₀₁₂₃₄₅₆₇₈₉"
    return name[0].upper() + "".join(subscripts[int(c)] if c.isdigit() else "_" + c for c in name[1:])


def noncollinear_requests(problem, proof):
    """Request checked triples from the proof and any shared-endpoint right angle goal."""
    setup, goal = problem.split(" ? ", 1)
    names = {printed(name): name for clause in setup.split("; ")
             for name in clause.partition(" = ")[0].split()}
    groups = set()
    for text in re.findall(r"^\[N\d+\] : (.+) are not collinear$", proof, re.MULTILINE):
        points = text.split(", ")
        if len(points) in (3, 4) and len(set(points)) == len(points) and all(point in names for point in points):
            groups.add(tuple(sorted(names[point] for point in points)))
    requests = sorted(groups)[:8]
    predicate, *endpoints = goal.split()
    triple = tuple(sorted(set(endpoints)))
    if predicate == "perp" and len(triple) == 3 and triple not in requests:
        requests.append(triple)
    return requests


def orientation_requests(problem, proof):
    setup = problem.split(" ? ", 1)[0]
    names = {printed(name): name for clause in setup.split("; ")
             for name in clause.partition(" = ")[0].split()}
    pairs = set()
    for text in re.findall(r"^\[N\d+\] : (.+)$", proof, re.MULTILINE):
        if match := ORIENTATION.fullmatch(text):
            triangles = [PRINTED_POINT.findall(token) for token in match.groups()]
            if all(len(group) == len(set(group)) == 3 and "".join(group) == token and set(group) <= names.keys()
                   for group, token in zip(triangles, match.groups(), strict=True)):
                pairs.add(tuple(tuple(names[name] for name in group) for group in triangles))
    return sorted(pairs)[:4]


def distinct_requests(problem, proof):
    setup = problem.split(" ? ", 1)[0]
    names = {printed(name): name for clause in setup.split("; ")
             for name in clause.partition(" = ")[0].split()}
    pairs = {segment(names[left], names[right]) for left, right in
             re.findall(r"^\[N\d+\] : (\S+) ≠ (\S+)$", proof, re.MULTILINE)
             if left in names and right in names and left != right}
    return sorted(pairs)[:24]


def segment(a, b):
    if a == b:
        raise ValueError("A line or length needs two distinct points")
    return tuple(sorted((a, b)))


def linear_terms(positive, negative):
    coeff = Counter(positive)
    coeff.subtract(negative)
    terms = tuple(sorted((line, value) for line, value in coeff.items() if value))
    sign = -1 if terms and terms[0][1] < 0 else 1
    return tuple((line, sign * value) for line, value in terms), sign


def angle_fact(first, second, other_first=None, other_second=None, *, turn=Fraction(0)):
    if other_first is not None:
        terms, sign = linear_terms((second, other_first), (first, other_second))
    else:
        terms, sign = linear_terms((second,), (first,))
    return "angle", terms, turn * sign % 1


def ratio_fact(first, second, other_first, other_second):
    terms, _ = linear_terms((first, other_second), (second, other_first))
    return "ratio", terms


def orientation_fact(left, right, sign=1):
    inversions = sum(a > b for group in (left, right) for a, b in combinations(group, 2))
    return "orientation", *sorted((tuple(sorted(left)), tuple(sorted(right)))), sign * (-1) ** inversions


def triangle_fact(kind, left, right):
    pairs = tuple(sorted(zip(left, right, strict=True)))
    inverse = tuple(sorted((b, a) for a, b in pairs))
    return kind, min(pairs, inverse)


def triangle_rule_follows(rule, premises, conclusion, orientations):
    introductory = rule in ("r34", "r35", "r36", "r37", "r62", "r63", "r64", "r65", "r66", "r67")
    kind = "congruent" if rule in ("r36", "r37", "r64", "r65", "r66", "r67", "r77", "r78") else "similar"
    relation = conclusion if introductory else next((item for item in premises if item[0] == kind), ())
    if not relation or relation[0] != kind:
        return False
    left, right = zip(*relation[1], strict=True)
    sign = -1 if rule in ("r35", "r37", "r53", "r63", "r65", "r67", "r78") else 1
    orientation = orientation_fact(left, right, sign)
    sides = [(segment(left[i], left[j]), segment(right[i], right[j])) for i, j in combinations(range(3), 2)]
    lengths = {("length", *sorted((a, b)), Fraction(1)) for a, b in sides}
    angle_data = []
    tautological_angle = ("angle", (), Fraction(0))
    for i in range(3):
        j, k = (slot for slot in range(3) if slot != i)
        a, b = segment(left[i], left[j]), segment(left[i], left[k])
        c, d = segment(right[i], right[j]), segment(right[i], right[k])
        angle = angle_fact(a, b, c, d) if sign == 1 else angle_fact(a, b, d, c)
        angle_data.append((angle, ratio_fact(a, b, c, d),
                           {("length", *sorted((a, c)), Fraction(1)), ("length", *sorted((b, d)), Fraction(1))}))
    if introductory:
        if orientation not in premises:
            return False
        if rule in ("r64", "r65"):
            return all(left_side == right_side or ("length", *sorted((left_side, right_side)), Fraction(1)) in premises
                       for left_side, right_side in sides)
        if rule in ("r62", "r63"):
            return any((angle in premises or angle == tautological_angle) and (ratio in premises or not ratio[1])
                       for angle, ratio, _ in angle_data)
        if rule in ("r66", "r67"):
            return any((angle in premises or angle == tautological_angle)
                       and all(fact[1] == fact[2] or fact in premises for fact in adjacent)
                       for angle, _, adjacent in angle_data)
        two_angles = sum(angle in premises or angle == tautological_angle for angle, _, _ in angle_data) >= 2
        return two_angles and (kind == "similar" or bool(lengths.intersection(premises)))
    if kind == "congruent" and conclusion in lengths | {triangle_fact("similar", left, right)}:
        return True
    ratios = {ratio_fact(a, b, c, d) for (a, c), (b, d) in combinations(sides, 2)}
    # Reflections preserve lengths and ratios. Directed angles still need the
    # orientation that distinguishes direct from reversed similarity.
    return conclusion in ratios or (orientation in orientations and any(conclusion == angle for angle, _, _ in angle_data))


def same_arc_angle(names, relation):
    return any(relation == angle_fact(segment(p, a), segment(p, b), segment(q, a), segment(q, b))
               for a, b, p, q in permutations(names))


def direct_sources(cite, earlier):
    """Resolve unnumbered premises in the upstream direct-consequence format."""
    sources = []
    while cite:
        text = next((fact for fact in earlier if cite == fact or cite.startswith(fact + ", ")), None)
        if text is None:
            raise ValueError("An unnumbered premise has no earlier checked fact")
        sources.append((text, earlier[text]))
        if cite == text:
            break
        cite = cite[len(text) + 2:]
        if not cite:
            raise ValueError("A direct-consequence premise is missing")
    return sources


def cyclic_union_follows(premises, conclusion):
    if conclusion[0] != "cyclic" or any(item[0] not in ("cyclic", "ncoll") for item in premises):
        return False
    components = []
    for kind, names in premises:
        if kind != "cyclic":
            continue
        points = set(names)
        # Three distinct points on an already established circle determine it.
        while shared := next((group for group in components if len(group & points) >= 3), None):
            components.remove(shared)
            points.update(shared)
        components.append(points)
    return any(set(conclusion[1]) <= group for group in components)


def circle_radii_follow(premises, conclusion):
    if conclusion[0] != "circle" or len(premises) != 2:
        return False
    _, center, vertices = conclusion
    radii = {segment(center, name) for name in vertices}
    edges = [set((item[1], item[2])) for item in premises if item[0] == "length" and item[3] == 1]
    return len(edges) == 2 and all(len(edge) == 2 for edge in edges) and edges[0] | edges[1] == radii


def parallel_lines(item):
    if item[0] == "angle" and item[2] == 0 and tuple(value for _, value in item[1]) == (1, -1):
        return tuple(line for line, _ in item[1])
    return ()


def thales_follows(premises, conclusion):
    """Check proportional segments on two intersecting lines cut by parallel lines."""
    if len(premises) != 4 or conclusion[0] not in ("ratio", "similar"):
        return False
    arms = [set(item[1]) for item in premises if item[0] == "coll"]
    witnesses = [set(item[1]) for item in premises if item[0] == "ncoll"]
    cuts = [line for item in premises for line in parallel_lines(item)]
    if len(arms) != 2 or len(witnesses) != 1 or len(cuts) != 2:
        return False
    left, right = arms
    common = left & right
    if len(common) != 1:
        return False
    apex, = common
    left, right = left - common, right - common
    if set(cuts[0]) | set(cuts[1]) != left | right:
        return False
    if any(len(set(cut) & left) != 1 or len(set(cut) & right) != 1 for cut in cuts):
        return False
    a, b = (next(iter(set(cut) & left)) for cut in cuts)
    c, d = (next(iter(set(cut) & right)) for cut in cuts)
    if witnesses[0] not in ({apex, a, c}, {apex, b, d}):
        return False
    # One homothety about the common endpoint maps each cut to the other.
    # Its absolute scale preserves the ratios even on opposite rays.
    if conclusion[0] == "similar":
        return conclusion == triangle_fact("similar", (apex, a, c), (apex, b, d))
    left_segments = (segment(apex, a), segment(apex, b), segment(a, b))
    right_segments = (segment(apex, c), segment(apex, d), segment(c, d))
    first_triangle = (segment(apex, a), segment(apex, c), segment(a, c))
    second_triangle = (segment(apex, b), segment(apex, d), segment(b, d))
    return any(conclusion == ratio_fact(first[i], first[j], second[i], second[j])
               for first, second in ((left_segments, right_segments), (first_triangle, second_triangle))
               for i, j in combinations(range(3), 2))


def angle_follows(premises, goal, geometric_checks=()):
    if goal[0] != "angle":
        return False
    equations = []
    for kind, *args in premises:
        if kind == "angle":
            equations.append((dict(args[0]), args[1]))
        elif kind == "coll":
            ab, ac, bc = combinations(args[0], 2)
            equations.extend(({ab: -1, line: 1}, Fraction(0)) for line in (ac, bc))
        else:
            return False
    terms, turn = goal[1:]
    result = angle_implication([*equations, (dict(terms), turn)])
    if result != "needs_context" or turn != Fraction(1, 2):
        return result == "follows"
    endpoints = tuple(sorted({point for line, _ in terms for point in line}))
    if (len(terms) != 2 or tuple(value for _, value in terms) != (1, -1) or len(endpoints) != 3
            or ("ncoll", endpoints) not in geometric_checks):
        return False
    # Doubling the angle leaves parallel and perpendicular as the two roots.
    # The independent noncollinearity certificate rules out parallel lines.
    return angle_implication([*equations, ({line: 2 * value for line, value in terms}, 2 * turn)]) == "follows"


def construction_facts(call):
    expanded = expand_intersection(call)
    if len(expanded) == 2:
        for expression in expanded:
            yield from construction_facts(expression)
        return
    op, *args = call
    match op, args:
        case "circle", [o, a, b, c]:
            yield "circle", o, tuple(sorted((a, b, c)))
        case "circumcenter", [o, a, b, c]:
            for left, right in ((a, b), (a, c), (b, c)):
                yield "length", *sorted((segment(o, left), segment(o, right))), Fraction(1)
        case "midpoint", [m, a, b]:
            yield "midp", m, segment(a, b)
        case "on_bline", [x, a, b]:
            yield "length", *sorted((segment(a, x), segment(b, x))), Fraction(1)
            yield angle_fact(segment(a, b), segment(a, x), segment(b, x), segment(a, b))
        case "parallelogram", [x, a, b, c]:
            for left, right in ((segment(a, b), segment(c, x)), (segment(a, x), segment(b, c))):
                yield "length", *sorted((left, right)), Fraction(1)
                yield angle_fact(left, right)
        case ("simtri" | "simtrir"), [r, a, b, c, p, q]:
            yield triangle_fact("similar", (a, b, c), (p, q, r))
        case ("contri" | "contrir"), [q, r, a, b, c, p]:
            yield triangle_fact("congruent", (a, b, c), (p, q, r))
        case ("on_line" | "between_bound" | "between"), [x, a, b]:
            yield "coll", tuple(sorted((x, a, b)))
        case "lc_tangent", [x, a, center]:
            yield angle_fact(segment(a, x), segment(a, center), turn=Fraction(1, 2))
        case "tangent", [x, y, a, center, vertex]:
            for hit in (x, y):
                yield "length", *sorted((segment(center, hit), segment(center, vertex))), Fraction(1)
                yield angle_fact(segment(a, hit), segment(center, hit), turn=Fraction(1, 2))
        case "on_aline", [x, a, b, c, d, e]:
            yield angle_fact(segment(a, x), segment(a, b), segment(d, c), segment(d, e))
        case "on_aline0", [x, a, b, c, d, e, f, g]:
            yield angle_fact(segment(a, b), segment(c, d), segment(e, f), segment(g, x))
        case "on_circle", [x, o, a]:
            yield "length", *sorted((segment(o, a), segment(o, x))), Fraction(1)
        case "on_circum", [x, a, b, c]:
            yield "cyclic", tuple(sorted((x, a, b, c)))
        case "mirror", [x, a, o]:
            yield "length", *sorted((segment(o, a), segment(o, x))), Fraction(1)
            yield "coll", tuple(sorted((a, o, x)))
        case "eqdistance", [x, a, b, c]:
            yield "length", *sorted((segment(x, a), segment(b, c))), Fraction(1)
        case "shift", [x, a, b, c]:
            yield "length", *sorted((segment(x, a), segment(b, c))), Fraction(1)
            yield "length", *sorted((segment(x, b), segment(a, c))), Fraction(1)
        case ("iso_triangle0" | "iso_triangle_vertex"), [a, b, c]:
            yield "length", *sorted((segment(a, b), segment(a, c))), Fraction(1)
        case "iso_triangle_vertex_angle", [a, b, c]:
            yield angle_fact(segment(a, b), segment(b, c), segment(b, c), segment(a, c))
        case "trapezoid", [a, b, c, d]:
            yield angle_fact(segment(a, b), segment(c, d))
        case "eq_quadrangle", [a, b, c, d]:
            yield "length", *sorted((segment(d, a), segment(b, c))), Fraction(1)
        case "eqdia_quadrangle", [a, b, c, d]:
            yield "length", *sorted((segment(d, b), segment(a, c))), Fraction(1)
        case "reflect", [x, a, b, c]:
            yield "length", *sorted((segment(b, a), segment(b, x))), Fraction(1)
            yield "length", *sorted((segment(c, a), segment(c, x))), Fraction(1)
            yield angle_fact(segment(b, c), segment(a, x), turn=Fraction(1, 2))
        case ("on_pline" | "on_pline0"), [x, a, b, c]:
            yield angle_fact(segment(x, a), segment(b, c))
        case ("on_tline" | "foot"), [x, a, b, c]:
            yield angle_fact(segment(x, a), segment(b, c), turn=Fraction(1, 2))
            if op == "foot":
                yield "coll", tuple(sorted((x, b, c)))
        case "orthocenter", [h, a, b, c]:
            for x, y, z in ((a, b, c), (b, c, a), (c, a, b)):
                yield angle_fact(segment(h, x), segment(y, z), turn=Fraction(1, 2))
        case "r_triangle", [a, b, c]:
            yield angle_fact(segment(a, b), segment(a, c), turn=Fraction(1, 2))
        case "ieq_triangle", [a, b, c]:
            ab, ac, bc = segment(a, b), segment(a, c), segment(b, c)
            yield angle_fact(ab, ac, ac, bc)
            yield angle_fact(ac, bc, bc, ab)
        case "angle_bisector", [x, a, b, c]:
            arm = segment(b, x)
            yield angle_fact(segment(b, a), arm, arm, segment(b, c))
        case "s_angle", [a, b, x, turn]:
            turn = Fraction(turn[:-1]) / 180 if turn.endswith("o") else Fraction(turn.replace("pi/", "/"))
            yield angle_fact(segment(a, b), segment(b, x), turn=turn)


def ratio_follows(premises, goal):
    """Check exact linear implication in logs of positive lengths and constants."""
    coefficients, constants = [], []
    for kind, *args in [*premises, goal]:
        if kind == "length":
            left, right, scale = args
            terms, sign = linear_terms((left,), (right,))
            # Treat any unfactored composite as one factor. This can only hide
            # relationships between constants, so incomplete factoring is safe.
            factors = Counter(factorint(scale.numerator, limit=1024))
            factors.subtract(factorint(scale.denominator, limit=1024))
            constants.append({factor: sign * power for factor, power in factors.items() if power})
        elif kind == "ratio":
            terms, = args
            constants.append({})
        else:
            return False
        coefficients.append(dict(terms))
    lengths = sorted(set().union(*coefficients))
    factor_names = sorted(set().union(*constants))
    if not lengths and not factor_names:
        return True
    rows = Matrix([[*(coeff.get(line, 0) for line in lengths), *(powers.get(f, 0) for f in factor_names)]
                   for coeff, powers in zip(coefficients, constants)])
    # Increasing the premise rank by adding constants signals a contradiction.
    rank = rows[:-1, :len(lengths)].rank()
    return rank == rows[:-1, :].rank() == rows.rank()


def replay(problem, proof, allowed_rules, *, ratio_algebra=False, angle_algebra=False,
           auxiliary=None, noncollinear=(), orientations=(), distinct=()):
    """Return checked numbered steps or the first limit of this replay language."""

    def pending(reason, **detail):
        return {"status": "unchecked", "reason": reason, **detail}

    givens, point_names = set(), {}
    try:
        setup, goal = problem.split(" ? ")
        if auxiliary is not None:
            setup += "; " + auxiliary.clause
        for clause in setup.split("; "):
            names, rhs = clause.split(" = ")
            point_names.update((printed(n), n) for n in names.split())
            for expression in rhs.split(", "):
                givens.update(construction_facts(expression.split()))
        if auxiliary is not None:
            givens.update(construction_facts([auxiliary.construction, auxiliary.point, *auxiliary.parents]))
    except (ValueError, ZeroDivisionError):
        return pending("The input is outside the current construction-replay language.")

    def checked_names(names):
        if auxiliary is not None and not all(auxiliary.segment_is_defined(a, b)
                                              for a, b in combinations(names, 2)):
            raise ValueError("An auxiliary point could coincide with another endpoint")
        return tuple(sorted(names))

    def points(token, count):
        return tuple(sorted(ordered_points(token, count)))

    def ordered_points(token, count):
        names = PRINTED_POINT.findall(token)
        if "".join(names) != token or len(names) != count or len(set(names)) != count:
            raise ValueError("unrecognized geometric object")
        translated = tuple(point_names[n] for n in names)
        checked_names(translated)
        return translated

    def proportion(left, right, value):
        if value <= 0:
            raise ValueError("A length ratio must be positive")
        if left > right:
            left, right, value = right, left, 1 / value
        return "length", left, right, value

    def fact(value):
        if match := ORIENTATION.fullmatch(value):
            return orientation_fact(*(ordered_points(token, 3) for token in match.groups()))
        if match := TRIANGLE_RELATION.fullmatch(value):
            left, op, right = match.groups()
            return triangle_fact("similar" if op == "≅" else "congruent", ordered_points(left, 3), ordered_points(right, 3))
        if " ≠ " in value:
            a, b = (point_names[name] for name in value.split(" ≠ "))
            return "different", checked_names((a, b))
        if " is the circumcenter of the circle ●" in value:
            name, vertices = value.split(" is the circumcenter of the circle ●")
            center, vertices = point_names[name], points(vertices, 3)
            checked_names((center, *vertices))
            return "circle", center, vertices
        if " is the midpoint of " in value:
            name, side = value.split(" is the midpoint of ")
            center, vertices = point_names[name], points(side, 2)
            checked_names((center, *vertices))
            return "midp", center, vertices
        if value.endswith(" are cyclic"):
            return "cyclic", points(value.removesuffix(" are cyclic"), 4)
        if value.endswith(" are collinear"):
            names = value.removesuffix(" are collinear").split(", ")
            if len(names) != 3 or len(set(names)) != 3:
                raise ValueError("Expected three distinct points")
            return "coll", checked_names([point_names[name] for name in names])
        if value.endswith(" are not collinear"):
            names = value.removesuffix(" are not collinear").split(", ")
            if len(names) not in (3, 4) or len(set(names)) != len(names):
                raise ValueError("Expected three or four distinct points")
            return "ncoll", checked_names([point_names[name] for name in names])
        if " ∥ " in value or " ⟂ " in value:
            left, right = re.split(" [∥⟂] ", value)
            turn = Fraction(1, 2) if " ⟂ " in value else Fraction(0)
            return angle_fact(points(left, 2), points(right, 2), turn=turn)
        left, right = value.split(" = ")
        if angle := ANGLE.fullmatch(left):
            first, second = (points(side, 2) for side in angle.groups())
            if other := ANGLE.fullmatch(right):
                return angle_fact(first, second, *(points(side, 2) for side in other.groups()))
            if const := CONSTANT.fullmatch(right):
                return angle_fact(first, second, turn=Fraction(int(const[1]), int(const[2])))
            raise ValueError("Unsupported directed angle relation")
        if ":" in left:
            a, b = left.split(":")
            if ":" in right:
                c, d = right.split(":")
                return ratio_fact(*(points(side, 2) for side in (a, b, c, d)))
            return proportion(points(a, 2), points(b, 2), Fraction(right))
        return proportion(points(left, 2), points(right, 2), Fraction(1))

    def follows(rule, premises, conclusion):
        if rule not in allowed_rules:
            return False
        if rule == "r03" and len(premises) == 1 and premises[0][0] == "cyclic":
            return same_arc_angle(premises[0][1], conclusion)
        if rule == "r04" and len(premises) == 2 and conclusion[0] == "cyclic":
            _, names = conclusion
            if ("ncoll", names) in premises:
                return any(same_arc_angle(names, item) for item in premises if item[0] == "angle")
            return False
        if rule == "r73":
            return circle_radii_follow(premises, conclusion)
        if rule in TRIANGLE_RULES:
            return triangle_rule_follows(rule, premises, conclusion, checked_orientations)
        if rule == "r54" and conclusion[0] == "midp" and len(premises) == 2:
            _, center, vertices = conclusion
            halves = sorted(tuple(sorted((center, vertex))) for vertex in vertices)
            return (("coll", tuple(sorted((center, *vertices)))) in premises and
                    ("length", *halves, Fraction(1)) in premises)
        if rule == "r06" and len(premises) == 2 and all(item[0] == "midp" for item in premises):
            (_, m, first), (_, n, second) = premises
            outer = set(first) ^ set(second)
            return len(outer) == 2 and conclusion == angle_fact(segment(m, n), segment(*outer))
        if rule == "r07":
            return thales_follows(premises, conclusion)
        if rule == "r29" and len(premises) == 2 and all(item[0] == "midp" for item in premises):
            (_, m, first), (_, n, second) = premises
            return any(conclusion == ratio_fact(segment(m, a), first, segment(n, b), second)
                       for a in first for b in second)
        if rule == "r19" and len(premises) == 2:
            midpoint = next((item for item in premises if item[0] == "midp"), None)
            right = next((item for item in premises if item[0] == "angle"), None)
            if midpoint is None or right is None:
                return False
            _, center, (a, c) = midpoint
            apex = set().union(*(line for line, _ in right[1])) - {a, c}
            if len(apex) != 1 or center in apex:
                return False
            b, = apex
            return (right == angle_fact(segment(a, b), segment(b, c), turn=Fraction(1, 2))
                    and any(conclusion == proportion(segment(center, b), segment(center, endpoint), Fraction(1))
                            for endpoint in (a, c)))
        if rule in ("r13", "r14") and len(premises) == 2:
            triples = [item[1] for item in premises if item[0] == "ncoll"]
            if len(triples) != 1 or len(triples[0]) != 3:
                return False
            for apex in triples[0]:
                a, b = (point for point in triples[0] if point != apex)
                base, leg_a, leg_b = segment(a, b), segment(apex, a), segment(apex, b)
                length = proportion(leg_a, leg_b, Fraction(1))
                angle = angle_fact(leg_a, base, base, leg_b)
                given, inferred = (length, angle) if rule == "r13" else (angle, length)
                if given in premises and inferred == conclusion:
                    return True
            return False
        if len(premises) != 1:
            return False
        premise, = premises
        if rule == "r56" and premise[0] == "midp":
            _, center, vertices = premise
            return conclusion == ("coll", tuple(sorted((center, *vertices))))
        if rule == "r28" and conclusion[0] == "coll":
            names = set().union(*parallel_lines(premise))
            return len(names) == 3 and tuple(sorted(names)) == conclusion[1]
        if rule == "r82" and premise[0] == "coll":
            lines = parallel_lines(conclusion)
            return bool(lines) and set().union(*lines) == set(premise[1])
        if conclusion[0] != "length" or premise[0] not in ("circle", "midp"):
            return False
        _, left, right, scale = conclusion
        kind, center, vertices = premise
        if rule == "r72" and kind == "circle":
            radii = [tuple(sorted((center, p))) for p in vertices]
            return left != right and left in radii and right in radii and scale == 1
        if rule == "r55" and kind == "midp":
            halves = {tuple(sorted((center, p))) for p in vertices}
            return left != right and {left, right} == halves and scale == 1
        if rule == "r51" and kind == "midp":
            lengths = {tuple(sorted((center, p))): 1 for p in vertices}
            lengths[vertices] = 2
            return (left != right and vertices in (left, right) and left in lengths and right in lengths
                    and Fraction(lengths[left], lengths[right]) == scale)
        return False

    try:
        op, *args = goal.split()
        if op == "cong":
            a, b, c, d = args
            target = proportion(segment(a, b), segment(c, d), Fraction(1))
        elif op == "midp":
            target = ("midp", args[0], tuple(sorted(args[1:])))
        elif op in ("coll", "cyclic"):
            target = (op, checked_names(args))
        elif op == "circle":
            checked_names(args)
            target = ("circle", args[0], tuple(sorted(args[1:])))
        elif op in ("para", "perp"):
            a, b, c, d = args
            target = angle_fact(segment(a, b), segment(c, d), turn=Fraction(1, 2) if op == "perp" else Fraction(0))
        elif op == "eqangle":
            a, b, c, d, e, f, g, h = args
            target = angle_fact(segment(a, b), segment(c, d), segment(e, f), segment(g, h))
        elif op == "eqratio":
            a, b, c, d, e, f, g, h = args
            target = ratio_fact(segment(a, b), segment(c, d), segment(e, f), segment(g, h))
        elif op in TRIANGLE_TARGETS:
            kind, sign = TRIANGLE_TARGETS[op]
            checked_names(args[:3])
            checked_names(args[3:])
            target = triangle_fact(kind, args[:3], args[3:])
            if not any(orientation_fact(*item["triangles"], item["sign"]) == orientation_fact(args[:3], args[3:], sign)
                       for item in orientations):
                return pending("The required orientation of the submitted triangle correspondence has not been established.")
        else:
            return pending("The submitted goal is outside the current step-replay language.")
        known, earlier, steps = {}, {}, []
        assumptions, rest = proof.split("## Assumptions:", 1)[1].split("# Goals", 1)
        goals, proof_text = rest.split("# Proof:", 1)
        body, appendix = proof_text.split("# Appendix: AR deductions:", 1)
        algebra = {entry["step"]: entry for entry in parse_appendix(appendix, "live")}
        lines = [line.strip() for line in appendix.splitlines() if line.strip()]
        expected_lines = 1 + sum(2 + len(entry["premises"]) for entry in algebra.values())
        if not lines or lines[-1] != "End of proof." or len(lines) != expected_lines:
            return pending("The algebra appendix contains unrecognized text.")
        given_text, _, numerical_text = assumptions.partition("## Numerical checks")
        checked_orientations = {orientation_fact(left, right, row["sign"])
                                for row in orientations for left, right in (row["triangles"],)}
        geometric_checks = {("ncoll", tuple(row["points"])) for row in noncollinear}
        geometric_checks.update(("different", segment(*row["points"])) for row in distinct)
        for row in noncollinear:
            geometric_checks.update(("different", segment(*pair))
                                    for pair in combinations(row.get("witness", row["points"]), 2))
        for text, prefix, established in (
            (given_text, "C", givens),
            (numerical_text, "N", geometric_checks | checked_orientations),
        ):
            for line in text.strip().splitlines():
                ref, statement = line.split(" : ", 1)
                if not re.fullmatch(rf"\[{prefix}\d+\]", ref) or ref[1:-1] in known:
                    return pending("A printed assumption needs separate verification.")
                item = fact(statement)
                if item not in established:
                    return pending("A printed assumption could not be matched to the input.", assumption=ref[1:-1],
                                   predicate=item[0])
                earlier[statement] = ref[1:-1]
                known[ref[1:-1]] = item
        for line in body.strip().splitlines():
            match = STEP.fullmatch(line.strip())
            if not match:
                return pending("A numbered inference is outside the current step-replay language.")
            number, cite, label, conclusion = match.groups()
            output = REFERENCE.fullmatch(conclusion)
            if label == "Direct consequence":
                sources = direct_sources(cite, earlier)
            else:
                terms = [REFERENCE.fullmatch(item) for item in re.split(r"(?<=\]), ", cite)] if cite else []
                sources = [term.groups() if term else None for term in terms]
            if not output or not all(sources) or (not sources and label != "AR Deduction"):
                return pending("A proof step has unsupported premises or references.")
            statement, target_id = output.groups()
            parsed = fact(statement)
            texts = [source[0] for source in sources]
            ids = [source[1] for source in sources]
            if (target_id in known or target_id != str(int(number)) or
                    any(key not in known or known[key] != fact(text) for key, text in zip(ids, texts))):
                return pending("A proof step cites a missing or different fact.")
            if label == "Direct consequence":
                premises = [known[key] for key in ids]
                if not cyclic_union_follows(premises, parsed) and not circle_radii_follow(premises, parsed):
                    return pending("The earlier checked facts do not establish this direct consequence.")
                step = {"rule": label, "premises": ids}
            elif label == "AR Deduction":
                entry = algebra.pop(int(number), None)
                premises = [known[key] for key in ids]
                if not entry or entry["goal"] != statement or sorted(entry["premises"]) != sorted(texts):
                    return pending("The algebra appendix does not match the cited step.")
                if entry["kind"] == "Ratio":
                    if not ratio_algebra or not ratio_follows(premises, parsed):
                        return pending("The cited length relations do not establish this ratio step in the selected mode.")
                else:
                    if not angle_algebra or not angle_follows(premises, parsed, geometric_checks):
                        return pending("The cited directions do not establish this angle step in the selected mode.")
                step = {"rule": "AR:" + entry["kind"].lower(), "premises": ids}
            else:
                rule = label.partition(" ")[0]
                if ((rule not in TRIANGLE_RULES and rule != "r07" and (rule in ("r51", "r29")) != (":" in statement))
                        or not follows(rule, [known[key] for key in ids], parsed)):
                    return pending("A proof step did not follow from its cited premise under the selected rules.",
                                   step=int(number), rule=rule)
                step = {"rule": rule, **({"premise": ids[0]} if len(ids) == 1 else {"premises": ids})}
            steps.append({"step": int(number), **step, "conclusion": statement})
            known[target_id] = parsed
            earlier[statement] = target_id
        if algebra:
            return pending("An algebra appendix entry has no matching numbered step.")
        printed_goal, ref = goals.strip().split(" : Proved ")
        if (not re.fullmatch(r"\[(?:C)?\d+\]", ref) or known.get(ref[1:-1]) != target or
                fact(printed_goal) != target):
            return pending("The cited final fact could not be matched to the submitted goal.")
        return {"status": "verified", "steps": steps, "goal_reference": ref}
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        return pending("The printed facts are outside the current step-replay language.")
