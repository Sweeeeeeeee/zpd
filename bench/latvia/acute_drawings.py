"""Audit triangle acuteness in the same goal-blind draws as the frozen Latvian study."""

import argparse
import hashlib
import inspect
import json
import math
import os
import platform
from importlib.metadata import version
from pathlib import Path

from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.jgex.sketch import sketch_acute_triangle

from bench.latvia.fresh_drawings import END, FIRST, MIN_DISTANCE, summarize
from bench.latvia.scan import accepted_cases
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.check_figure import check_figure

MANIFEST = ROOT / "results/latvia-domains/completed/original-inputs.json"
DRAWINGS = ROOT / "results/latvia-audit/fresh-drawings.json"
COSINE_TOLERANCE = 1e-9


def angle_cosines(vertices):
    """Return the cosines at three vertices in the order supplied."""
    values = []
    for i, vertex in enumerate(vertices):
        u, v = vertices[i - 1] - vertex, vertices[i - 2] - vertex
        cosine = (u.real * v.real + u.imag * v.imag) / (abs(u) * abs(v))
        values.append(max(-1.0, min(1.0, cosine)))
    return values


def measure_case(name, text, form, triangles, frozen):
    observed = {"name": name, "formalization_sha256": frozen["formalization_sha256"],
                "unbuilt": [], "degenerate": [], "failed_goals": [], "all_goals_hold": 0}
    violations = []
    goal_blind = JGEXFormulation(name="check", setup_clauses=form.setup_clauses, goals=())
    rows = check_figure(text, seeds=END)[FIRST:]
    if [row.seed for row in rows] != list(range(FIRST, END)):
        raise ValueError(f"Missing or reordered drawing seeds for {name}")
    for row in rows:
        if not row.built:
            observed["unbuilt"].append(row.seed)
            continue
        if row.min_distance is not None and row.min_distance < MIN_DISTANCE:
            observed["degenerate"].append(row.seed)
            continue
        if not row.goals:
            raise ValueError(f"No encoded goals for {name} at seed {row.seed}")
        failed = [goal for goal, passed in row.goals.items() if not passed]
        if failed:
            observed["failed_goals"].append({"seed": row.seed, "goals": failed})
        else:
            observed["all_goals_hold"] += 1

        setup = JGEXProblemBuilder(rng=row.seed).with_problem(goal_blind).build(
            max_attempts_to_satisfy_goals_numerically=1
        )
        coords = {p.name: complex(p.num.x, p.num.y) for p in setup.points}
        for vertices in triangles:
            cosines = angle_cosines([coords[point] for point in vertices])
            minimum = min(cosines)
            if minimum <= COSINE_TOLERANCE:
                violations.append({
                    "seed": row.seed, "vertices": vertices,
                    "classification": "obtuse" if minimum < -COSINE_TOLERANCE else "near_right",
                    "cosines": [round(cosine, 12) for cosine in cosines],
                    "angles_degrees": [round(math.degrees(math.acos(cosine)), 9) for cosine in cosines],
                    "all_encoded_goals_hold": not failed,
                })
    if observed != frozen:
        raise ValueError(f"Drawing replay differs from the frozen audit for {name}")
    return {**observed, "violations": violations}


def audit():
    manifest = json.loads(MANIFEST.read_text())
    python = platform.python_version()
    packages = {name: version(name) for name in ("newclid", "numpy", "sympy", "pydantic")}
    if (os.environ.get("PYTHONHASHSEED") != str(manifest["python_hash_seed"])
            or python != manifest["python"]
            or any(v != manifest["packages"][name] for name, v in packages.items())):
        raise ValueError("Use the frozen drawing environment and PYTHONHASHSEED=0")
    problems = accepted_cases()
    hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in problems.items()}
    if hashes != manifest["problems"]:
        raise ValueError("Accepted translations differ from the frozen manifest")
    archive = json.loads(DRAWINGS.read_text())
    summarize(archive, hashes)
    archived = {r["name"]: r for r in archive["records"]}

    records = []
    for name, text in sorted(problems.items()):
        form = JGEXFormulation.from_text(text)
        triangles = [list(clause.points) for clause in form.setup_clauses
                     if any(c.name == "acute_triangle" for c in clause.constructions)]
        if triangles:
            records.append(measure_case(name, text, form, triangles, archived[name]))
    return {
        "first_seed": FIRST, "exclusive_end_seed": END, "degenerate_distance": MIN_DISTANCE,
        "cosine_tolerance": COSINE_TOLERANCE, "python": python, "packages": packages,
        "input_manifest_sha256": sha256(MANIFEST), "archived_drawings_sha256": sha256(DRAWINGS),
        "newclid_jgex_sketch_sha256": sha256(Path(inspect.getfile(sketch_acute_triangle))),
        "records": records,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(), indent=2, allow_nan=False) + "\n")
