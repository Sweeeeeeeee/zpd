"""Check drawing and deduction on inputs admitted by the new angle translation."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bench.difficulty_analysis import SPLIT, load, split_evidence
from bench.difficulty_staged_solver import original_jgex
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_placement_preflight import draw_case
from bench.scanner_solver import scan_problem
from datagen.audit_genesisgeo_split import example_keys
from pipeline.solve import Budget


SELECTION = "zpd-dec19-new-angle-translation-v1"
BUDGET = Budget(time_s=15, load_s=15, cpu_s=25, memory_mb=1024)


def freeze(comparison, split_path, seed_count, limit):
    test, split = split_evidence(split_path)
    comparison_data = load(comparison)
    test_hash = split["sha256"]["test"]
    if test_hash != comparison_data["test_sha256"]:
        raise ValueError("The translation comparison uses a different split.")
    checks, eligible = [], []
    seeds = list(range(seed_count))
    for index in comparison_data["bands"]["all"]["new_setup_rows"]:
        line = test[index]
        problem, _ = original_jgex(line)
        input_hash = sha256(problem.encode()).hexdigest()
        row = {"revised_draft": problem, "placement_review": {"draft_sha256": input_hash, "checks": []}}
        observed = draw_case(index, row, seeds, attempt_limit=128)
        checks.append(observed)
        if observed["drawings"][0].get("numeric_goal", False):
            figure = sha256(repr(example_keys(line)[1]).encode()).hexdigest()
            rank = sha256(f"{SELECTION}:{test_hash}:{figure}:{index}".encode()).hexdigest()
            eligible.append((rank, figure, index, problem))
    selected, existing = [], set()
    for _, figure, index, problem in sorted(eligible):
        if figure not in existing:
            existing.add(figure)
            selected.append({"row": index, "input": problem, "figure_group_sha256": figure})
        if len(selected) == limit:
            break
    counts = Counter(d["status"] for row in checks for d in row["drawings"])
    return {"test_sha256": test_hash, "selection": SELECTION, "seeds": seeds,
            "input_count": len(checks), "numerical_outcomes": dict(counts), "seed_zero_passed": len(eligible),
            "selected": selected, "preflight": checks}


def run(design_path, output):
    require_single_thread()
    raw = design_path.read_bytes()
    design = json.loads(raw)
    files = ("bench/difficulty_translation_preflight.py", "pipeline/translate.py", "bench/scanner_solver.py",
             "bench/scanner_certificate.py", "bench/scanner_replay.py", "bench/scanner_source_drawing.py")
    meta = {"design_sha256": sha256(raw).hexdigest(), "budget": vars(BUDGET), "seed": 0,
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}}
    numerical = {entry["id"]: entry["drawings"][0].get("figure_sha256") for entry in design["preflight"]}
    observed = []
    with measurements(output, meta) as get:
        for case in design["selected"]:
            row, text = case["row"], case["input"]
            review = {"draft_sha256": sha256(text.encode()).hexdigest(), "checks": []}
            result = get(row, "deduction", lambda: scan_problem(text, "deduction", budget=BUDGET,
                                                               source_review=review, reuse_imports=True))
            saved = sha256(json.dumps(result["original_figure"], separators=(",", ":")).encode()).hexdigest()
            if saved != numerical[row]:
                raise ValueError(f"Row {row}: tested a different numerical drawing.")
            observed.append({"row": row, "status": result["status"], "verified": result["independently_verified"],
                             "verified_in_budget": result["within_easy_limits"],
                             "certificate_status": result["goal_certificate"]["status"],
                             "proof_sha256": sha256(result["proof"].encode()).hexdigest() if result["proof"] else None,
                             "steps": len(result["transcript_check"].get("steps", ()))})
            print(row, result["status"], result["independently_verified"], flush=True)
        write_json(output, {**meta, "counts": dict(Counter(row["status"] for row in observed)),
                            "verified": sum(row["verified"] for row in observed), "records": observed})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    prep = actions.add_parser("freeze")
    prep.add_argument("comparison", type=Path)
    prep.add_argument("output", type=Path)
    prep.add_argument("--split", type=Path, default=SPLIT)
    prep.add_argument("--seeds", type=int, default=16)
    prep.add_argument("--limit", type=int, default=24)
    solve = actions.add_parser("run")
    solve.add_argument("design", type=Path)
    solve.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "freeze":
        if min(args.seeds, args.limit) < 1:
            parser.error("--seeds and --limit must be positive")
        write_json(args.output, freeze(args.comparison, args.split, args.seeds, args.limit))
    else:
        run(args.design, args.output)
