"""Check whether retrieved constructions can be drawn across fixed random starts."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

from bench.latvia.scan import write_json
from bench.scanner_source_drawing import add_auxiliary_to_source_drawing, select_source_drawing
from pipeline.tools import SOURCE_DRAWING_ATTEMPTS


def preflight(path, seed_count):
    from newclid.jgex.errors import JGEXConstructionError
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import nc_problem_is_valid

    raw = path.read_bytes()
    archive = json.loads(raw)
    seeds = list(range(seed_count))
    rows = []
    for case in archive["measured"]:
        problem = case["input"]
        draft_sha = sha256(problem.encode()).hexdigest()
        review = {"placement_review": {"draft_sha256": draft_sha, "checks": []}}
        outcomes = []
        for seed in seeds:
            selected = select_source_drawing(problem, review, JGEXProblemBuilder(rng=seed), SOURCE_DRAWING_ATTEMPTS)
            if seed == 0 and selected.coordinates != case["results"]["given_8s"]["original_figure"]:
                raise ValueError(f"Row {case['test_row']} changed its original seed-zero drawing.")
            outcome = {"seed": seed, "attempt": selected.attempt}
            if selected.setup is None:
                outcome["status"] = "no_drawing"
            elif not nc_problem_is_valid(selected.setup):
                outcome["status"] = "numeric_goal_failed"
            else:
                try:
                    extended = add_auxiliary_to_source_drawing(selected.setup, case["proposal"], JGEXProblemBuilder(rng=seed))
                except (ValueError, JGEXConstructionError) as error:
                    outcome.update(status="reference_drawing_failed", reason=str(error)[:160])
                else:
                    outcome["status"] = "reference_drawing_passed" if nc_problem_is_valid(extended) else "reference_goal_failed"
            outcomes.append(outcome)
        rows.append({"row": case["test_row"], "input_sha256": draft_sha,
                     "counts": dict(Counter(outcome["status"] for outcome in outcomes)), "seeds": outcomes})
    return {"scope": "Numeric preflight of the translatable retrieved references without symbolic deduction",
            "archive_sha256": sha256(raw).hexdigest(), "test_sha256": archive["test_sha256"],
            "seeds": seeds, "original_drawing_attempt_limit": SOURCE_DRAWING_ATTEMPTS, "newclid": version("newclid"),
            "outcomes": dict(Counter(outcome["status"] for row in rows for outcome in row["seeds"])), "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seeds", type=int, default=32)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive.")
    write_json(args.output, preflight(args.archive, args.seeds))
