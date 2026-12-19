"""Check generic Euclidean identities on the frozen Latvian entries without a DD-AR proof.

This is an independent exact calculation for a restricted construction language.
It parameterizes all free choices in supported clauses. A zero residual is
conditional on the named points, lines, and intersections being well defined.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import sympy as sp

from bench.latvia.construction import expand_intersection, second_intersection
from bench.latvia.translation_status import GT, ROOT, problem_line

OUTCOMES = ROOT / "results/latvia-domains/failure-audit/problem-outcomes.jsonl"
INITIAL = {"segment", "between", "triangle", "acute_triangle", "r_triangle", "iso_triangle", "iso_triangle0",
           "ieq_triangle", "iso_trapezoid", "trapezoid", "quadrangle", "eqdia_quadrangle", "eq_quadrangle"}
LINES = {"on_line", "on_pline", "on_pline0", "on_tline", "on_bline", "on_aline", "on_aline0", "s_angle", "lc_tangent",
         "iso_triangle_vertex", "iso_triangle_vertex_angle"}
DIRECT = {"free", "midpoint", "trisegment", "mirror", "reflect", "foot", "circle",
          "orthocenter", "parallelogram", "eq_triangle", "psquare", "intersection_lc",
          "on_circle", "on_circum", "between_bound", "shift", "eqdistance", "circumcenter"}
GOALS = {"coll", "para", "perp", "midp", "cong", "cyclic", "circle", "eqratio", "eqangle"}


class Unsupported(ValueError):
    """A construction, intersection, or predicate is outside the audited language."""


class Degenerate(ValueError):
    """A required nonzero geometric quantity vanishes identically."""


def point(x, y):
    return sp.ImmutableMatrix([x, y])


def normal(vector):
    return point(-vector[1], vector[0])


def det(a, b):
    return a[0] * b[1] - a[1] * b[0]


def reduced(expr):
    value = sp.factor(expr)
    return sp.S.Zero if value.is_zero is True else value


def clean(vector):
    return vector.applyfunc(reduced)


def divide(numerator, denominator):
    denominator = reduced(denominator)
    if denominator == 0:
        raise Degenerate("zero construction denominator")
    return reduced(numerator / denominator)


def projection(p, a, direction):
    return clean(a + direction * divide((p - a).dot(direction), direction.dot(direction)))


def meet(first, second):
    a, u = first
    b, v = second
    return clean(a + u * divide(det(b - a, v), det(u, v)))


def bisector(a, b):
    return (a + b) / 2, normal(b - a)


def parse(text):
    setup, goals = text.split("?")
    clauses = []
    for clause in setup.strip().split(";"):
        lhs, rhs = clause.split("=")
        clauses.append((lhs.split(), [call for part in rhs.split(",") for call in expand_intersection(part.split())]))
    return clauses, [goal.split() for goal in goals.strip().split(";")]


class Diagram:
    def __init__(self, signs):
        self.points = {}
        self.signs = iter(signs)
        self.parameters = []
        self.construction = ""
        self.intersection_witness = None

    def parameter(self):
        t = sp.Symbol(f"t{len(self.parameters) + 1}", real=True)
        self.parameters.append(t)
        return t

    def circle_point(self, center, radius):
        t = self.parameter()
        return center + ((1 - t**2) * radius + 2 * t * normal(radius)) / (1 + t**2)

    def initial(self, kind):
        origin, unit = point(0, 0), point(1, 0)
        if kind == "segment":
            return [point(self.parameter(), self.parameter()) for _ in range(2)] if self.points else [origin, unit]
        if kind == "between":
            return [point(self.parameter(), 0), origin, unit]
        if kind in ("triangle", "acute_triangle", "quadrangle"):
            pts = [origin, unit, point(self.parameter(), self.parameter())]
            if kind == "quadrangle":
                pts.append(point(self.parameter(), self.parameter()))
            return pts
        if kind == "r_triangle":
            return [origin, unit, point(0, self.parameter())]
        if kind in ("iso_triangle", "iso_triangle0"):
            return [point(0, self.parameter()), point(-1, 0), unit]
        if kind == "ieq_triangle":
            return [origin, unit, point(sp.S.Half, next(self.signs) * sp.sqrt(3) / 2)]
        if kind == "iso_trapezoid":
            t, h = self.parameter(), self.parameter()
            return [point(-1, 0), unit, point(t, h), point(-t, h)]
        if kind == "trapezoid":
            x, y, h = self.parameter(), self.parameter(), self.parameter()
            return [origin, unit, point(x, h), point(y, h)]
        if kind in ("eqdia_quadrangle", "eq_quadrangle"):
            c = point(self.parameter(), self.parameter())
            center, radius = (unit, c - origin) if kind == "eqdia_quadrangle" else (origin, c - unit)
            return [origin, unit, c, self.circle_point(center, radius)]
        raise Unsupported(kind)

    def line(self, op, pts, angle=None):
        if op in ("on_bline", "iso_triangle_vertex", "iso_triangle_vertex_angle"):
            return bisector(*pts)
        if op == "on_line":
            a, b = pts
            return a, b - a
        if op == "lc_tangent":
            a, center = pts
            return a, normal(a - center)
        if op == "on_aline":
            a, b, c, d, e = pts
            reference = b - a
            first, second = c - d, e - d
            # angle(ax, ab) = angle(dc, de), so rotate ab by the opposite angle.
            return a, first.dot(second) * reference - det(first, second) * normal(reference)
        if op == "on_aline0":
            a, b, c, d, e, f, g = pts
            first, second, reference = b - a, d - c, f - e
            return g, first.dot(second) * reference + det(first, second) * normal(reference)
        if op == "s_angle":
            a, b = pts
            theta = sp.Rational(angle.removesuffix("o")) * sp.pi / 180
            return b, (a - b) * sp.cos(theta) + normal(a - b) * sp.sin(theta)
        p, a, b = pts
        return p, b - a if op in ("on_pline", "on_pline0") else normal(b - a)

    def construct(self, op, pts):
        if op == "free":
            # Translate the first free point to the origin and use the second
            # as the unit x-axis, only while the diagram contains just that origin.
            if not self.points:
                return [point(0, 0)]
            if len(self.points) == 1:
                return [point(1, 0)]
            return [point(self.parameter(), self.parameter())]
        if op == "on_circum":
            a, b, c = pts
            center = meet(bisector(a, b), bisector(a, c))
            return self.construct("on_circle", [center, a])
        if op == "on_circle":
            center, radius = pts
            return [self.circle_point(center, radius - center)]
        if op in {"midpoint", "trisegment", "psquare", "eq_triangle", "between_bound"}:
            a, b = pts
            v = b - a
            if op == "midpoint":
                return [(a + b) / 2]
            if op == "trisegment":
                return [a + v / 3, a + 2 * v / 3]
            if op == "psquare":
                return [a + normal(v)]
            if op == "eq_triangle":
                return [(a + b + next(self.signs) * sp.sqrt(3) * normal(v)) / 2]
            return [a + self.parameter() * v]
        if op == "mirror":
            a, center = pts
            return [2 * center - a]
        if op in ("simtri", "simtrir", "contri", "contrir"):
            a, b, c, p, *other = pts
            ab, ac = b - a, c - a
            if other:
                q, = other
            else:
                q = self.circle_point(p, ab)
            uv = q - p
            scale = ab.dot(ab)
            orientation = -1 if op.endswith("r") else 1
            r = p + divide(ab.dot(ac), scale) * uv + orientation * divide(det(ab, ac), scale) * normal(uv)
            return [r] if other else [q, r]
        a, b, c = pts
        if op in ("reflect", "foot"):
            h = projection(a, b, c - b)
            return [h if op == "foot" else 2 * h - a]
        if op == "parallelogram":
            return [a - b + c]
        if op in ("circle", "circumcenter"):
            return [meet(bisector(a, b), bisector(a, c))]
        if op == "eqdistance":
            return [self.circle_point(a, c - b)]
        if op == "shift":
            return [a + b - c]
        if op == "orthocenter":
            return [meet((a, normal(c - b)), (b, normal(c - a)))]
        if op == "intersection_lc":
            # c is already on the circle centred at b. Its second intersection
            # with line ac is its reflection in the chord midpoint.
            return [2 * projection(b, a, c - a) - c]
        raise Unsupported(op)

    def clause(self, names, calls):
        if len(set(names)) != len(names) or set(names) & self.points.keys():
            raise ValueError(f"Repeated point name in {names}")
        self.construction = ", ".join(" ".join(call) for call in calls)
        self.intersection_witness = None
        if len(calls) == 1 and calls[0][0] in INITIAL:
            if (self.points and calls[0][0] != "segment") or calls[0][1:] != names:
                raise Unsupported(f"noninitial figure {calls[0][0]}")
            values = self.initial(calls[0][0])
        elif pair := second_intersection(calls):
            first, second = pair
            if second[0] == "on_circle":
                a, b = self.points[first[2]], self.points[second[2]]
                self.intersection_witness = first[3]
                vertex = self.points[self.intersection_witness]
                values = [2 * projection(vertex, a, b - a) - vertex]
            else:
                a, direction = self.line(second[0], [self.points[name] for name in second[2:]])
                if first[0] == "on_circum":
                    parents = [self.points[name] for name in first[2:]]
                    center, = self.construct("circle", parents)
                else:
                    center = self.points[first[2]]
                radius = self.points[first[2] if first[0] == "on_circum" else first[3]] - center
                candidates = second[2:4] if second[0] == "on_line" else second[2:3]
                anchors = []
                for name in candidates:
                    offset = self.points[name] - center
                    if reduced(offset.dot(offset) - radius.dot(radius)) == 0:
                        anchors.append(name)
                if not anchors:
                    raise Unsupported("The secant has no named, established point on the circle.")
                if len(anchors) != 1:
                    raise Degenerate("The two intersections are already named points.")
                self.intersection_witness, = anchors
                values = [2 * projection(center, a, direction) - self.points[self.intersection_witness]]
        else:
            lines = []
            values = None
            for op, *args in calls:
                if op == "s_angle":
                    a, b, x, degree = args
                    if [x] != names:
                        raise Unsupported("noncanonical s_angle outputs")
                    lines.append(self.line(op, [self.points[a], self.points[b]], degree))
                    continue
                if args[:len(names)] != names:
                    raise Unsupported(f"noncanonical {op} outputs")
                pts = [self.points[n] for n in args[len(names):]]
                if op in LINES:
                    lines.append(self.line(op, pts))
                elif len(calls) == 1:
                    values = self.construct(op, pts)
                else:
                    raise Unsupported(f"joint construction containing {op}")
            if lines:
                if len(lines) == 2:
                    values = [meet(*lines)]
                elif len(lines) == 1:
                    a, v = lines[0]
                    values = [a + self.parameter() * v]
                else:
                    raise Unsupported("intersection of more than two lines")
        self.points.update((n, clean(v)) for n, v in zip(names, values, strict=True))

    def residuals(self, goal):
        op, *names = goal
        pts = [self.points[n] for n in names]
        if op == "coll":
            a, b, c = pts
            return [det(b - a, c - a)]
        if op == "midp":
            m, a, b = pts
            return list(2 * m - a - b)
        if op == "cyclic":
            a, b, c, d = pts
            if reduced(det(b - a, c - a)) == 0:
                raise Degenerate("circle through collinear points")
            # Translate a to the origin and expand the circle determinant.
            u, v, w = b - a, c - a, d - a
            return [u.dot(u) * det(v, w) - v.dot(v) * det(u, w) + w.dot(w) * det(u, v)]
        if op == "circle":
            o, a, b, c = pts
            u, v, w = a - o, b - o, c - o
            return [u.dot(u) - v.dot(v), u.dot(u) - w.dot(w)]
        dirs = [b - a for a, b in zip(pts[::2], pts[1::2], strict=True)]
        if any(all(reduced(component) == 0 for component in v) for v in dirs):
            raise Degenerate(f"zero segment in {op}")
        if op == "eqangle":
            u, v, w, z = dirs
            return [det(u, v) * w.dot(z) - det(w, z) * u.dot(v)]
        if op == "eqratio":
            u, v, w, z = [d.dot(d) for d in dirs]
            return [u * z - v * w]
        u, v = dirs
        if op == "para":
            return [det(u, v)]
        if op == "perp":
            return [u.dot(v)]
        if op == "cong":
            return [u.dot(u) - v.dot(v)]
        raise Unsupported(op)


def check(text):
    clauses, goals = parse(text)
    ops = [c[0] for _, calls in clauses for c in calls]
    unsupported = (set(ops) - INITIAL - DIRECT - LINES) | ({g[0] for g in goals} - GOALS)
    if unsupported:
        return {"outcome": "outside language", "unsupported": sorted(unsupported)}
    branches = []
    identity = True
    count = sum(op in ("eq_triangle", "ieq_triangle") for op in ops)
    for signs in itertools.product((-1, 1), repeat=count):
        diagram = Diagram(signs)
        try:
            for names, calls in clauses:
                diagram.clause(names, calls)
            checked = []
            for goal in goals:
                diagram.construction = " ".join(goal)
                residuals = [reduced(e) for e in diagram.residuals(goal)]
                identity = identity and all(value == sp.S.Zero for value in residuals)
                checked.append({"goal": " ".join(goal), "residuals": list(map(str, residuals))})
        except (Unsupported, Degenerate) as exc:
            return {"outcome": "unsupported intersection" if isinstance(exc, Unsupported) else "degenerate",
                    "clause": diagram.construction, "reason": str(exc)}
        branches.append({"equilateral_signs": list(signs), "parameters": len(diagram.parameters),
                         "goals": checked})
    return {"outcome": "identity" if identity else "nonzero residual", "branches": branches}


def audit():
    results = []
    for line in OUTCOMES.read_text().splitlines():
        source = json.loads(line)
        if "proved" in (*source["original"].values(), *source["merge_retry"].values()):
            continue
        path = GT / (str(Path(source["name"]).relative_to("latvia")) + ".txt")
        text = problem_line(path)
        if not text or hashlib.sha256(text.encode()).hexdigest() != source["formalization_sha256"]:
            raise ValueError(f"Frozen formalization changed: {path}")
        print(source["name"], flush=True)
        results.append({"name": source["name"], "formalization_sha256": source["formalization_sha256"],
                        **check(text)})
    return {"source_outcomes_sha256": hashlib.sha256(OUTCOMES.read_bytes()).hexdigest(),
            "sympy_version": sp.__version__, "cases": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
