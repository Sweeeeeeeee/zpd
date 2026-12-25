"""Audit and compare ZPD scanner policies on the published JGEXDiv v1 dataset."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path

from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_solver import scan_problem, validate_problem
from pipeline.solve import Budget


DATASET = "https://github.com/fieldsmodelorg/JGEXDiv/blob/main/data/dataset"
EXPECTED_BLOB = "bff92fba693052814c35aafb52bb2e4e7539f162"
POLICIES = ("deduction", "one_point")
BUDGET = Budget(time_s=15, load_s=15, cpu_s=25, memory_mb=1024)
SLICES = {"initial_deduction_slice_s": 5, "candidate_deduction_slice_s": 3}


def load_cases(source):
    raw = source.read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if blob != EXPECTED_BLOB:
        raise ValueError(f"Expected JGEXDiv v1 data blob {EXPECTED_BLOB}, got {blob}")
    cases = []
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for offset, row in enumerate(csv.DictReader(stream), start=1):
            root, _, goal = row["JGEX_problem_statement"].strip().partition("?")
            given, separator, _ = root.partition("|")
            item = {"row": offset, "id": int(row["problem_id"]),
                    "upstream_runnable": row["problem_runs_on_Newclid_3.01"] == "yes",
                    "numerical": row["numerical_concept"] == "yes", "removed_reference_helpers": bool(separator)}
            try:
                problem = validate_problem(f"{given.rstrip(' ;')} ? {goal.strip()}")
            except ValueError as exc:
                cases.append((item | {"excluded": str(exc)}, None))
            else:
                cases.append((item | {"input_sha256": hashlib.sha256(problem.encode()).hexdigest()}, problem))
    if len(cases) != 140 or len({case["id"] for case, _ in cases}) != 137:
        raise ValueError("Unexpected JGEXDiv v1 row or problem count")
    return cases


def attempt(problem, policy):
    options = SLICES if policy == "one_point" else {}
    if policy == "recovery":
        options = {"traceback_recovery_s": 3}
        policy = "deduction"
    result = scan_problem(problem, policy, budget=BUDGET, **options)
    original = result["original_figure"]
    proof = result["proof"]
    return {
        "status": result["status"], "reason": result["reason"],
        "figure_sha256": hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest() if original else None,
        "verified_in_budget": result["within_easy_limits"],
        "proof_sha256": hashlib.sha256(proof.encode()).hexdigest() if proof else None,
        "proof_uses_auxiliary": result["proof_uses_auxiliary"], "wall_s": result["wall_time"],
        "cpu_s": result["cpu_time"], "place_and_load_s": result["load_time"],
        "deductions_started": len(result["deduction_starts_s"]),
        "traceback_recovered": result["traceback_recovered"],
        "independently_verified": result["independently_verified"],
        "proof": proof if result["independently_verified"] else None,
    }


def summarize(rows, policies=POLICIES):
    paired = [row for row in rows if "measurements" in row]
    comparable = [row for row in paired if row["same_figure"]]
    summary = {"eligible_rows": len(paired), "same_figure_rows": len(comparable),
               "excluded_rows": len(rows) - len(paired),
               "upstream_reported_runnable": sum(row["upstream_runnable"] for row in rows),
               "helper_stripped_rows": sum(row["removed_reference_helpers"] for row in rows), "policies": {}}
    for policy in policies:
        values = [row["measurements"][policy] for row in paired]
        summary["policies"][policy] = {
            "outcomes": dict(Counter(item["status"] for item in values)),
            "verified_rows": sum(item["verified_in_budget"] for item in values),
            "verified_problems": len({row["id"] for row in paired if row["measurements"][policy]["verified_in_budget"]}),
            "verified_rows_using_auxiliary": sum(item["proof_uses_auxiliary"] is True and item["verified_in_budget"]
                                                 for item in values),
        }
    summary["paired_matching_figures"] = dict(Counter(
        "".join("1" if row["measurements"][policy]["verified_in_budget"] else "0" for policy in policies)
        for row in comparable
    ))
    return summary


def run(source, output, *, recovery=False):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Run the scanner with one logical CPU")
    cases = load_cases(source)
    policies = ("deduction", "recovery") if recovery else POLICIES
    paths = ("bench/scanner_jgexdiv.py", "bench/scanner_solver.py", "bench/scanner_replay.py",
             "bench/scanner_certificate.py", "bench/scanner_auxiliary.py", "bench/latvia/construction.py",
             "bench/latvia/exact_coordinates.py", "pipeline/solve.py",
             "pipeline/search.py", "pipeline/tools.py", "ddar/engine.py", "ddar/runner.py")
    provenance = {
        "dataset": DATASET, "dataset_blob": EXPECTED_BLOB,
        "source_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths},
        "budget": vars(BUDGET), "one_point_slices": SLICES, "logical_cpu": next(iter(os.sched_getaffinity(0))),
    }
    if recovery:
        from importlib.metadata import version
        import platform
        from ddar.domains import domain_config

        provenance.pop("one_point_slices")
        provenance.update({
            "policies": policies, "recovery_seconds": 3, "seed": 0, "rule_set": "full", "ar_mode": "all",
            "enabled_rules": domain_config("full", "all")["enabled_rules"],
            "architecture": platform.machine(), "python": platform.python_version(),
            "packages": {name: version(name) for name in ("newclid", "numpy", "scipy", "sympy", "symengine")},
        })
        for path in ("ddar/domains.py", "ddar/incidence.py", "bench/latvia/circular_traceback.py",
                     "pipeline/configs/domains/full.json", "ddar/configs/domains/full.json"):
            provenance["source_sha256"][path] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    records = []
    with measurements(output, provenance) as get:
        for item, problem in cases:
            if problem is None:
                records.append(item)
                continue
            order = policies if item["row"] % 2 else tuple(reversed(policies))
            results = {policy: get(item["row"], policy, lambda: attempt(problem, policy)) for policy in order}
            a, b = (results[policy]["figure_sha256"] for policy in policies)
            records.append(item | {"measurements": results, "same_figure": a is not None and a == b})
            print(item["row"], item["id"], *(results[policy]["status"] for policy in policies), flush=True)
        write_json(output, {**provenance, "summary": summarize(records, policies), "records": records})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--recovery", action="store_true", help="Compare deduction with and without 3 s of recovery.")
    args = parser.parse_args()
    run(args.source, args.output, recovery=args.recovery)
