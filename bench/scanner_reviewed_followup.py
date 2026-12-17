"""Run paired scanner diagnostics on the frozen source-reviewed figures."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from statistics import median
from time import perf_counter

from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_placements import figure_points


SOURCES = (
    "ddar/engine.py", "ddar/incidence.py", "pipeline/tools.py", "pipeline/search.py", "pipeline/solve.py",
    "bench/scanner_solver.py", "bench/scanner_certificate.py", "bench/scanner_replay.py", "bench/scanner_placements.py",
    "bench/scanner_reviewed.py", "bench/latvia/exact_coordinates.py", "bench/latvia/construction.py",
    "bench/latvia/circular_traceback.py", "pipeline/configs/domains/full.json",
    "results/scanner-evaluation/ievadu-parbaude.json",
)
OPTIONS = {
    "matcher": ("deduction", {"baseline": {}, "symmetry": {}}),
    "slicing": ("one_point", {"usual": {}, "sliced": {"initial_deduction_slice_s": 5, "candidate_deduction_slice_s": 2.5}}),
    "recovery": ("deduction", {"standard": {}, "recovery": {"traceback_recovery_s": 3}}),
}
CHILD = """
import json
import sys
from bench.scanner_placements import placement_reviews
from bench.scanner_solver import scan_problem
row = json.load(sys.stdin)
review = placement_reviews(row['cohort'])[row['id']]['placement_review']
result = scan_problem(row['input'], row['policy'], 'full', 'all', source_review=review, **row['options'])
print(json.dumps(result, ensure_ascii=False))
"""


def measure(source, case, policy, options):
    started = perf_counter()
    request = {key: case[key] for key in ("id", "cohort", "input")}
    request.update(policy=policy, options=options)
    process = subprocess.run([sys.executable, "-c", CHILD], input=json.dumps(request), text=True, capture_output=True,
                             cwd=source, check=True, timeout=60)
    result = json.loads(process.stdout)
    figure = result["original_figure"]
    if not figure or figure_points(figure) != figure_points(case["primary_figure"]):
        raise ValueError(f"Starting figure mismatch for {case['id']}")
    return {**result, "process_elapsed_s": perf_counter() - started}


def summarize(results, primary, arms):
    report = {}
    for cohort in ("latvian", "usamo", "combined"):
        cases = [row for row in results if cohort == "combined" or row["cohort"] == cohort]
        if not cases:
            continue
        group_map = {}
        for name in ("latvian", "usamo") if cohort == "combined" else (cohort,):
            group_map.update(json.loads((primary / "plan" / f"{name}-groups.json").read_text()))
        recorded = {row["id"]: row["results"] for row in cases}
        arms_summary = {}
        for arm in arms:
            values = [row["results"][arm] for row in cases]
            verified = {ident for ident, outcomes in recorded.items() if outcomes[arm]["within_easy_limits"]}
            arms_summary[arm] = {"statuses": dict(Counter(item["status"] for item in values)),
                                 "verified_goals": sorted(verified),
                                 "verified_groups": [ident for ident, goals in group_map.items()
                                                     if goals and set(goals) <= verified],
                                 "recovered_transcripts": sum(item.get("traceback_recovered", False) for item in values),
                                 "candidate_search_started": sum(len(item["deduction_starts_s"]) > 1 for item in values),
                                 "median_process_s": median(item["process_elapsed_s"] for item in values)}
        left, right = arms
        ratio = median(row["results"][right]["process_elapsed_s"] / row["results"][left]["process_elapsed_s"]
                       for row in cases)
        report[cohort] = {"groups_selected": len(group_map), "goals": len(cases),
                          "arms": arms_summary, "median_paired_time_ratio": ratio}
    return report


def run(primary, output, mode, current, baseline=None):
    require_single_thread()
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1:
        raise ValueError("Pin this comparison to one logical CPU.")
    if (mode == "matcher") != bool(baseline):
        raise ValueError("Only the matcher comparison uses a separate baseline runtime.")
    policy, options = OPTIONS[mode]
    roots = {arm: current for arm in options}
    if baseline is not None:
        roots["baseline"] = baseline
    settings = {"mode": mode, "deduction_policy": policy, "conditions": options, "logical_cpu": affinity[0],
                "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(), "primary_sha256": {},
                "source_sha256": {arm: {name: sha256((source / name).read_bytes()).hexdigest() for name in SOURCES}
                                  for arm, source in roots.items()}}
    cases = []
    for cohort in ("latvian", "usamo"):
        raw = (primary / f"{cohort}-runs.json").read_bytes()
        settings["primary_sha256"][cohort] = sha256(raw).hexdigest()
        for row in json.loads(raw)["results"]:
            if row["policy"] == policy:
                cases.append({"id": row["id"], "cohort": cohort, "input": row["result"]["input"],
                              "primary_figure": row["result"]["original_figure"]})
    results = []
    with measurements(output, settings) as get:
        arms = tuple(options)
        for index, case in enumerate(cases):
            pair = {}
            for arm in (arms if index % 2 == 0 else arms[::-1]):
                result = get(case["id"], arm, lambda: measure(roots[arm], case, policy, options[arm]))
                pair[arm] = result
                print(case["id"], arm, result["status"], round(result["process_elapsed_s"], 2), flush=True)
            results.append({**case, "results": pair})
        write_json(output, {**settings, "cases": results, "summary": summarize(results, primary, arms)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=OPTIONS)
    parser.add_argument("primary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--current-runtime", type=Path, default=ROOT)
    parser.add_argument("--baseline-runtime", type=Path)
    args = parser.parse_args()
    run(args.primary, args.output, args.mode, args.current_runtime, args.baseline_runtime)


if __name__ == "__main__":
    main()
