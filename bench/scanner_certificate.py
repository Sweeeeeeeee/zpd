"""Replay a small rational-coordinate construction without the DD-AR proof graph."""

import json
import multiprocessing
import os
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
TIME_LIMIT = 6
HOSTED_WALL_LIMIT = 12  # The shared server may suspend the process between CPU slices.
INITIAL = {"segment", "triangle", "acute_triangle", "quadrangle"}
DERIVED = {"free", "midpoint", "circle", "foot", "orthocenter"}
GOALS = {"coll", "midp", "para", "perp", "cong"}


def perpendicular_bisector(setup, goal):
    """Prove a perpendicular-bisector goal from explicitly given radii and a midpoint."""
    op, *names = goal.split()
    if op != "perp" or len(set(names)) != 4:
        return None
    sides = defaultdict(list)
    midpoints = {}

    def side(a, b):
        return tuple(sorted((a, b)))

    def equal(left, right, source):
        sides[left].append((right, source))
        sides[right].append((left, source))

    for clause in setup.split("; "):
        for expression in clause.split(" = ")[1].split(", "):
            cmd, *args = expression.split()
            if cmd == "midpoint":
                m, a, b = args
                midpoints[m] = side(a, b)
            elif cmd == "on_circle":
                x, o, a = args
                equal(side(o, x), side(o, a), expression)
            elif cmd == "circle":
                o, a, b, c = args
                equal(side(o, a), side(o, b), expression)
                equal(side(o, a), side(o, c), expression)
    for direction, base in ((names[:2], names[2:]), (names[2:], names[:2])):
        a, b = base
        for m, x in (direction, direction[::-1]):
            if midpoints.get(m) != side(a, b):
                continue
            start, end = side(x, a), side(x, b)
            queue, previous = deque([start]), {start: None}
            while queue and end not in previous:
                node = queue.popleft()
                for other, source in sides[node]:
                    if other not in previous:
                        previous[other] = (node, source)
                        queue.append(other)
            if end not in previous:
                continue
            chain, node = [], end
            while node != start:
                parent, reason = previous[node]
                chain.append(f"|{' '.join(parent)}| = |{' '.join(node)}| by {reason}")
                node = parent
            steps = list(reversed(chain))
            steps.extend([f"{m} = ({a} + {b})/2 by the input midpoint definition.",
                          f"2({x} − {m})·({b} − {a}) = |{x} − {a}|² − |{x} − {b}|² by expansion."])
            return {"status": "verified", "method": "Perpendicular-bisector identity", "goal": goal, "steps": steps,
                    "assumptions": ["The input construction holds and both lines in the goal have distinct endpoints."],
                    "criterion": "Difference of the two squared distances", "residuals": ["0"]}
    return None


def _bounded_calculation(problem):
    import resource

    memory = 512 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    resource.setrlimit(resource.RLIMIT_CPU, (TIME_LIMIT, TIME_LIMIT))
    return calculate(problem)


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


def goal_certificate(problem, *, reuse_imports=False):
    """Check validated, normalized scanner input with a separate bounded process."""
    setup, goal = problem.split(" ? ")
    clauses = setup.split("; ")
    operations = [clause.split(" = ")[1].split()[0] for clause in clauses]
    if (goal.split()[0] not in GOALS or len(clauses) > 10 or "," in setup or
            operations[0] not in INITIAL or not set(operations[1:]) <= DERIVED):
        metric = perpendicular_bisector(setup, goal)
        if metric is not None:
            return metric
        return {"status": "outside_scope", "reason": "This construction or goal is outside the coordinate checker."}
    try:
        if reuse_imports and len(os.listdir("/proc/self/task")) == 1:
            return _hosted_certificate(problem)
        run = subprocess.run(
            [sys.executable, "-m", "bench.scanner_certificate"], input=problem, cwd=ROOT,
            capture_output=True, text=True, timeout=TIME_LIMIT, check=True,
        )
        return json.loads(run.stdout)
    except subprocess.TimeoutExpired as exc:
        return {"status": "limit", "reason": f"The independent calculation reached its {exc.timeout}-second wall limit."}
    except (subprocess.CalledProcessError, ValueError):
        return {"status": "unavailable", "reason": "The independent checker could not finish this calculation."}


def calculate(problem):
    from bench.latvia.exact_coordinates import Diagram, Degenerate, Unsupported, det, parse, reduced

    clauses, (goal,) = parse(problem)
    diagram = Diagram(())
    conditions = ["The first two vertices are distinct. A Euclidean similarity places them at (0, 0) and (1, 0)."]
    if clauses[0][1][0][0] == "acute_triangle":
        conditions.append("The source triangle is acute. The identity is tested on all nondegenerate triangles for which the constructions are defined.")
    steps = []
    try:
        for names, calls in clauses:
            (op, *args), = calls
            parents = args[len(names):]
            pts = [diagram.points[n] for n in parents]
            if op in ("circle", "foot", "orthocenter"):
                a, b, c = pts
                if reduced(det(b - a, c - a)) == 0:
                    raise Degenerate("the three input points are identically collinear")
                conditions.append(" ".join(parents) + " must be noncollinear for " + op + ".")
            diagram.clause(names, calls)
            for name in names:
                coordinates = diagram.points[name]
                for other, p in diagram.points.items():
                    if name != other and all(reduced(e) == 0 for e in coordinates - p):
                        raise Degenerate(f"{name} and {other} coincide identically")
                x, y = map(str, coordinates)
                if len(x) + len(y) > 1200:
                    return {"status": "limit", "reason": "The coordinate expressions exceed the display limit."}
                steps.append(f"{name} = ({x}, {y})   [{op} {' '.join(parents)}]".replace(" ]", "]"))
        if goal[0] in ("coll", "midp") and len(set(goal[1:])) != 3:
            raise Degenerate("the goal needs three distinct points")
        residuals = [reduced(value) for value in diagram.residuals(goal)]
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
        "coll": "Determinant of the two vectors from the first point",
    }
    return {
        "status": "verified", "method": "Exact coordinates", "goal": " ".join(goal), "steps": steps, "assumptions": conditions,
        "criterion": criterion[goal[0]], "residuals": [str(v) for v in residuals],
        "parameters": [str(t) for t in diagram.parameters],
    }


if __name__ == "__main__":
    print(json.dumps(_bounded_calculation(sys.stdin.read())))
