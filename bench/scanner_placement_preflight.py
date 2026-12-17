"""Check source geometry and numeric goals without running deduction."""
import argparse
from collections import Counter
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from bench.scanner_placements import REGISTER, placement_reviews
from bench.scanner_solver import validate_problem
from bench.scanner_source_drawing import select_source_drawing


def draw_case(case, row, seeds, attempt_limit=1):
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import nc_problem_is_valid

    text = validate_problem(row["revised_draft"])
    drawings = []
    for seed in seeds:
        # A seed initializes one stream. Retrying under the same seed must advance
        # that stream. The goal is attached only after a source-conforming drawing
        # is selected, so even a false goal does not cause another attempt.
        selected = select_source_drawing(text, row, JGEXProblemBuilder(rng=seed), attempt_limit)
        if selected.setup is not None:
            numeric = nc_problem_is_valid(selected.setup)
            status = "drawing_and_goal_passed" if numeric else "numeric_goal_failed"
            figure_sha256 = hashlib.sha256(json.dumps(selected.coordinates, separators=(",", ":")).encode()).hexdigest()
            drawings.append({"seed": seed, "status": status, "selected_attempt": selected.attempt,
                             "figure_sha256": figure_sha256, "numeric_goal": numeric,
                             "rejected_attempts": selected.rejected})
        else:
            status = ("source_placement_failed" if any("placement_failures" in reject for reject in selected.rejected)
                      else "drawing_failed")
            drawings.append({"seed": seed, "status": status, "rejected_attempts": selected.rejected})
    return {"id": case, "input_sha256": row["placement_review"]["draft_sha256"],
            "counts": dict(Counter(entry["status"] for entry in drawings)), "drawings": drawings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=32, help="number of consecutive seeds to check")
    parser.add_argument("--start-seed", type=int, default=0, help="first seed to check")
    parser.add_argument("--attempts", type=int, default=1, help="maximum whole-drawing attempts per seed")
    parser.add_argument("--cohort", choices=("usamo", "latvian"), default="usamo")
    parser.add_argument("--output", type=Path, help="save the checked seeds to a new JSON file")
    args = parser.parse_args()
    if args.seeds < 1 or args.attempts < 1 or args.start_seed < 0:
        parser.error("--seeds and --attempts must be positive, and --start-seed must be nonnegative.")
    seeds = list(range(args.start_seed, args.start_seed + args.seeds))
    results = [draw_case(case, row, seeds, args.attempts) for case, row in placement_reviews(args.cohort).items()]
    for row in results:
        print(row["id"], json.dumps(row["counts"], ensure_ascii=False))
    if args.output:
        report = {"kind": "source-conforming drawing selection before numeric goal check; deductive search disabled",
                  "cohort": args.cohort, "register_sha256": hashlib.sha256(REGISTER.read_bytes()).hexdigest(),
                  "software": {package: version(package) for package in ("newclid", "numpy", "scipy")},
                  "try_limit_per_seed": args.attempts, "seeds": seeds, "cases": results}
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")


if __name__ == "__main__":
    main()
