"""Rerun the bounded solver comparison on recovered construction references."""

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from bench.difficulty_scanner_mix import attempt, settings
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from pipeline.solve import Budget


ARMS = ("given_8s", "given_14s", "retrieve_8s_plus_6s")
BUDGET = Budget(time_s=22, load_s=15, cpu_s=30, memory_mb=1024)


def alternate_seeds(path, archive_sha):
    raw = path.read_bytes()
    report = json.loads(raw)
    if report["archive_sha256"] != archive_sha:
        raise ValueError("The numerical preflight belongs to a different experiment.")
    selected = {}
    for row in report["rows"]:
        original, *other = row["seeds"]
        if original["seed"] == 0 and original["status"] == "numeric_goal_failed":
            passed = [item["seed"] for item in other if item["status"] == "reference_drawing_passed"]
            if passed:
                selected[row["row"]] = min(passed)
    return selected, sha256(raw).hexdigest()


def arm_options(config, case, seed, policy):
    options = deepcopy(config)
    review = {"draft_sha256": sha256(case["input"].encode()).hexdigest(), "checks": []}
    options["tools"]["ddar"]["options"].update(seed=seed, initial_slice_s=14 if policy == ARMS[1] else 8,
                                              candidate_slice_s=6 if policy == ARMS[2] else None, source_review=review)
    if policy == ARMS[2]:
        options["tools"]["cached"] = {"class": "bench.difficulty_staged_solver:CachedProposals",
                                     "options": {"proposals": [case["proposal"]]}}
        options["proposer_order"] = ["cached"]
        options["search"].update(branching=1, max_depth=1, max_ddar_calls=2)
    else:
        options["search"].update(branching=0, max_depth=0, max_ddar_calls=1)
    return options


def outcome(result):
    if result["verification"]["status"] == "verified":
        return "verified"
    if result["transcript"]:
        return "unchecked_transcript"
    return (result["reason"] or "no transcript").split(" (")[0]


def run(path, output, preflight=None):
    require_single_thread()
    raw = path.read_bytes()
    original = json.loads(raw)
    archive_sha = sha256(raw).hexdigest()
    cases = {case["test_row"]: case for case in original["measured"]}
    seeds, preflight_sha = alternate_seeds(preflight, archive_sha) if preflight else (dict.fromkeys(cases, 0), None)
    config, rules = settings({}, (0, 0))
    sources = ("bench/difficulty_retrieval_solver.py", "bench/difficulty_scanner_mix.py", "bench/difficulty_staged_solver.py",
               "bench/scanner_certificate.py", "bench/scanner_replay.py", "bench/scanner_source_drawing.py",
               "pipeline/solve.py", "pipeline/tools.py")
    design = {"archive_sha256": archive_sha, "preflight_sha256": preflight_sha, "policies": list(ARMS),
              "budget": vars(BUDGET), "seeds_by_row": {str(row): seed for row, seed in seeds.items()},
              "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources},
              "selection": "First numerically valid seed after seed-zero goal failure" if preflight else "Original seed zero"}
    measured = []
    with measurements(output, design) as get:
        for i, (row, seed) in enumerate(sorted(seeds.items())):
            case = cases[row]
            start = i % len(ARMS)
            results = {}
            for policy in (*ARMS[start:], *ARMS[:start]):
                options = arm_options(config, case, seed, policy)
                results[policy] = get((row, seed), policy, lambda: attempt(case["input"], options, rules, BUDGET))
            figures = [result["original_figure"] for result in results.values()]
            if any(figure is None or figure != figures[0] for figure in figures):
                raise ValueError(f"The policies used different source drawings for row {row}.")
            measured.append({"row": row, "seed": seed, "input": case["input"], "proposal": case["proposal"],
                             "results": results})
        comparison = {policy: dict(Counter(outcome(row["results"][policy]) for row in measured)) for policy in ARMS}
        write_json(output, {**design, "comparison": comparison, "measured": measured})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preflight", type=Path)
    args = parser.parse_args()
    run(args.archive, args.output, args.preflight)
