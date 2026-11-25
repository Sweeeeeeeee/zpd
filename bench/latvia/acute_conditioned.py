"""Compare Newclid's sampler with a temporary acute-angle rejection sampler."""

import argparse
import hashlib
import itertools
import json
import logging
import math
import os
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import newclid.jgex.sketch as sketch
from newclid.api import GeometricSolverBuilder, PythonDefault
from newclid.jgex.errors import JGEXConstructionError
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction

from bench.latvia.acute_drawings import COSINE_TOLERANCE, MANIFEST, MIN_DISTANCE, angle_cosines
from bench.latvia.scan import accepted_cases
from bench.latvia.scan_plan import ROOT, sha256

FIRST, END = 96, 160
MAX_CANDIDATES = 64
AUDIT = ROOT / "results/latvia-audit/acute-drawings/drawings.json"
OUTCOMES = ("unbuilt", "degenerate", "goal_failed", "all_goals_hold")


def strictly_acute(points):
    coords = [complex(p.x, p.y) for p in points]
    return (all(math.isfinite(z.real) and math.isfinite(z.imag) for z in coords)
            and min(abs(a - b) for a, b in itertools.combinations(coords, 2)) >= MIN_DISTANCE
            and min(angle_cosines(coords)) > COSINE_TOLERANCE)


def conditioned_sampler(original, counts, max_candidates=MAX_CANDIDATES):
    """Use the caller's RNG and redraw from the same distribution if needed."""
    def sample(args, rng):
        counts["calls"] += 1
        for _ in range(max_candidates):
            points = original(args, rng=rng)
            counts["candidates"] += 1
            if strictly_acute(points):
                return points
            counts["rejected"] += 1
        counts["exhausted"] += 1
        raise JGEXConstructionError(f"No acute triangle in {max_candidates} candidates")
    return sample


def draw(goal_blind, goals, vertices, seed):
    try:
        setup = JGEXProblemBuilder(rng=seed).with_problem(goal_blind).build(
            max_attempts_to_satisfy_goals_numerically=1
        )
        state = GeometricSolverBuilder(rng=seed, api_default=PythonDefault()).build(setup).proof_state
    except (JGEXConstructionError, ValueError):
        return {"outcome": "unbuilt"}

    coords = {p.name: complex(p.num.x, p.num.y) for p in setup.points}
    triangle = [coords[p] for p in vertices]
    minimum = min(abs(a - b) for a, b in itertools.combinations(coords.values(), 2))
    min_cosine = (min(angle_cosines(triangle)) if len(set(triangle)) == 3 else None)
    ordered = [(name, point.real, point.imag) for name, point in sorted(coords.items())]
    data = {"min_distance": round(minimum, 12),
            "minimum_angle_cosine": round(min_cosine, 12) if min_cosine is not None else None,
            "geometry_sha256": hashlib.sha256(json.dumps(ordered).encode()).hexdigest()}
    if minimum < MIN_DISTANCE:
        return {"outcome": "degenerate", **data}
    failed = []
    for goal in goals:
        predicate = predicate_from_construction(goal, state.symbols.points)
        if predicate is None or not predicate.check_numerical():
            failed.append(str(goal))
    if failed:
        return {"outcome": "goal_failed", "failed_goals": failed, **data}
    return {"outcome": "all_goals_hold", **data}


def compare_case(text, first=FIRST, end=END):
    formulation = JGEXFormulation.from_text(text)
    triangles = [clause.points for clause in formulation.setup_clauses
                 if any(c.name == "acute_triangle" for c in clause.constructions)]
    if len(triangles) != 1 or len(triangles[0]) != 3 or not formulation.goals:
        raise ValueError("Expected one acute-triangle setup and at least one goal")
    vertices = triangles[0]
    goal_blind = JGEXFormulation(name="check", setup_clauses=formulation.setup_clauses, goals=())
    original_sampler = sketch.sketch_acute_triangle
    records = []
    for seed in range(first, end):
        original = draw(goal_blind, formulation.goals, vertices, seed)
        counts = Counter()
        wrapper = conditioned_sampler(original_sampler, counts)
        # Newclid 3.0.1's sketch dispatcher resolves the module attribute at call time.
        with patch.object(sketch, "sketch_acute_triangle", wrapper):
            conditioned = draw(goal_blind, formulation.goals, vertices, seed)
        if not counts["calls"]:
            raise ValueError("The diagnostic sampler was never used")
        if not counts["rejected"] and original != conditioned:
            raise ValueError(f"Identical sampler draws diverged at seed {seed}")
        if conditioned["outcome"] != "unbuilt" and (conditioned["minimum_angle_cosine"] or 0.0) <= COSINE_TOLERANCE:
            raise ValueError(f"Conditioned sampler returned a nonacute or indeterminate triangle at seed {seed}")
        records.append({"seed": seed, "original": original, "conditioned": conditioned,
                        "sampler_calls": counts["calls"], "candidates": counts["candidates"],
                        "rejected": counts["rejected"], "exhausted_calls": counts["exhausted"]})
    return records


def counts(records, key):
    outcomes = Counter(record[key]["outcome"] for record in records)
    violations = sum(value <= COSINE_TOLERANCE for record in records
                     if (value := record[key].get("minimum_angle_cosine")) is not None)
    return {**{label: outcomes[label] for label in OUTCOMES}, "nonacute": violations}


def audit():
    logging.disable(logging.WARNING)
    manifest = json.loads(MANIFEST.read_text())
    provenance = json.loads(AUDIT.read_text())
    packages = {name: version(name) for name in provenance["packages"]}
    python = platform.python_version()
    sketch_sha = sha256(Path(sketch.__file__))
    if (os.environ.get("PYTHONHASHSEED") != str(manifest["python_hash_seed"])
            or python != provenance["python"] or packages != provenance["packages"]
            or sketch_sha != provenance["newclid_jgex_sketch_sha256"]
            or sha256(MANIFEST) != provenance["input_manifest_sha256"]):
        raise ValueError("Use the frozen audit Python environment with PYTHONHASHSEED=0")
    problems = accepted_cases()
    hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in problems.items()}
    if hashes != manifest["problems"]:
        raise ValueError("Accepted translations differ from the frozen manifest")

    selected = {name for name, text in problems.items() if "acute_triangle" in text}
    audited = {r["name"]: r["formalization_sha256"] for r in provenance["records"]}
    if selected != audited.keys() or any(hashes[name] != h for name, h in audited.items()):
        raise ValueError("The acute-triangle cohort differs from the earlier audit")
    cases = [{"name": name, "formalization_sha256": hashes[name], "drawings": compare_case(problems[name])}
             for name in sorted(selected)]
    draws = [record for case in cases for record in case["drawings"]]
    sampler_stats = {key: sum(r[key] for r in draws)
                     for key in ("sampler_calls", "candidates", "rejected", "exhausted_calls")}
    return {
        "first_seed": FIRST, "exclusive_end_seed": END,
        "candidate_cap_per_call": MAX_CANDIDATES,
        "minimum_point_distance": MIN_DISTANCE, "minimum_acute_angle_cosine": COSINE_TOLERANCE,
        "python": python, "packages": packages, "input_manifest_sha256": sha256(MANIFEST),
        "prior_acute_audit_sha256": sha256(AUDIT), "newclid_jgex_sketch_sha256": sketch_sha,
        "summary": {"original": counts(draws, "original"), "conditioned": counts(draws, "conditioned"),
                    "pairs_with_rejections": sum(r["rejected"] > 0 for r in draws), **sampler_stats},
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(), indent=2, allow_nan=False) + "\n")
