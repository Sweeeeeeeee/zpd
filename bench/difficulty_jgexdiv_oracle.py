"""Probe the one-point search with published JGEXDiv reference helpers."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path

from bench.difficulty_fleet_solver import BUDGET, config_for, outcome
from bench.difficulty_scanner_mix import attempt, settings
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_jgexdiv import EXPECTED_BLOB, load_cases
from bench.scanner_solver import validate_problem


def run(dataset, output):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    cases = {item["row"]: (item, problem) for item, problem in load_cases(dataset)
             if item["removed_reference_helpers"]}
    config, rules = settings({}, (0, 0))
    sources = ("bench/difficulty_jgexdiv_oracle.py", "bench/difficulty_fleet_solver.py", "bench/difficulty_scanner_mix.py",
               "bench/scanner_jgexdiv.py", "bench/scanner_solver.py", "bench/scanner_certificate.py", "bench/scanner_auxiliary.py",
               "bench/scanner_replay.py", "pipeline/tools.py", "ddar/engine.py")
    provenance = {"dataset_blob": EXPECTED_BLOB, "budget": vars(BUDGET), "diagnostic_candidate_slice_s": 16,
                  "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}}
    with dataset.open(encoding="utf-8-sig", newline="") as stream:
        inputs = list(csv.DictReader(stream))
    records, exclusions = [], []
    with measurements(output, provenance) as get:
        for index, (item, problem) in cases.items():
            if problem is None:
                exclusions.append(item)
                continue
            original, goal = problem.split(" ? ")
            declaration = inputs[index - 1]["JGEX_problem_statement"].split("?", 1)[0].split("|", 1)[1]
            helpers = [" ".join(clause.split()) for clause in declaration.split(";") if clause.strip()]
            try:
                assembled = validate_problem(f"{original}; {'; '.join(helpers)} ? {goal}")
                clauses = assembled.split(" ? ")[0].split("; ")[len(original.split("; ")):]
            except ValueError as exc:
                exclusions.append({**item, "excluded": str(exc)})
                continue
            arms = {"given": [], "first_helper": [clauses[:1]], "all_helpers": [clauses]}
            results, saved = {}, {}
            for name, additions in arms.items():
                key = tuple(map(tuple, additions))
                if key not in saved:
                    options = config_for(config, problem, additions)
                    if additions:
                        options["tools"]["ddar"]["options"].update(initial_slice_s=5, candidate_slice_s=16)
                    saved[key] = get(index, name, lambda: attempt(problem, options, rules, BUDGET))
                results[name] = saved[key]
            figures = {json.dumps(result["original_figure"], sort_keys=True) for result in results.values()}
            if len(figures) != 1:
                raise ValueError(f"Starting drawing changed for JGEXDiv row {index}.")
            records.append({**item, "input": problem, "helpers": clauses, "results": results})
            print(index, len(clauses), [outcome(result) for result in results.values()], flush=True)
        summary = {name: dict(Counter(outcome(row["results"][name]) for row in records))
                   for name in ("given", "first_helper", "all_helpers")}
        write_json(output, {**provenance, "exclusions": exclusions, "summary": summary, "records": records})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.dataset, args.output)
