"""Test whether first-drawing failures persist in the solver's ordinary retrying builder."""
import argparse
import inspect
import json
import os
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bench.latvia.failure_audit import audit, termination
from bench.latvia.fresh_drawings import MIN_DISTANCE, summarize
from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.measurement_cache import measurements, require_single_thread
from pipeline.check_figure import check_figure
from pipeline.solve import solve
from pipeline.tools import ProofState

ARCHIVE = ROOT / "results/latvia-domains/completed"
DRAWINGS = ROOT / "results/latvia-audit/fresh-drawings.json"
CONFIG = "circles-deduction.json"
PASS = "all_goals_hold"
FAIL = "unbuilt"


def load(path):
    return json.loads(path.read_text())


def totals(rows, seed_count):
    summary = {}
    for status in ("proved", "unproved"):
        group = [r for r in rows if r["archive_status"] == status]
        summary[status] = {
            "cases": len(group),
            "cases_with_construction_failure": sum(bool(r["unbuilt"]) for r in group),
            "attempts": len(group) * seed_count,
            "construction_failures": sum(len(r["unbuilt"]) for r in group),
            "passed": sum(r["all_goals_hold"] for r in group),
        }
    return summary


def unique_rows(rows):
    by_hash = {}
    for row in sorted(rows, key=lambda r: r["name"]):
        key = row["formalization_sha256"]
        prior = by_hash.get(key)
        if prior is None:
            by_hash[key] = row
            continue
        if {k: v for k, v in prior.items() if k != "name"} != {
                k: v for k, v in row.items() if k != "name"}:
            raise ValueError(f"Identical formalizations disagree in the archived grouping: {row['name']}")
    return list(by_hash.values())


def select_cases(rows, seeds):
    eligible = [r for r in unique_rows(rows)
                if r["archive_status"] == "unproved" and r["unbuilt"] and r[PASS]]
    selected = []
    for row in sorted(eligible, key=lambda r: (-len(r["unbuilt"]), r["name"]))[:3]:
        exceptions = set(row["unbuilt"] + row["degenerate"] + [r["seed"] for r in row["failed_goals"]])
        selected.append({
            "name": row["name"],
            "archived_unbuilt": len(row["unbuilt"]),
            "seeds": {PASS: min(set(seeds) - exceptions), FAIL: min(row["unbuilt"])},
        })
    return selected


def archive_evidence():
    outcome_summary, _ = audit()
    hashes = load(ARCHIVE / "original-inputs.json")["problems"]
    known_unproved = set(outcome_summary["problems_with_no_proof_in_original_or_merge_retry"])
    drawing = load(DRAWINGS)
    drawing_totals = summarize(drawing, hashes)
    cases = [
        {**r, "archive_status": "unproved" if r["name"] in known_unproved else "proved"}
        for r in sorted(drawing["records"], key=lambda r: r["name"])
    ]
    seeds = list(range(drawing["first_seed"], drawing["exclusive_end_seed"]))
    archival = {
        "seeds": seeds,
        "by_contest_id": totals(cases, len(seeds)),
        "by_exact_formalization": totals(unique_rows(cases), len(seeds)),
        "cases": cases,
    }
    if sum(g["passed"] for g in archival["by_contest_id"].values()) != drawing_totals[PASS]:
        raise ValueError("Archived grouping does not account for all passing drawings")
    return archival, select_cases(cases, seeds)


def new_builder(problem, seed):
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    normalized = ProofState.from_text(problem).text()
    return JGEXProblemBuilder(rng=seed).with_problem_from_txt(normalized)


def trace_build(builder):
    """Observe native calls while leaving the original RNG and validation arguments untouched."""
    from newclid.jgex import problem_builder

    build = problem_builder.build_newclid_problem
    valid = problem_builder.nc_problem_is_valid
    attempts = []

    def observe_build(*args, **kwargs):
        try:
            result = build(*args, **kwargs)
        except Exception as exc:
            attempts.append(f"construction_error:{type(exc).__name__}")
            raise
        attempts.append("built_pending_validation")
        return result

    def observe_validation(setup):
        try:
            accepted = valid(setup)
        except Exception as exc:
            attempts[-1] = f"validation_error:{type(exc).__name__}"
            raise
        attempts[-1] = "accepted" if accepted else "predicate_rejected"
        return accepted

    with (patch.object(problem_builder, "build_newclid_problem", observe_build),
          patch.object(problem_builder, "nc_problem_is_valid", observe_validation)):
        try:
            setup = builder.build()
        except Exception as exc:
            return None, {"attempts": attempts, "error": type(exc).__name__}
    return setup, {"attempts": attempts, "error": None}


def matches_blind_audit(draw, arm):
    if arm == FAIL:
        return not draw["built"]
    return (draw["built"] and draw["goals"] and all(draw["goals"].values())
            and (draw["min_distance"] is None or draw["min_distance"] >= MIN_DISTANCE))


def blind_comparison(problem, seeds):
    rows = {r.seed: asdict(r) for r in check_figure(problem, seeds=max(seeds.values()) + 1)}
    out = []
    for arm, seed in seeds.items():
        row = rows[seed]
        if not matches_blind_audit(row, arm):
            raise ValueError(f"Drawing audit outcome changed at seed {seed} ({arm})")
        out.append({"arm": arm, **row})
    return out


def archived_source_hashes():
    sources = [DRAWINGS, *sorted(ARCHIVE.glob("*.jsonl")), ARCHIVE / "original-inputs.json",
               ARCHIVE / "revised-inputs.json", ARCHIVE / "summary.json"]
    return {str(path.relative_to(ROOT)): sha256(path) for path in sources}


def protocol(base):
    from newclid.jgex import problem_builder

    signature = inspect.signature(problem_builder.JGEXProblemBuilder.build)
    cap = signature.parameters["max_attempts_to_satisfy_goals_numerically"].default
    if cap != 100:
        raise ValueError("Expected the archived Newclid builder to allow 100 whole-figure attempts")
    return {
        "inputs_sha256": archived_source_hashes(),
        "newclid_builder_source_sha256": sha256(Path(inspect.getfile(problem_builder))),
        "config": CONFIG,
        "config_sha256": sha256(base),
        "cpu_affinity": sorted(os.sched_getaffinity(0)),
        "goal_aware_whole_figure_limit": cap,
        "seed_pair_selection": "Highest unbuilt counts among unproved distinct texts with both outcomes, "
                               "then ascending study ID. Use lowest passing and lowest unbuilt seed.",
    }


def analyze_measurements(seed_zero, pairs):
    return {
        "seed_zero_builds": Counter(
            "first_attempt" if r["attempts"] == ["accepted"]
            else "after_retry" if r["error"] is None else "failed"
            for r in seed_zero
        ),
        "seed_zero_whole_figure_attempts": Counter(len(r["attempts"]) for r in seed_zero),
        "paired_solver_outcomes": Counter(
            f"{r['arm']}:{termination(r['solver'])}" for r in pairs
        ),
        "paired_builder_first_attempts": Counter(
            f"{r['arm']}:{r['goal_aware_builder']['attempts'][0]}" for r in pairs
        ),
        "paired_builder_success": Counter(
            r["arm"] for r in pairs if r["goal_aware_builder"]["error"] is None
        ),
    }


def unbuilt_cells(archival):
    return [(r["name"], seed, r["archive_status"])
            for r in archival["cases"] for seed in r["unbuilt"]]


def summarize_unbuilt(rows):
    report = {}
    for status in ("proved", "unproved"):
        cohort = [r for r in rows if r["archive_status"] == status]
        report[status] = {
            "cells": len(cohort),
            "first_attempt_built": sum(r["attempts"] == ["accepted"] for r in cohort),
            "built_after_retry": sum(r["error"] is None and len(r["attempts"]) > 1 for r in cohort),
            "failed_to_build": sum(r["error"] is not None for r in cohort),
            "whole_attempts": Counter(len(r["attempts"]) for r in cohort),
            "attempt_outcomes": Counter(a for r in cohort for a in r["attempts"]),
        }
    return report


def unbuilt_overview(archival, rows):
    hashes = {r["name"]: r["formalization_sha256"] for r in archival["cases"]}
    seen = {}
    for row in rows:
        key = hashes[row["name"]], row["seed"]
        corresponding = seen.setdefault(key, row)
        if (corresponding["attempts"], corresponding["error"]) != (row["attempts"], row["error"]):
            raise ValueError(f"Builder replays disagree for identical formalizations: {row['name']}")
    return {"by_contest_id": summarize_unbuilt(rows),
            "by_exact_formalization": summarize_unbuilt(seen.values())}


def run_unbuilt(output):
    require_single_thread()
    archival, _ = archive_evidence()
    cells = unbuilt_cells(archival)
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        problems, paths = prepare(work)
        if load(work / "inputs.json") != load(ARCHIVE / "revised-inputs.json"):
            raise ValueError("Use the solver and environment in the revised scan manifest")
        info = protocol(next(p for p in paths if p.name == CONFIG))
        info.pop("seed_pair_selection")
        info["cohort"] = "Replay of every archived one-attempt unbuilt cell"
        with measurements(output, info) as get:
            rows = [
                {"name": name, "seed": seed, "archive_status": status, **get(
                    name, ["goal_aware_builder", seed],
                    lambda: trace_build(new_builder(problems[name], seed))[1],
                )}
                for name, seed, status in cells
            ]
            report = {"protocol": info, "rows": rows, "observed": unbuilt_overview(archival, rows)}
            verify_unbuilt(report)
            write_json(output, report)


def run(output):
    require_single_thread()
    archival, selected = archive_evidence()
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        problems, paths = prepare(work)
        if load(work / "inputs.json") != load(ARCHIVE / "revised-inputs.json"):
            raise ValueError("Use the solver and environment in the revised scan manifest")
        base = next(p for p in paths if p.name == CONFIG)
        config = load(base)
        info = protocol(base)
        pending = {**info, "selected": selected}
        with measurements(output, pending) as get:
            seed_zero = [
                {"name": row["name"], **get(
                    row["name"], ["goal_aware_builder", 0],
                    lambda: trace_build(new_builder(problems[row["name"]], 0))[1],
                )}
                for row in archival["cases"] if row["archive_status"] == "unproved"
            ]
            print(f"Recorded ordinary root construction on {len(seed_zero)} unproved contest IDs", flush=True)
            pairs = []
            for index, case in enumerate(selected):
                name = case["name"]
                diagram_checks = blind_comparison(problems[name], case["seeds"])
                order = diagram_checks if index % 2 == 0 else reversed(diagram_checks)
                for check in order:
                    seed = check["seed"]
                    config["tools"]["ddar"]["options"]["seed"] = seed
                    builder = get(name, ["goal_aware_builder", seed],
                                  lambda: trace_build(new_builder(problems[name], seed))[1])
                    result = get(name, ["deduction", seed], lambda: asdict(solve(problems[name], config)))
                    pairs.append({"name": name, "arm": check["arm"], "seed": seed,
                                  "goal_blind_single_attempt": check,
                                  "goal_aware_builder": builder, "solver": result})
                    print(name, check["arm"], seed, result["failure_reason"] or "proved", flush=True)
            report = {
                "protocol": info, "archive": archival, "selected": selected,
                "seed_zero": seed_zero, "seed_pairs": pairs,
                "observed": analyze_measurements(seed_zero, pairs),
            }
            verify(report)
            if any(path in json.dumps(report) for path in ("/home/", "/tmp/")):
                raise ValueError("Review diagnostic records for private filesystem paths before publishing")
            write_json(output, report)


def verify_protocol(info):
    if info["inputs_sha256"] != archived_source_hashes():
        raise ValueError("Stored source checksums differ")
    plan = load(ROOT / "results/latvia-domain-plan.json")
    if info["config"] != CONFIG or plan["configs"][CONFIG] != info["config_sha256"]:
        raise ValueError("Stored circle configuration differs from the archived plan")
    if info["goal_aware_whole_figure_limit"] != 100:
        raise ValueError("Stored builder limit differs from the planned limit")


def verify_trace(trace):
    attempts = trace["attempts"]
    if not (0 < len(attempts) <= 100) or ("accepted" in attempts[:-1]) or (
            (trace["error"] is None) != (attempts[-1] == "accepted")):
        raise ValueError("Invalid whole-figure retry trace")


def verify_unbuilt(report):
    archival, _ = archive_evidence()
    verify_protocol(report["protocol"])
    cells = [(r["name"], r["seed"], r["archive_status"]) for r in report["rows"]]
    if cells != unbuilt_cells(archival):
        raise ValueError("Expected one replay for every archived unbuilt seed")
    for trace in report["rows"]:
        verify_trace(trace)
    observed = unbuilt_overview(archival, report["rows"])
    if json.loads(json.dumps(observed)) != json.loads(json.dumps(report["observed"])):
        raise ValueError("Stored replay totals differ from the recorded experiments")


def verify(report):
    archival, selected = archive_evidence()
    if report["archive"] != archival or report["selected"] != selected:
        raise ValueError("Archived drawing evidence or case selection differs")
    verify_protocol(report["protocol"])
    expected_seed_zero = [r["name"] for r in archival["cases"] if r["archive_status"] == "unproved"]
    if [r["name"] for r in report["seed_zero"]] != expected_seed_zero:
        raise ValueError("Seed-zero builder observations must cover each unproved contest ID")
    pairs = report["seed_pairs"]
    observed_pairs = {(r["name"], r["arm"], r["seed"]) for r in pairs}
    expected_pairs = {(c["name"], a, seed) for c in selected for a, seed in c["seeds"].items()}
    if observed_pairs != expected_pairs or len(pairs) != len(expected_pairs):
        raise ValueError("Incomplete or duplicate seed comparisons")
    for row in pairs:
        draw = row["goal_blind_single_attempt"]
        if ((draw["arm"], draw["seed"]) != (row["arm"], row["seed"])
                or not matches_blind_audit(draw, row["arm"])):
            raise ValueError("Measured one-attempt outcome differs from the planned seed class")
    for trace in report["seed_zero"] + [r["goal_aware_builder"] for r in pairs]:
        verify_trace(trace)
    # JSON encodes Counter keys as strings, so normalize a fresh calculation for verification.
    observed = analyze_measurements(report["seed_zero"], pairs)
    if json.loads(json.dumps(observed)) != json.loads(json.dumps(report["observed"])):
        raise ValueError("Stored outcome totals differ from the recorded experiments")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true", help="verify the report offline")
    parser.add_argument("--unbuilt", action="store_true", help="replay ordinary construction at every archived unbuilt seed")
    args = parser.parse_args()
    if args.check:
        check = verify_unbuilt if args.unbuilt else verify
        check(load(args.output))
        print("Verified drawing-seed evidence")
    else:
        measure = run_unbuilt if args.unbuilt else run
        measure(args.output)
