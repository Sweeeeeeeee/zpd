"""Compare a known auxiliary opening, complete reference, and saved model proposals."""

import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path

from bench.difficulty_analysis import ROOT, SPLIT, load, prediction_evidence, split_evidence
from bench.difficulty_scanner_mix import attempt, settings
from bench.difficulty_staged_solver import original_jgex, proposals
from bench.latvia.scan import write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_placements import figure_points
from datagen.audit_genesisgeo_split import example_keys
from ddar.domains import domain_config
from pipeline.solve import Budget
from pipeline.translate import aux_to_clauses


ARMS = ("given", "reference_opening", "reference_full", "learned")
BUDGET = Budget(time_s=22, load_s=15, cpu_s=30, memory_mb=1024)
SELECTION_SEED = "zpd-dec17-oracle-band-v1"
EXTENDED_BUDGET = Budget(time_s=65, load_s=15, cpu_s=75, memory_mb=1024)


def freeze(test, raw_split_hash):
    eligible, exclusions = [], {}
    for row_id, line in enumerate(test):
        reference = line.partition("<aux>")[2]
        points = sum(len(clause.partition(":")[0].split()) for clause in reference.split(";") if clause.strip())
        try:
            problem, names = original_jgex(line)
            if any(len([fact for fact in clause.partition(":")[2].split(",") if fact.strip()]) > 2
                   for clause in reference.split(";")):
                raise ValueError("Reference has more than two predicates in a declaration")
            auxiliary = aux_to_clauses(reference, names)
            if len(auxiliary) != points:
                raise ValueError("Reference translation changed the number of declarations")
        except ValueError as error:
            exclusions.setdefault(min(points, 3), Counter())[str(error).partition(":")[0]] += 1
            continue
        figure = sha256(repr(example_keys(line)[1]).encode()).hexdigest()
        rank = sha256(f"{SELECTION_SEED}:{raw_split_hash}:{figure}:{row_id}".encode()).hexdigest()
        eligible.append((rank, {"row": row_id, "points": points, "figure_sha256": figure,
                                "problem": problem, "names": names, "reference": auxiliary}))
    chosen, used = {}, set()
    for band in (3, 2, 1):
        chosen[band] = []
        for _, case in sorted(eligible):
            figure = case["figure_sha256"]
            if min(case["points"], 3) == band and figure not in used:
                chosen[band].append(case)
                used.add(figure)
            if len(chosen[band]) == 8:
                break
    counts = dict(Counter(min(case["points"], 3) for _, case in eligible))
    return {"seed": SELECTION_SEED, "test_sha256": raw_split_hash, "rows": len(test),
            "eligible_by_reference_size": counts, "excluded_by_reference_size": exclusions,
            "selection": [case for band in (1, 2, 3) for case in chosen[band]]}


def run(study, receipts, output):
    require_single_thread()
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    design = load(study)
    test, split = split_evidence(SPLIT)
    if freeze(test, split["sha256"]["test"]) != normalize_frozen(design):
        raise ValueError("The replay sample differs from the frozen selection.")
    receipt = load(receipts / "test.json")
    raw = (receipts / "test-predictions.jsonl.gz").read_bytes()
    prediction_evidence(test, receipt, raw, split["sha256"]["test"])
    beams = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
    config, rules = settings({}, (0, 0))
    config["tools"]["ddar"]["options"].update(initial_slice_s=8, candidate_slice_s=6)
    config["proposer_order"] = ["cached"]
    source_paths = ("bench/difficulty_reference_oracle.py", "bench/difficulty_staged_solver.py",
                    "bench/difficulty_scanner_mix.py", "bench/scanner_source_drawing.py", "bench/scanner_replay.py",
                    "bench/scanner_certificate.py", "pipeline/translate.py", "pipeline/search.py", "pipeline/solve.py",
                    "ddar/engine.py")
    design_receipt = {"design_sha256": sha256(study.read_bytes()).hexdigest(), "budget": vars(BUDGET),
                      "logical_cpu": affinity[0], "config": config, "checkpoint_sha256": receipt["checkpoint_sha256"],
                      "predictions_sha256": receipt["predictions_sha256"],
                      "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in source_paths}}
    control = {"row": "control", "points": 0, "problem": "a b = segment a b; m = midpoint m a b ? cong a m b m",
               "names": {}, "reference": []}
    results = []
    with measurements(output, design_receipt) as get:
        for index, case in enumerate([control, *design["selection"]]):
            problem = case["problem"]
            candidates = [] if case["row"] == "control" else proposals(beams[case["row"]], case["names"])
            full = [tuple(case["reference"])] if case["reference"] else []
            choices = {"given": [], "learned": candidates, "reference_full": full,
                       "reference_opening": [full[0][:1]] if full else []}
            measured, exact_repeats = {}, {}
            start = index % len(ARMS)
            for arm in (*ARMS[start:], *ARMS[:start]):
                proposal_set = tuple(choices[arm])
                if proposal_set not in exact_repeats:
                    arm_config = deepcopy(config)
                    arm_config["tools"]["ddar"]["options"]["source_review"] = {
                        "draft_sha256": sha256(problem.encode()).hexdigest(), "checks": []}
                    arm_config["tools"]["cached"] = {"class": "bench.difficulty_staged_solver:CachedProposals",
                                                     "options": {"proposals": choices[arm]}}
                    exact_repeats[proposal_set] = get(case["row"], arm, lambda: attempt(problem, arm_config, rules, BUDGET))
                measured[arm] = exact_repeats[proposal_set]
                print(case["row"], arm, measured[arm]["transcript"], measured[arm]["verification"]["status"], flush=True)
            shapes = {tuple(sorted(figure_points(item["original_figure"]).items())) for item in measured.values()
                      if item["original_figure"]}
            if len(shapes) > 1:
                raise ValueError(f"Initial coordinates changed for test row {case['row']}.")
            results.append({"row": case["row"], "reference_points": case["points"], "input": problem,
                            "proposals_offered": {arm: len(values) for arm, values in choices.items()},
                            "same_original_figure": len(shapes) == 1 and all(r["original_figure"] for r in measured.values()),
                            "attempts_without_repeats": len(exact_repeats), "results": measured})
        write_json(output, {**design_receipt, "rows": results})


def normalize_frozen(design):
    """Restore tuple-valued clauses and integer band keys from JSON."""
    for key in ("eligible_by_reference_size", "excluded_by_reference_size"):
        design[key] = {int(band): value for band, value in design[key].items()}
    for case in design["selection"]:
        case["reference"] = tuple(case["reference"])
    return design


def extend(study, previous, output, *, deduction_only=False):
    """Repeat all rows that reached candidate deduction under a longer allocation."""
    require_single_thread()
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    original = load(previous)
    if original["design_sha256"] != sha256(study.read_bytes()).hexdigest():
        raise ValueError("Previous attempts refer to a different frozen selection.")
    cases = {case["row"]: case for case in load(study)["selection"]}
    sources = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in original["source_sha256"]}
    config = deepcopy(original["config"])
    options = config["tools"]["ddar"]["options"]
    if deduction_only:
        options.update(initial_slice_s=58, candidate_slice_s=None)
        config["proposer_order"] = []
        config["search"].update(max_depth=0, branching=0, max_ddar_calls=1)
    else:
        options["candidate_slice_s"] = 50
    rules = domain_config("full", "all")["enabled_rules"]
    design = {"previous_sha256": sha256(previous.read_bytes()).hexdigest(), "budget": vars(EXTENDED_BUDGET),
              "config": config, "source_sha256": sources, "logical_cpu": affinity[0],
              "allocation": "deduction_only" if deduction_only else "full_reference"}
    rows = []
    with measurements(output, design) as get:
        for row in original["rows"]:
            short = row["results"]["reference_full"]
            if short["deduction_starts"] < 2:
                continue
            case = cases[row["row"]]
            problem = case["problem"]
            arm = deepcopy(config)
            arm["tools"]["ddar"]["options"]["source_review"] = {"draft_sha256": sha256(problem.encode()).hexdigest(), "checks": []}
            if not deduction_only:
                arm["tools"]["cached"] = {"class": "bench.difficulty_staged_solver:CachedProposals",
                                          "options": {"proposals": [case["reference"]]}}
            long = get(row["row"], "long", lambda: attempt(problem, arm, rules, EXTENDED_BUDGET))
            if figure_points(long["original_figure"]) != figure_points(short["original_figure"]):
                raise ValueError(f"Initial coordinates changed for test row {row['row']}.")
            rows.append({"row": row["row"], "reference_points": row["reference_points"], "short": short, "long": long})
            print(row["row"], long["transcript"], long["verification"]["status"], long["reason"], flush=True)
        write_json(output, {**design, "rows": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--receipts", type=Path)
    parser.add_argument("--extend-from", type=Path)
    parser.add_argument("--deduction-only", action="store_true", help="allocate all 58 deduction seconds to the given figure")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.freeze:
        if args.design.exists():
            parser.error("The frozen selection file already exists.")
        test, split = split_evidence(SPLIT)
        write_json(args.design, freeze(test, split["sha256"]["test"]))
    elif args.extend_from and args.output:
        extend(args.design, args.extend_from, args.output, deduction_only=args.deduction_only)
    elif args.receipts and args.output:
        run(args.design, args.receipts, args.output)
    else:
        parser.error("A run needs the frozen selection, receipts, and output path.")


if __name__ == "__main__":
    main()
