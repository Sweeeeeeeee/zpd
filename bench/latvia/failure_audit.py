"""Audit the recorded Latvian scan outcomes and their matched follow-ups."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from bench.latvia.domain_results import POLICIES
from bench.latvia.finalize import category
from bench.latvia.fresh_drawings import summarize as summarize_fresh_drawings
from bench.latvia.paired_ar import records
from bench.latvia.restricted_budget import check as check_restricted_budget
from bench.latvia.restricted_budget import digest
from bench.latvia.retry_merges import affected
from bench.latvia.scan_plan import DOMAINS, ROOT, sha256


def termination(row):
    """Classify what the record says happened at the end of a run."""
    proof = bool((row["proof"] or "").strip())
    reason = (row["failure_reason"] or "").strip()
    if row["solved"] != proof or (proof and reason):
        raise ValueError(f"Inconsistent proof and outcome for {row.get('name')}")
    if proof:
        return "proved"
    if not reason:
        return "unknown_termination"
    if affected(row):
        return "line_merge_error"
    if reason == "DDAR saturated and no proposer tools are enabled":
        return "deduction_exhausted"
    if reason == "no usable proposals":
        return "no_usable_proposals"
    for prefix, label in (
        ("time limit", "wall_time_limit"),
        ("load limit", "load_time_limit"),
        ("memory limit", "memory_limit"),
        ("CPU limit", "cpu_time_limit"),
        ("budget:", "search_budget_limit"),
        ("not solved within depth", "depth_limited"),
        ("deduction engine failed:", "engine_error"),
        ("problem could not be built:", "build_error"),
        ("crashed:", "process_error"),
    ):
        if reason.startswith(prefix):
            return label
    return "other_unproved"


def record_key(row):
    return row["config"], row["name"]


def merge_pairs(originals, rows):
    """Verify completeness under the runner's archived retry selection rule."""
    eligible = {key for key, row in originals.items() if affected(row)}
    indexed = {}
    for row in rows:
        key = record_key(row)
        if key not in eligible or key in indexed:
            raise ValueError(f"Unexpected or duplicate merge retry {key}")
        if row["baseline_record_sha256"] != digest(originals[key]):
            raise ValueError(f"Merge retry source digest differs for {key}")
        indexed[key] = row
    if set(indexed) != eligible:
        raise ValueError("Some eligible original runs lack a merge retry")
    return indexed


def scheduled_context(path, input_path, keys):
    execution = json.loads(path.read_text())
    if execution["input_sha256"] != sha256(input_path):
        raise ValueError(f"Execution record uses different scan inputs in {path}")
    before_keys = [
        (config, name)
        for config, names in execution["completed_before_parallel"].items()
        for name in names
    ]
    before = set(before_keys)
    intervals = {record_key(row): row for row in execution["scheduled_cases"]}
    if (len(before) != len(before_keys) or len(intervals) != len(execution["scheduled_cases"])
            or before & intervals.keys()
            or before | intervals.keys() != keys):
        raise ValueError(f"Execution record coverage differs from scan rows in {path}")
    # Compare only complete recorded intervals. An incomplete interval cannot
    # establish how long the process overlapped with its peers.
    result = dict.fromkeys(before, "before_scheduler_change")
    complete = {key: row for key, row in intervals.items() if "finish_unix" in row}
    for key, row in intervals.items():
        if key not in complete:
            result[key] = "incomplete_interval"
            continue
        if row["finish_unix"] < row["start_unix"]:
            raise ValueError(f"Execution record ends before it starts for {key}")
        overlaps = any(
            key != peer and row["start_unix"] < other["finish_unix"] and other["start_unix"] < row["finish_unix"]
            for peer, other in complete.items()
        )
        result[key] = "overlap_recorded" if overlaps else "no_overlap_recorded"
    return execution["solver_commit"], result


def budget_checks(source, originals, original_wins, revised_path):
    """Bind both extended-budget archives to the matching 60-second record."""
    restricted = source / "restricted-budget-180.json"
    doc = json.loads(restricted.read_text())
    comparisons = []
    for row in check_restricted_budget(source, doc):
        prior = originals[record_key(row)]
        if row["prior_sha256"] != digest(prior):
            raise ValueError(f"Restricted retest differs from the completed scan for {row['name']}")
        comparisons.append(("original", prior, row, doc["time_s"], restricted.relative_to(source)))

    paired = source / "paired-ar"
    if sha256(paired / "revised-inputs.json") != sha256(revised_path):
        raise ValueError("The repeated AR comparison uses different revised inputs")
    configs = ("full-deduction", "full_no_ar-deduction")
    revised = {}
    for config in configs:
        group = records(paired / f"revised-{config}.jsonl", config)
        if set(group) != original_wins:
            raise ValueError("Repeated AR comparison differs from the original full-rule wins")
        revised.update({(config, name): row for name, row in group.items()})
    paired_budget = paired / "budget-180.json"
    extra = json.loads(paired_budget.read_text())
    if (extra["revised_inputs_sha256"] != sha256(revised_path)
            or (extra["time_s"], extra["memory_mib"]) != (180, 2048)):
        raise ValueError("Unexpected inputs or limits for the extended AR comparison")
    selected = {name for name in original_wins if termination(revised[configs[0], name]) == "wall_time_limit"}
    expected = {(config, name) for config in configs for name in selected}
    if {record_key(row) for row in extra["rows"]} != expected or len(extra["rows"]) != len(expected):
        raise ValueError("Incomplete or unexpected extended AR comparison selection")
    for row in extra["rows"]:
        prior = revised[record_key(row)]
        if row["prior_record_sha256"] != digest(prior):
            raise ValueError(f"Extended AR retest source digest differs for {row['name']}")
        comparisons.append(("revised", prior, row, extra["time_s"], paired_budget.relative_to(source)))

    return revised, [
        {"name": row["name"], "config": row["config"], "solver_version": version,
         "prior_termination": termination(prior), "extended_termination": termination(row),
         "prior_search_budget_s": 60, "extended_search_budget_s": seconds,
         "prior_record_sha256": digest(prior), "extended_record_file": source_file.as_posix(),
         "extended_elapsed_s": row["wall_time"],
         "same_proof_as_original_full_deduction": (
             row["proof"] == originals["full-deduction", row["name"]]["proof"] if row["solved"] else None)}
        for version, prior, row, seconds, source_file in comparisons
    ]


def paired_transitions(outcomes, names):
    """Compare one study setting at a time on the same original problem IDs."""
    settings = [domain + suffix for domain in DOMAINS for suffix in ("", "_no_ar")]

    def compare(left, right):
        counts = Counter((outcomes[left, name], outcomes[right, name]) for name in names)
        return {"left": left, "right": right, "transitions": [
            {"left": a, "right": b, "count": n} for (a, b), n in sorted(counts.items())
        ]}

    return {
        "algebraic_reasoning": [compare(f"{d}-{p}", f"{d}_no_ar-{p}") for d in DOMAINS for p in POLICIES],
        "proposer_policy": [compare(f"{s}-{a}", f"{s}-{b}") for s in settings for a, b in combinations(POLICIES, 2)],
        "rule_set": [compare(f"{a}{s}-{p}", f"{b}{s}-{p}") for a, b in combinations(DOMAINS, 2)
                     for s in ("", "_no_ar") for p in POLICIES],
    }


def timeout_summary(rows, outcomes):
    timed = [row for key, row in rows.items() if outcomes[key] == "wall_time_limit"]
    search_elapsed = [round(row["wall_time"] - row["load_time"], 3) for row in timed]
    return {
        "count": len(timed),
        "after_load_s_min_max": [min(search_elapsed), max(search_elapsed)] if timed else [],
        "records_with_ddar_or_proposer_counts": sum(bool(row["tool_calls"] or row["ddar_calls"]) for row in timed),
    }


def context_counts(context, outcomes):
    groups = defaultdict(Counter)
    for key, label in context.items():
        groups[label][outcomes[key]] += 1
    return dict(groups)


def fresh_drawings(path, problem_hashes):
    doc = json.loads(path.read_text())
    summarize_fresh_drawings(doc, problem_hashes)
    return {row["name"]: row for row in doc["records"]}


def audit(results=ROOT / "results"):
    source = results / "latvia-domains"
    completed = source / "completed"
    manifest_path = results / "latvia-domain-plan.json"
    original_path = completed / "original-inputs.json"
    revised_path = completed / "revised-inputs.json"
    plan = json.loads(manifest_path.read_text())
    manifest = json.loads(original_path.read_text())
    revised_manifest = json.loads(revised_path.read_text())
    original_sources = manifest.pop("solver_sources")
    revised_sources = revised_manifest.pop("solver_sources")
    if (manifest["configuration_manifest_sha256"] != sha256(manifest_path)
            or original_sources == revised_sources or manifest != revised_manifest):
        raise ValueError("Original and revised inputs must share the frozen plan, corpus and environment")
    if sha256(source / "inputs.json") != sha256(original_path):
        raise ValueError("The restricted retests use a different original input manifest")
    names = sorted(manifest["problems"])
    configs = [Path(name).stem for name in plan["configs"]]
    expected = {f"{d}{s}-{p}" for d in DOMAINS for s in ("", "_no_ar") for p in POLICIES}
    if set(configs) != expected or len(configs) != len(expected):
        raise ValueError("Missing or unexpected configurations in the frozen plan")
    originals = {}
    for config in configs:
        group = records(completed / f"{config}.jsonl", config)
        if set(group) != set(names):
            raise ValueError(f"Incomplete original record coverage for {config}")
        originals.update({(config, name): row for name, row in group.items()})
    retry_lines = (completed / "retries.jsonl").read_text().splitlines()
    repairs = merge_pairs(originals, map(json.loads, retry_lines))
    original_outcomes = {key: termination(row) for key, row in originals.items()}
    repair_outcomes = {key: termination(row) for key, row in repairs.items()}
    reported = json.loads((completed / "summary.json").read_text())
    original_proved = {n for (_, n), value in original_outcomes.items() if value == "proved"}
    repair_proved = {n for (_, n), value in repair_outcomes.items() if value == "proved"}
    totals = (len(names), len(originals), len(repairs), len(original_proved))
    if (tuple(reported[key] for key in ("problems", "runs", "retried", "proved_by_any")) != totals
            or set(reported["configurations"]) != expected):
        raise ValueError("Published summary and archived scan coverage differ")
    by_config = {}
    for config in configs:
        published = reported["configurations"][config]
        for phase, rows in (("baseline", originals), ("retries", repairs)):
            if Counter(category(row) for key, row in rows.items() if key[0] == config) != published[phase]:
                raise ValueError(f"Published {phase} counts differ for {config}")
        by_config[config] = {
            "original": Counter(original_outcomes[config, name] for name in names),
            "merge_retry": Counter(repair_outcomes[config, name] for name in names if (config, name) in repairs),
        }

    original_commit, original_context = scheduled_context(source / "execution/baseline.json", original_path, originals.keys())
    revised_commit, revised_context = scheduled_context(source / "execution/retries.json", revised_path, repairs.keys())
    full_wins = {name for name in names if original_outcomes["full-deduction", name] == "proved"}
    revised_pairs, budget = budget_checks(source, originals, full_wins, revised_path)
    drawings = fresh_drawings(results / "latvia-audit/fresh-drawings.json", manifest["problems"])

    proofless = set(names) - original_proved - repair_proved
    original_timed_out = {name for (_, name), outcome in original_outcomes.items() if outcome == "wall_time_limit"}
    retry_timed_out = {name for (_, name), outcome in repair_outcomes.items() if outcome == "wall_time_limit"}
    merge_transitions = Counter((original_outcomes[key], outcome) for key, outcome in repair_outcomes.items())
    summary = {
        "inputs": {"original_commit": original_commit, "revised_commit": revised_commit,
                   "original_inputs_sha256": sha256(original_path), "revised_inputs_sha256": sha256(revised_path),
                   "configuration_manifest_sha256": sha256(manifest_path),
                   "checkpoint_sha256": {p: v for p, v in plan["sources"].items() if p.endswith(".pt")}},
        "problems": len(names),
        "original_terminations": Counter(original_outcomes.values()),
        "merge_retry_terminations": Counter(repair_outcomes.values()),
        "merge_retry_transitions": [
            {"original": a, "retry": b, "count": n} for (a, b), n in sorted(merge_transitions.items())
        ],
        "original_proved_problems": len(original_proved),
        "additional_problems_proved_by_merge_retry": sorted(repair_proved - original_proved),
        "problems_with_no_proof_in_original_or_merge_retry": sorted(proofless),
        "original_terminations_among_problems_with_no_proof": Counter(
            v for (_, n), v in original_outcomes.items() if n in proofless),
        "distinct_problems_with_each_original_termination_among_problems_with_no_proof": Counter(
            v for _, v in {(n, v) for (_, n), v in original_outcomes.items() if n in proofless}),
        "timeouts": {"original": timeout_summary(originals, original_outcomes),
                     "merge_retry": timeout_summary(repairs, repair_outcomes),
                     "problems_with_no_proof_and_with_a_timeout": len(proofless & (original_timed_out | retry_timed_out)),
                     "problems_with_no_proof_and_with_timeouts_only_in_retries": sorted(
                         proofless & (retry_timed_out - original_timed_out))},
        "execution_context": {"original": context_counts(original_context, original_outcomes),
                              "merge_retry": context_counts(revised_context, repair_outcomes)},
        "revised_ar_pair_terminations": Counter(termination(row) for row in revised_pairs.values()),
        "extended_budget_pairs": budget,
        "configurations": by_config,
        "original_paired_transitions": paired_transitions(original_outcomes, names),
    }
    cases = [
        {"name": name, "formalization_sha256": manifest["problems"][name],
         "original": {config: original_outcomes[config, name] for config in configs},
         "merge_retry": {config: repair_outcomes[config, name] for config in configs if (config, name) in repairs},
         "revised_ar_pair": {config: termination(revised_pairs[config, name]) for config in configs
                             if (config, name) in revised_pairs},
         "extended_budget_checks": [row for row in budget if row["name"] == name],
         "fresh_drawings": {"unbuilt": len(drawings[name]["unbuilt"]), "degenerate": len(drawings[name]["degenerate"]),
                            "failed_goals": len(drawings[name]["failed_goals"]),
                            "all_goals_hold": drawings[name]["all_goals_hold"]}}
        for name in names
    ]
    return summary, cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for the derived JSON and JSONL report")
    parser.add_argument("--results", type=Path, default=ROOT / "results", help="directory holding the source archives")
    args = parser.parse_args()
    summary, cases = audit(args.results)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "problem-outcomes.jsonl").write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in cases))
    (args.output / "failure-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(f"Audited {sum(summary['original_terminations'].values())} original runs and "
          f"{sum(summary['merge_retry_terminations'].values())} merge retries across {len(cases)} problem IDs.")


if __name__ == "__main__":
    main()
