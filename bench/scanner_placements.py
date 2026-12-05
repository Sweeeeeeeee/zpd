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
    distances = [side(points[i-2], points[i-1], p) for i, p in enumerate(points)]
    return min(distances) > TOL or max(distances) < -TOL


def opposite(a, b, p, q):
    first, second = sorted((side(a, b, p), side(a, b, q)))
    return first < -TOL and second > TOL


def acute(a, b, c):
    return abs(side(a, b, c)) > TOL and all(
        dot(direction(u - v), direction(w - v)) > TOL for u, v, w in ((a, b, c), (b, c, a), (c, a, b))
    )


def internal_bisector(p, a, b, c):
    # From vertex A, the sum of the two unit side vectors points into the angle.
    if abs(side(a, b, c)) <= TOL:
        return False
    axis = direction(direction(b - a) + direction(c - a))
    ray = direction(p - a)
    return abs(cross(axis, ray)) <= TOL and dot(axis, ray) > 0


PREDICATES = {
    "acute": acute, "different": lambda a, b: abs(a - b) > TOL,
    "open_segment": segment, "segment": lambda p, a, b: segment(p, a, b, closed=True),
    "convex": convex, "opposite": opposite, "internal_bisector": internal_bisector,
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


def placement_reviews():
    rows = json.loads(REGISTER.read_text())["usamo"]
    return {r["id"]: r for r in rows if "placement_review" in r}


def check_drawing(row, result):
    review = row["placement_review"]
    text = result.get("input")
    if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != review["draft_sha256"]:
        raise ValueError("Skenera ievade atšķiras no pārskatītās skices.")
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
    parser = argparse.ArgumentParser(description="Pārbaudīt USAMO avota novietojumus skenera saglabātajā sākuma figūrā.")
    parser.add_argument("report", type=Path, help="Viena skenera atbilde vai krājuma mērījuma JSON.")
    parser.add_argument("id", help="Uzdevuma identifikators ievadu pārbaudes reģistrā.")
    args = parser.parse_args()
    try:
        row = placement_reviews().get(args.id)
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
