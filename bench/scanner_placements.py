"""Check source-specific positions on a saved original drawing without running a solver."""
import argparse
import hashlib
import json
import math
from pathlib import Path


REGISTER = Path(__file__).resolve().parents[1] / "results/scanner-evaluation/ievadu-parbaude.json"
TOL = 1e-8  # Lengths are normalized by the longest side of the source triangle.


def cross(u, v):
    return (u.conjugate() * v).imag


def dot(u, v):
    return (u.conjugate() * v).real


def direction(u):
    if abs(u) <= TOL:
        raise ValueError("Sakrīt punkti, kas nosaka taisni vai staru.")
    return u / abs(u)


def side(a, b, p):
    return cross(direction(b - a), p - a)


def segment(p, a, b, *, closed=False):
    axis = direction(b - a)
    if abs(cross(axis, p - a)) > TOL:
        return False
    along = dot(axis, p - a)
    if closed:
        return -TOL <= along <= abs(b - a) + TOL
    return TOL < along < abs(b - a) - TOL


def convex(*points):
    if len(points) < 3:
        return False
    distances = [side(points[i - 1], vertex, point)
                 for i, vertex in enumerate(points)
                 for j, point in enumerate(points) if j not in (i, (i - 1) % len(points))]
    return min(distances) > TOL or max(distances) < -TOL


def opposite(a, b, p, q):
    first, second = sorted((side(a, b, p), side(a, b, q)))
    return first < -TOL and second > TOL


def acute(a, b, c):
    return abs(side(a, b, c)) > TOL and all(
        dot(direction(u - v), direction(w - v)) > TOL for u, v, w in ((a, b, c), (b, c, a), (c, a, b))
    )


def scalene(a, b, c):
    lengths = sorted((abs(a - b), abs(b - c), abs(c - a)))
    return lengths[1] - lengths[0] > TOL and lengths[2] - lengths[1] > TOL


def ray(p, a, b):
    axis = direction(b - a)
    return abs(cross(axis, p - a)) <= TOL and dot(axis, p - a) > TOL


def inside_triangle(p, a, b, c):
    distances = (side(a, b, p), side(b, c, p), side(c, a, p))
    return min(distances) > TOL or max(distances) < -TOL


def inside_quadrilateral(p, a, b, c, d):
    vertices = a, b, c, d
    distances = [side(vertices[i - 1], vertex, p) for i, vertex in enumerate(vertices)]
    return convex(*vertices) and (min(distances) > TOL or max(distances) < -TOL)


def interior_angle(a, b, c, degrees):
    cosine = dot(direction(a - b), direction(c - b))
    return abs(cosine - math.cos(math.radians(degrees))) <= TOL


def equal_interior_angles(a, b, c, d, e, f):
    first = dot(direction(a - b), direction(c - b))
    second = dot(direction(d - e), direction(f - e))
    return abs(first - second) <= TOL


def circumcircle_offset(p, a, b, c):
    u, v = b - a, c - a
    determinant = 2 * cross(u, v)
    if abs(determinant) <= TOL:
        raise ValueError("Trīs punkti nenosaka vienu riņķa līniju.")
    center = a + 1j * (u * abs(v) ** 2 - v * abs(u) ** 2) / determinant
    radius = abs(center - a)
    return (abs(p - center) - radius) / max(1.0, radius)


def internal_bisector(p, a, b, c):
    # From vertex A, the sum of the two unit side vectors points into the angle.
    if abs(side(a, b, c)) <= TOL:
        return False
    axis = direction(direction(b - a) + direction(c - a))
    ray = direction(p - a)
    return abs(cross(axis, ray)) <= TOL and dot(axis, ray) > 0


def nearer_circle_hit(q, a, b, center):
    # Q is already on the circle. Reflect it across the foot of the center
    # on AB to locate the other intersection along the segment.
    axis = direction(b - a)
    if not segment(q, a, b, closed=True):
        return False
    along = dot(q - a, axis)
    other = 2 * dot(center - a, axis) - along
    return along + TOL < other <= abs(b - a) + TOL


PREDICATES = {
    "acute": acute, "different": lambda a, b: abs(a - b) > TOL,
    "open_segment": segment, "segment": lambda p, a, b: segment(p, a, b, closed=True),
    "convex": convex, "opposite": opposite, "internal_bisector": internal_bisector,
    "scalene": scalene, "ray": ray, "inside_triangle": inside_triangle,
    "inside_quadrilateral": inside_quadrilateral,
    "angle_60": lambda a, b, c: interior_angle(a, b, c, 60),
    "angle_15": lambda a, b, c: interior_angle(a, b, c, 15),
    "equal_interior_angles": equal_interior_angles,
    "nearer_circle_hit": nearer_circle_hit,
    "noncollinear": lambda a, b, c: abs(side(a, b, c)) > TOL,
    "nonparallel": lambda a, b, c, d: abs(cross(direction(b - a), direction(d - c))) > TOL,
    "inside_circumcircle": lambda p, a, b, c: circumcircle_offset(p, a, b, c) < -TOL,
    "outside_circumcircle": lambda p, a, b, c: circumcircle_offset(p, a, b, c) > TOL,
    "off_circumcircle": lambda p, a, b, c: abs(circumcircle_offset(p, a, b, c)) > TOL,
}


def figure_points(figure):
    if not isinstance(figure, list) or not figure:
        raise ValueError("Trūkst skenera saglabātās sākuma figūras.")
    points = {}
    for row in figure:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("Koordinātu rindā vajadzīgs punkta vārds un divi skaitļi.")
        name, x, y = row
        if not isinstance(name, str) or name in points:
            raise ValueError("Punktu vārdiem jābūt unikāliem.")
        if any(type(n) not in (int, float) or not math.isfinite(n) for n in (x, y)):
            raise ValueError("Koordinātām jābūt galīgiem skaitļiem.")
        points[name] = complex(x, y)
    return points


def normalized_points(figure):
    points = figure_points(figure)
    a, b, c = (points[k] for k in "abc")
    scale = max(abs(a - b), abs(b - c), abs(c - a))
    if not math.isfinite(scale) or scale == 0:
        raise ValueError("Trijstūrim ABC nevar noteikt mērogu.")
    return {k: (v - a) / scale for k, v in points.items()}


def placement_reviews(*cohorts):
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    cohorts = cohorts or ("usamo",)
    reviews = {}
    if "usamo" in cohorts:
        reviews.update((r["id"], r) for r in register["usamo"] if "placement_review" in r)
    if "latvian" in cohorts:
        from bench.scanner_holdout import draft_targets

        targets = draft_targets(register)["latvian"]
        for row in register["latvian"]:
            checks = row.get("source_domain_review", {}).get("checks")
            if not checks:
                continue
            for ident, draft in targets[row["id"]].items():
                reviews[ident] = {"id": ident, "revised_draft": draft, "placement_review": {
                    "draft_sha256": hashlib.sha256(draft.encode()).hexdigest(), "checks": checks}}
    return reviews


def check_drawing(row, result):
    review = row["placement_review"]
    text = result.get("input")
    if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != review["draft_sha256"]:
        raise ValueError("Skenera ievade atšķiras no pārskatītās skices.")
    if not review["checks"]:
        figure_points(result.get("original_figure"))
        return []
    points = normalized_points(result.get("original_figure"))
    failed = []
    for expression, label in review["checks"]:
        op, *args = expression.split()
        try:
            passed = PREDICATES[op](*(points[name] for name in args))
        except ValueError:
            passed = False
        if not passed:
            failed.append(label)
    return failed


def main():
    parser = argparse.ArgumentParser(description="Pārbaudīt avota novietojumus skenera saglabātajā sākuma figūrā.")
    parser.add_argument("report", type=Path, help="Viena skenera atbilde vai krājuma mērījuma JSON.")
    parser.add_argument("id", help="Uzdevuma identifikators ievadu pārbaudes reģistrā.")
    args = parser.parse_args()
    try:
        row = placement_reviews("latvian", "usamo").get(args.id)
        if row is None:
            raise ValueError("Šim identifikatoram nav sagatavota novietojumu pārbaude.")
        report = json.loads(args.report.read_text())
        if not isinstance(report, dict):
            raise ValueError("Nepazīstams skenera datnes formāts.")
        if "results" in report:
            records = [(r["policy"], r["result"]) for r in report["results"] if r["id"] == args.id]
        else:
            records = [(report.get("policy", ""), report)]
        if not records:
            raise ValueError("Datnē nav šā uzdevuma ierakstu.")
        ok = True
        for policy, result in records:
            try:
                failed = check_drawing(row, result)
            except (KeyError, ValueError) as exc:
                failed = [f"Pārbaudei trūkst datu vai ievade neder ({exc})."]
            ok = ok and not failed
            print(args.id, policy, result.get("rule_set", ""), result.get("ar_mode", ""),
                  " / ".join(failed) if failed else "Reģistrētie novietojumi atbilst.")
        return 0 if ok else 1
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"Neizdevās nolasīt novietojumu pārbaudi: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
