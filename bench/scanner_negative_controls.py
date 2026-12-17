"""Check false-goal controls on drawings with verified JGEXDiv transcripts."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from time import perf_counter

from bench.latvia.scan import write_json
from bench.scanner_certificate import goal_certificate
from bench.scanner_jgexdiv import EXPECTED_BLOB, load_cases
from bench.scanner_solver import validate_problem


def mutations(problem, points):
    setup, goal = problem.split(" ? ")
    predicate, *names = goal.split()
    for i, original in enumerate(names):
        for candidate in points:
            if candidate != original and candidate not in names:
                changed = [*names[:i], candidate, *names[i + 1:]]
                yield "substitute_vertex", f"{setup} ? {' '.join((predicate, *changed))}"
    for i, j in combinations(range(len(names)), 2):
        if names[i] != names[j]:
            changed = names.copy()
            changed[i], changed[j] = changed[j], changed[i]
            yield "exchange_vertices", f"{setup} ? {' '.join((predicate, *changed))}"
    for a, b, c in combinations(points, 3):
        yield "false_right_angle", f"{setup} ? perp {a} {b} {a} {c}"


def check(dataset, report_path):
    from newclid.jgex.formulation import JGEXFormulation
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import nc_problem_is_valid
    from bench.latvia.exact_coordinates import Diagram, point

    raw = report_path.read_bytes()
    report = json.loads(raw)
    if report["dataset_blob"] != EXPECTED_BLOB:
        raise ValueError("The archived trials use a different dataset.")
    inputs = {record["row"]: (record, problem) for record, problem in load_cases(dataset) if problem is not None}
    controls, excluded = [], []
    for record in report["records"]:
        deduction = record.get("measurements", {}).get("deduction", {})
        if not deduction.get("verified_in_budget"):
            continue
        row = record["row"]
        source, problem = inputs[row]
        if record["input_sha256"] != source["input_sha256"]:
            raise ValueError(f"Input changed for JGEXDiv row {row}.")
        drawing = JGEXProblemBuilder(rng=0).with_problem_from_txt(problem).build()
        coords = [[str(point.name), float(point.num.x), float(point.num.y)] for point in drawing.points]
        digest = sha256(json.dumps(coords, sort_keys=True).encode()).hexdigest()
        if digest != deduction["figure_sha256"]:
            raise ValueError(f"The original drawing changed for JGEXDiv row {row}.")
        coordinates = {name: complex(x, y) for name, x, y in coords}
        origin = next(iter(coordinates.values()))
        scale = max(abs(a - b) for a, b in combinations(coordinates.values(), 2))
        normalized = {name: (z - origin) / scale for name, z in coordinates.items()}
        numeric = Diagram(())
        numeric.points = {name: point(z.real, z.imag) for name, z in normalized.items()}
        for edit, mutant in mutations(problem, sorted(coordinates)):
            try:
                mutant = validate_problem(mutant)
                goal = mutant.split(" ? ")[1]
                residual = max(abs(float(value)) for value in numeric.residuals(goal.split()))
            except ValueError:
                continue
            if residual < 1e-6:
                continue
            goals = JGEXFormulation.from_text(mutant).goals
            if not nc_problem_is_valid(drawing.with_new(new_goals=goals)):
                started = perf_counter()
                certificate = goal_certificate(mutant, reuse_imports=True)
                controls.append({"row": row, "id": record["id"], "original_figure_sha256": digest,
                                 "original_goal": problem.split(" ? ")[1], "false_goal": goal, "goal_edit": edit,
                                 "normalized_numeric_residual": residual,
                                 "certificate": certificate, "seconds": perf_counter() - started})
                break
        else:
            excluded.append(row)
    return {"scope": "One false goal per eligible original, requiring a numeric counterexample on its saved drawing",
            "dataset_blob": EXPECTED_BLOB, "report_sha256": sha256(raw).hexdigest(), "controls": controls,
            "no_control_rows": excluded,
            "certificate_status": dict(Counter(row["certificate"]["status"] for row in controls))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, check(args.dataset, args.report))
