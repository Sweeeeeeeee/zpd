"""Prove existence and required point distinctions for a single proposed point."""

from dataclasses import dataclass
from fractions import Fraction

from bench.scanner_certificate import perpendicular_bisector


@dataclass(frozen=True)
class Auxiliary:
    clause: str
    point: str
    distinct_from: frozenset[str]
    construction: str
    parents: tuple[str, ...]
    justification: str

    def segment_is_defined(self, a, b):
        """Check endpoints whenever a proof fact uses the new point."""
        if self.point == a:
            return b in self.distinct_from
        if self.point == b:
            return a in self.distinct_from
        return True

    def certificate(self):
        return {
            "status": "verified",
            "construction": self.construction,
            "clause": self.clause,
            "point": self.point,
            "parents": list(self.parents),
            "distinct_from": sorted(self.distinct_from),
            "justification": self.justification,
        }


def affine_points(clauses):
    """Use coefficients relative to an initial segment or noncollinear triangle."""
    head, body = clauses[0].split(" = ")
    names, (operation, *args) = head.split(), body.split()
    arity = {"segment": 2, "triangle": 3, "acute_triangle": 3}.get(operation)
    if args != names or len(names) != arity:
        return {}
    points = {name: tuple(Fraction(i == j) for j in range(arity))
              for i, name in enumerate(names)}
    for clause in clauses[1:]:
        head, body = clause.split(" = ")
        call = body.split()
        if len(call) == 4 and call[:2] == ["midpoint", head] and all(p in points for p in call[2:]):
            a, b = (points[p] for p in call[2:])
            points[head] = tuple((x + y) / 2 for x, y in zip(a, b, strict=True))
    return points


def noncollinear(points, parents):
    if any(p not in points or len(points[p]) != 3 for p in parents):
        return False
    a, b, c = (points[p] for p in parents)
    return (b[1] - a[1]) * (c[2] - a[2]) != (b[2] - a[2]) * (c[1] - a[1])


def circumcenter_justification(setup, points, parents):
    if noncollinear(points, parents):
        return "The vertices are noncollinear in the original triangle."
    for clause in setup.split("; "):
        for expression in clause.partition(" = ")[2].split(", "):
            operation, *args = expression.split()
            if operation != "midpoint":
                continue
            midpoint, a, b = args
            if midpoint in parents or not {a, b} < set(parents):
                continue
            vertex, = set(parents) - {a, b}
            metric = perpendicular_bisector(setup, f"perp {vertex} {midpoint} {a} {b}")
            if metric is not None:
                return (f"{vertex} is equidistant from {a} and {b} and differs from their midpoint "
                        f"{midpoint}. A point on {a}{b} equidistant from {a} and {b} must be {midpoint}.")
    return None


def equivalent_construction(name, body):
    calls = body.split(", ")
    if len(calls) == 1:
        return calls[0].split()
    if len(calls) != 2:
        return []
    left, right = sorted(call.split() for call in calls)
    if not all(len(call) >= 4 and call[1] == name for call in (left, right)):
        return []
    if left[0] == right[0] == "on_bline" and len(left) == len(right) == 4:
        vertices = set(left[2:]) | set(right[2:])
        if len(set(left[2:])) == len(set(right[2:])) == 2 and len(vertices) == 3:
            return ["circle", name, *sorted(vertices)]
    if left[0] == "on_bline" and right[0] == "on_line" and len(left) == len(right) == 4:
        if sorted(left[2:]) == sorted(right[2:]):
            return ["midpoint", name, *left[2:]]
    if left[0] == "on_line" and right[0] == "on_tline" and len(left) == 4 and len(right) == 5:
        if sorted(left[2:]) == sorted(right[3:]):
            return ["foot", name, *right[2:]]
    return []


def certify_construction(problem, proposals, *, decoded=False):
    """Admit only constructions that exist throughout the original figure's domain."""
    if len(proposals) != 1 or not isinstance(proposals[0], dict):
        return None
    proposal = proposals[0]
    clauses = proposal.get("clauses")
    if not decoded and proposal.get("source") != "heuristics":
        return None
    if not isinstance(clauses, list) or len(clauses) != 1:
        return None
    clause, = clauses
    if not isinstance(clause, str) or clause.count(" = ") != 1:
        return None
    name, body = clause.split(" = ")
    tokens = equivalent_construction(name, body) if decoded else body.split()
    if len(tokens) < 2:
        return None
    operation, output, *parents = tokens
    if output != name or not name.isascii() or not name.isalnum() or not name[0].islower():
        return None
    original = problem.split(" ? ")[0].split("; ")
    known = {p for item in original for p in item.split(" = ")[0].split()}
    if name in known or len(parents) != len(set(parents)) or not set(parents) <= known:
        return None
    points = affine_points(original)
    if operation == "midpoint" and len(parents) == 2:
        distinct = set(parents)
        if all(p in points for p in parents):
            a, b = (points[p] for p in parents)
            midpoint = tuple((x + y) / 2 for x, y in zip(a, b, strict=True))
            if midpoint in points.values():
                return None
            distinct.update(points)
        reason = "The average of two distinct endpoints exists uniquely and differs from each endpoint."
    elif operation == "circle" and len(parents) == 3:
        reason = circumcenter_justification(problem.split(" ? ", 1)[0], points, parents)
        if reason is None:
            return None
        distinct = set(parents)
        reason += " The perpendicular bisectors of the three vertices meet at a unique center with positive radius."
    elif operation == "foot" and len(parents) == 3 and noncollinear(points, parents):
        distinct = {parents[0]}
        reason = "Orthogonal projection onto the line through the last two points exists uniquely and differs from the first point, which is off that line."
    else:
        return None
    return Auxiliary(clause, name, frozenset(distinct), operation, tuple(parents), reason)
