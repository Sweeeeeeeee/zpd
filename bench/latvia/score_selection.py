"""Verify and run the separate 2025 Latvian IMO selection score study."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.solve import solve
from pipeline.tools import ProofState

EVIDENCE = ROOT / "results/latvia-audit/official-scores/imo-selection-2025"
REVISED = ROOT / "results/latvia-domains/completed/revised-inputs.json"
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
SEEDS = range(256)
EPSILON = 1e-8
SCORE_INDICES = (3, 10)
FORMALIZATIONS = {
    "day1-p4-directed": (
        "a b = segment a b; m = midpoint m a b; u = mirror u a b; o = on_tline o m a u; "
        "c = on_circle c o m; e = on_circle e o m; d = on_circum d a m e, on_circum d b m c; "
        "k = on_line k a d, on_line k m e; l = on_line l b d, on_line l m c; "
        "p = on_aline p d c a d b, on_line p e c; q = on_aline q d e b d a, on_line q e c; "
        "w = on_line w k p, on_line w l q ? coll w m d"
    ),
    "day3-p3": (
        "a b d = triangle a b d; c = on_circum c a b d; "
        "e = on_pline e d a b, eqdistance e d a c; "
        "f = on_pline f a c d, eqdistance f a b d; t = on_bline t b c, on_bline t e f ? cyclic a b c t"
    ),
}


def aggregate_scores(text):
    """Read the organizer's layout text and return aggregate scores only."""
    lines = text.splitlines()
    if not any(all(c in line for c in ("Klase", "Kods", "1.u.", "8.u.", "NNV", "Kopā")) for line in lines):
        raise ValueError("Missing item and total columns in the selection score sheet")
    rows = [match.groups() for line in lines
            if (match := re.fullmatch(r"\s*(?:9|1[012])\s+(MAT-2025-\d+)\s+([\d\s]+)", line))]
    if not rows or len({code for code, _ in rows}) != len(rows):
        raise ValueError("Missing or repeated participant rows")
    widths, items, differences = Counter(), [Counter(), Counter()], Counter()
    for _, columns in rows:
        scores = [int(x) for x in columns.split()]
        widths[len(scores)] += 1
        if len(scores) != 17:
            continue
        if (any(not 0 <= x <= 7 for x in scores[:13])
                or [sum(scores[start:start + 4]) for start in (0, 4, 8)] != scores[13:16]
                or sum(scores[12:16]) != scores[16]):
            raise ValueError("Invalid mark or mismatched total in a complete score row")
        first, second = (scores[index] for index in SCORE_INDICES)
        items[0][first] += 1
        items[1][second] += 1
        differences[second - first] += 1
    if not widths[17]:
        raise ValueError("No complete numeric score rows")
    return {
        "published_rows": len(rows),
        "numeric_row_width_counts": dict(sorted(widths.items())),
        "matched_rows": widths[17],
        "item_histograms": [dict(sorted(item.items())) for item in items],
        "item_totals": [sum(mark * count for mark, count in item.items()) for item in items],
        "paired_difference_histogram_day3_minus_day1": dict(sorted(differences.items())),
    }


def exact_counterexample():
    """Verify a convex counterexample to the unsigned-angle reading of day 1, item 4."""
    from sympy import Circle, Line, Point, Polygon, Rational as Q

    a, b = Point(-Q(1, 4), 0), Point(Q(1, 4), 0)
    c, e = Point(Q(3, 5), Q(1, 5)), Point(-Q(3, 5), Q(1, 5))
    d, m, o = Point(0, Q(5, 4)), Point(0, 0), Point(0, 1)
    p, q = Point(Q(1743, 1280), Q(1, 5)), Point(-Q(21, 160), Q(1, 5))
    k, = Line(a, d).intersection(Line(m, e))
    l, = Line(b, d).intersection(Line(m, c))
    w, = Line(k, p).intersection(Line(l, q))
    ray_pairs = [(a - d, b - d), (p - d, c - d), (e - d, q - d)]
    if (not Polygon(a, b, c, d, e).is_convex() or m != a.midpoint(b)
            or Circle(c, m, e) != Circle(o, 1) or not Line(m, o).is_perpendicular(Line(a, b))
            or d not in Circle(a, m, e) or d not in Circle(b, m, c)
            or p not in Line(e, c) or q not in Line(e, c)
            or any(x.dot(y) <= 0 or x.dot(y)**2 != Q(144, 169) * x.dot(x) * y.dot(y) for x, y in ray_pairs)
            or w in Line(m, d)):
        raise ValueError("Invalid exact counterexample")
    return {name: [str(coord) for coord in pt] for name, pt in
            zip("abcdemopqklw", (a, b, c, d, e, m, o, p, q, k, l, w), strict=True)}


def cross(a, b):
    return (a.conjugate() * b).imag


def convex(points):
    edges = zip(points, points[1:] + points[:1])
    turns = [cross(b - a, c - a) for a, b in edges for c in points if c not in (a, b)]
    return all(turn > EPSILON for turn in turns) or all(turn < -EPSILON for turn in turns)


def cyclic(a, b, c, d):
    ratio = (a - c) * (b - d) / ((a - d) * (b - c))
    return abs(ratio.imag) < EPSILON * max(1.0, abs(ratio))


def close(a, b=0.0):
    return abs(a - b) < EPSILON


def source_conditions(case, z):
    a, b, c, d, e = (z[n] for n in "abcde")
    if case == "day1-p4-directed":
        k, l, m, o, p, q = (z[n] for n in "klmopq")
        rays = [(a - d, b - d), (p - d, c - d), (e - d, q - d)]
        angles = [math.atan2(cross(x, y), (x.conjugate() * y).real) for x, y in rays]
        return (convex([a, b, c, d, e]) and close(a + b, 2 * m)
                and close(abs(c - o), abs(m - o)) and close(abs(e - o), abs(m - o))
                and close(((o - m).conjugate() * (a - b)).real)
                and cyclic(a, m, e, d) and cyclic(b, m, c, d)
                and all(close(cross(x - y, z - y)) for x, y, z in
                        ((a, d, k), (m, e, k), (b, d, l), (m, c, l), (e, c, p), (e, c, q)))
                and close(angles[0], angles[1]) and close(angles[0], angles[2]))
    f, t = (z[n] for n in "ft")
    ac, bd, ad = abs(a - c), abs(b - d), abs(a - d)
    side = cross(d - a, c - a)
    return (convex([a, b, c, d]) and cyclic(a, b, c, d)
            and ac + EPSILON < bd < ad - EPSILON and ((d - b).conjugate() * (a - b)).real > EPSILON
            and side * cross(d - a, e - a) < -EPSILON and side * cross(d - a, f - a) < -EPSILON
            and close(cross(e - d, b - a)) and close(cross(f - a, d - c))
            and close(abs(e - d), ac) and close(abs(f - a), bd)
            and close(abs(t - b), abs(t - c)) and close(abs(t - e), abs(t - f)))


def preflight(case):
    from newclid.jgex.formulation import JGEXFormulation
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    problem = ProofState.from_text(FORMALIZATIONS[case]).text()
    form = JGEXFormulation.from_text(problem)
    blind = JGEXFormulation(name="score study", setup_clauses=form.setup_clauses, goals=())
    counts = Counter()
    eligible = []
    selected = None
    for seed in SEEDS:
        try:
            setup = JGEXProblemBuilder(rng=seed).with_problem(blind).build(
                max_attempts_to_satisfy_goals_numerically=1)
        except ValueError:
            counts["unbuilt"] += 1
            continue
        coords = {point.name: complex(point.num.x, point.num.y) for point in setup.points}
        scale = max(abs(a - b) for a, b in combinations(coords.values(), 2))
        z = {name: (v - coords["a"]) / scale for name, v in coords.items()}
        if min(abs(a - b) for a, b in combinations(z.values(), 2)) < EPSILON:
            counts["degenerate"] += 1
            continue
        if not source_conditions(case, z):
            counts["outside_source_conditions"] += 1
            continue
        eligible.append(seed)
        if selected is None:
            selected = {k: [v.real, v.imag] for k, v in sorted(coords.items())}
        goal = (close(cross(z["w"] - z["m"], z["d"] - z["m"])) if case == "day1-p4-directed"
                else cyclic(z["a"], z["b"], z["c"], z["t"]))
        counts["goal_holds" if goal else "goal_failed"] += 1
    return {"formalization": problem, "formalization_sha256": hashlib.sha256(problem.encode()).hexdigest(),
            "counts": dict(counts), "source_valid_seeds": eligible,
            "chosen_seed": eligible[0] if eligible else None,
            "chosen_coordinates": selected}


def verify_solver_setup(data):
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    problem = ProofState.from_text(data["formalization"]).text()
    setup = JGEXProblemBuilder(rng=data["chosen_seed"]).with_problem_from_txt(problem).build()
    coords = {p.name: [float(p.num.x), float(p.num.y)] for p in setup.points}
    if coords != data["chosen_coordinates"]:
        raise ValueError("The deduction builder did not reproduce the goal-blind drawing")
    return hashlib.sha256(json.dumps(coords, sort_keys=True).encode()).hexdigest()


def run(output):
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1 or any(os.environ.get(name) != "1" for name in THREADS):
        raise ValueError("Pin one logical CPU and set all three BLAS/OpenMP thread limits to 1")
    with TemporaryDirectory() as directory:
        work = Path(directory)
        _, configs = prepare(work)
        if (work / "inputs.json").read_bytes() != REVISED.read_bytes():
            raise ValueError("Use the environment and sources in the frozen revised manifest")
        full = next(path for path in configs if path.stem == "full-deduction")
        cfg = json.loads(full.read_text())
        study = {"design_sha256": sha256(EVIDENCE / "design.json"), "revised_manifest_sha256": sha256(REVISED),
                 "full_deduction_config_sha256": sha256(full), "seeds_checked": [SEEDS.start, SEEDS.stop],
                 "unsigned_counterexample": exact_counterexample()}
        if output.exists():
            report = json.loads(output.read_text())
            if any(report.get(key) != value for key, value in study.items()):
                raise ValueError("The saved output belongs to different study inputs")
        else:
            report = {**study, "cpu_affinity": affinity,
                      "preflight": {case: preflight(case) for case in FORMALIZATIONS}, "runs": {}}
            write_json(output, report)
        if report["preflight"].keys() != FORMALIZATIONS.keys() or report["runs"].keys() - FORMALIZATIONS.keys():
            raise ValueError("The saved output contains unexpected cases")
        for case, data in report["preflight"].items():
            problem = ProofState.from_text(FORMALIZATIONS[case]).text()
            counts = Counter(data["counts"])
            eligible = data["source_valid_seeds"]
            if (data["formalization"] != problem or data["formalization_sha256"] != hashlib.sha256(problem.encode()).hexdigest()
                    or data["chosen_seed"] != min(eligible, default=None)
                    or counts["goal_holds"] + counts["goal_failed"] != len(eligible)
                    or sum(counts.values()) != len(SEEDS)):
                raise ValueError(f"Invalid saved drawing audit for {case}")
            if not eligible or counts["goal_failed"]:
                reason = "Goal failed on a source-admissible drawing" if eligible else "No source-admissible drawing"
                if case in report["runs"]:
                    raise ValueError(f"Saved deduction run has an excluded drawing audit for {case}")
                report.setdefault("preflight_exclusions", {})[case] = reason
                write_json(output, report)
                print(f"{case}: {reason}", flush=True)
                continue
            if case in report["runs"]:
                continue
            setup_sha256 = verify_solver_setup(data)
            variant = deepcopy(cfg)
            variant["tools"]["ddar"]["options"]["seed"] = data["chosen_seed"]
            result = asdict(solve(data["formalization"], variant))
            report["runs"][case] = result
            report.setdefault("run_execution", {})[case] = {
                "cpu_affinity": affinity,
                "diagram_seed": data["chosen_seed"],
                "deduction_setup_sha256": setup_sha256,
            }
            print(f"{case}: {result['failure_reason'] or 'proved'}", flush=True)
            write_json(output, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--scores-pdf", type=Path, help="Verify aggregate scores using the organizer's original PDF")
    mode.add_argument("--run", type=Path, help="Write the guarded local proof-search report")
    args = parser.parse_args()
    if args.scores_pdf:
        text = subprocess.run(["pdftotext", "-layout", str(args.scores_pdf), "-"], check=True,
                              capture_output=True, text=True).stdout
        aggregate = aggregate_scores(text)
        stored = json.loads((EVIDENCE / "scores.json").read_text())
        if json.loads(json.dumps(aggregate)) != stored:
            raise ValueError("The PDF aggregates differ from the saved scores")
        print(json.dumps(aggregate, indent=2))
    else:
        run(args.run)


if __name__ == "__main__":
    main()
