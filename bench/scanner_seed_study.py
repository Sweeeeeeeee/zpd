"""Measure proof availability across fresh source-conforming drawings."""

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path

from bench.difficulty_scanner_mix import attempt, settings
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_placements import check_drawing, figure_points, placement_reviews
from pipeline.solve import Budget


SEEDS = (1, 7, 17, 31)
BUDGET = Budget(time_s=15, load_s=15, cpu_s=25, memory_mb=1024)


def measure(case, config, rules, seed):
    options = deepcopy(config)
    options["tools"]["ddar"]["options"].update(seed=seed, source_review=case["review"]["placement_review"])
    result = attempt(case["input"], options, rules, BUDGET)
    if result["original_figure"]:
        failures = check_drawing(case["review"], {"input": case["input"], "original_figure": result["original_figure"]})
        if failures:
            raise ValueError(f"{case['id']}, seed {seed}: source placement changed")
    return result


def tally(groups, records):
    counts = {}
    for seed in SEEDS:
        figures = transcripts = verified = different = 0
        for goals in groups.values():
            if not goals:
                continue
            items = [records[goal][str(seed)] for goal in goals]
            original = [figure_points(row["original_figure"]) for row in items if row["original_figure"]]
            if len(original) != len(goals):
                continue
            if any(figure != original[0] for figure in original[1:]):
                different += 1
                continue
            figures += 1
            transcripts += all(row["transcript"] for row in items)
            verified += all(row["verification"]["status"] == "verified" for row in items)
        counts[seed] = {"original_groups": len(groups), "matching_group_figures": figures,
                        "different_group_figures": different, "all_goals_with_transcript": transcripts,
                        "all_goals_verified": verified}
    verification_frequency = Counter()
    for goals in groups.values():
        if goals:
            hits = 0
            for seed in SEEDS:
                outcomes = [records[goal][str(seed)] for goal in goals]
                if all(row["verification"]["status"] == "verified" and row["original_figure"] for row in outcomes):
                    drawings = [figure_points(row["original_figure"]) for row in outcomes]
                    hits += all(figure == drawings[0] for figure in drawings[1:])
            verification_frequency[hits] += 1
    return {"by_seed": counts, "verified_group_frequency": dict(verification_frequency)}


def run(primary, output):
    require_single_thread()
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    config, rules = settings({}, (0, 0))
    config["search"].update(max_depth=0, branching=0, max_ddar_calls=1)
    options = config["tools"]["ddar"]["options"]
    options.pop("initial_slice_s")
    options.pop("candidate_slice_s")
    options["traceback_recovery_s"] = 3
    reviews = placement_reviews("latvian", "usamo")
    paths = ("bench/scanner_seed_study.py", "bench/scanner_placements.py", "bench/scanner_source_drawing.py",
             "bench/scanner_certificate.py", "bench/scanner_replay.py", "bench/latvia/construction.py",
             "bench/latvia/exact_coordinates.py", "bench/latvia/circular_traceback.py", "ddar/engine.py",
             "pipeline/tools.py", "results/scanner-evaluation/ievadu-parbaude.json")
    design = {"seeds": list(SEEDS), "budget": vars(BUDGET), "config": config, "logical_cpu": affinity[0],
              "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in paths},
              "primary_sha256": {}, "group_map_sha256": {}}
    cases, groups = [], {}
    for cohort in ("latvian", "usamo"):
        rows = (primary / f"{cohort}-runs.json").read_bytes()
        group_map = (primary / "plan" / f"{cohort}-groups.json").read_bytes()
        design["primary_sha256"][cohort] = sha256(rows).hexdigest()
        design["group_map_sha256"][cohort] = sha256(group_map).hexdigest()
        groups[cohort] = json.loads(group_map)
        cases.extend({"id": row["id"], "input": row["result"]["input"], "review": reviews[row["id"]]}
                     for row in json.loads(rows)["results"] if row["policy"] == "deduction")
    records = {}
    with measurements(output, design) as get:
        for index, case in enumerate(cases):
            series = {}
            start = index % len(SEEDS)
            for seed in (*SEEDS[start:], *SEEDS[:start]):
                result = get(case["id"], {"seed": seed}, lambda: measure(case, config, rules, seed))
                print(case["id"], seed, result["transcript"], result["verification"]["status"], flush=True)
                series[str(seed)] = result
            records[case["id"]] = series
        write_json(output, {**design, "cohorts": {name: tally(group, records) for name, group in groups.items()},
                            "results": records})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.primary, args.output)


if __name__ == "__main__":
    main()
