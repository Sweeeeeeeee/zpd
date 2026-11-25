"""Compare the archived example and pilot outcomes without rerunning deduction."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

from bench.latvia.domain_results import POLICIES
from bench.latvia.finalize import category
from bench.latvia.paired_ar import records
from bench.latvia.retry_merges import affected
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import DOMAINS, ROOT, sha256

STUDY = ROOT / "results/latvia-domains"
TRANSLATIONS = ROOT / "problems/latvia/geometry_translated"
EXAMPLES = ROOT / "results/examples"
EXAMPLE_NAMES = ("orthocenter_reflection", "right_triangle_median", "tangent_chord", "varignon", "wrong_translation")
SETTINGS = tuple(domain + suffix for domain in DOMAINS for suffix in ("", "_no_ar"))
CONFIGS = tuple(f"{setting}-{policy}" for setting in SETTINGS for policy in POLICIES)


def read_register(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    keyed = {row["id"]: row for row in rows}
    if len(keyed) != len(rows):
        raise ValueError(f"Duplicate problem IDs in {path}")
    return keyed


def pilot_members(working_set, status, frozen_names):
    if working_set.keys() != status.keys() or not frozen_names <= working_set.keys():
        raise ValueError("Working set, status register and frozen problem IDs differ")
    if any(row["pilot"] != status[name]["pilot"] for name, row in working_set.items()):
        raise ValueError("Pilot flags disagree between the working set and status register")
    return [dict(name=name, registry_stage=status[name]["stage"], in_frozen_scan=name in frozen_names)
            for name, row in sorted(working_set.items()) if row["pilot"] == "yes"]


def original_record_hash(row):
    # Finalization exported the decoded original record with a different JSON layout.
    original = json.dumps(row, indent=2, ensure_ascii=False) + "\n"
    return hashlib.sha256(original.encode()).hexdigest()


def point_witnesses(rows):
    return [dict(name=row["name"], config=row["config"], **point)
            for row in rows if row["solved"] for point in row["aux"]]


def transformer_invocation(row):
    calls = row["tool_calls"].get("transformer")
    if calls is None:
        return "unknown"
    return "called" if calls > 0 else "not_called"


def summarize(rows, policy):
    result = dict(runs=len(rows), outcomes=dict(sorted(Counter(map(category, rows)).items())),
                  proved=sorted(row["name"] for row in rows if row["solved"]),
                  added_point_proofs=point_witnesses(rows))
    if policy == "combined":
        result["transformer_invocations"] = dict(sorted(Counter(map(transformer_invocation, rows)).items()))
        # At this search depth, reaching exhaustion requires at least one child without an engine error.
        result["runs_with_a_nonerror_child"] = sum(
            bool(row["aux"]) if row["solved"] else row["failure_reason"] == "not solved within depth 1"
            for row in rows
        )
    return result


def summarize_examples(examples):
    pairs = {setting: [] for setting in SETTINGS}
    for name in EXAMPLE_NAMES:
        path = examples / f"{name}.json"
        rows = json.loads(path.read_text())["records"]
        by_config = {row["config"]: row for row in rows}
        if len(rows) != len(by_config):
            raise ValueError(f"Duplicate example configurations in {path}")
        for setting in SETTINGS:
            h, m = by_config[setting], by_config[f"{setting}_transformer"]
            shared = ("ddar", "search", "heuristics", "budget")
            if any(h["settings"][key] != m["settings"][key] for key in shared):
                raise ValueError(f"Unmatched example settings for {name} and {setting}")
            if (h["settings"]["proposer_order"] != ["heuristics"]
                    or m["settings"]["proposer_order"] != ["transformer", "heuristics"]
                    or m["settings"]["transformer"]["checkpoint"] != "geo-lm/runs/mid/best.pt"):
                raise ValueError(f"Unexpected example proposer policy for {name} and {setting}")
            times = [row["resources"]["used"]["wall_time_s"] for row in (h, m)]
            pairs[setting].append(dict(name=name, heuristics=category({**h, "name": name}),
                                       combined=category({**m, "name": name}),
                                       added_points={"heuristics": h["aux"], "combined": m["aux"]},
                                       combined_minus_heuristics_wall_s=round(times[1] - times[0], 3)))
    deltas = [pair["combined_minus_heuristics_wall_s"] for group in pairs.values() for pair in group]
    return dict(paired_cells=len(deltas), median_wall_difference_s=round(median(deltas), 3), settings=pairs)


def compare(archive, translations, examples):
    original_path, revised_path = (archive / f"{version}-inputs.json" for version in ("original", "revised"))
    original, revised = (json.loads(path.read_text()) for path in (original_path, revised_path))
    if original.keys() != revised.keys() or any(original[key] != revised[key] for key in original
                                               if key != "solver_sources"):
        raise ValueError("The original and retry corpora, settings or environments differ")
    if original["solver_sources"] == revised["solver_sources"]:
        raise ValueError("Expected distinct solver sources for original and retry records")
    names = set(original["problems"])
    working_path, status_path = (translations / filename for filename in ("working_set.csv", "status.csv"))
    members = pilot_members(read_register(working_path), read_register(status_path), names)
    measured = {row["name"] for row in members if row["in_frozen_scan"]}
    ended = json.loads((archive / "summary.json").read_text())
    if (ended["problems"] != len(names) or ended["runs"] != len(CONFIGS) * len(names)
            or set(ended["configurations"]) != set(CONFIGS)):
        raise ValueError("The archived comparison matrix is incomplete")

    baseline = {}
    corpus_points = []
    for config in CONFIGS:
        rows = records(archive / f"{config}.jsonl", config)
        expected = ended["configurations"][config]["baseline"]
        if rows.keys() != names or Counter(map(category, rows.values())) != expected:
            raise ValueError(f"Missing or inconsistent original records for {config}")
        baseline[config] = rows
        corpus_points.extend(point_witnesses(rows.values()))

    retries = {config: {} for config in CONFIGS}
    retry_rows = [json.loads(line) for line in (archive / "retries.jsonl").read_text().splitlines()]
    for row in retry_rows:
        config, name = row["config"], row["name"]
        if config not in baseline or name not in baseline[config] or name in retries[config]:
            raise ValueError(f"Unmatched or duplicate retry for {config}, {name}")
        if row["baseline_record_sha256"] != original_record_hash(baseline[config][name]):
            raise ValueError(f"Retry baseline hash differs for {config}, {name}")
        retries[config][name] = row
    if len(retry_rows) != ended["retried"]:
        raise ValueError("The archive retry count does not match the finished scan summary")
    for config in CONFIGS:
        expected = ended["configurations"][config]["retries"]
        if (retries[config].keys() != {name for name, row in baseline[config].items() if affected(row)}
                or Counter(map(category, retries[config].values())) != expected):
            raise ValueError(f"Missing or inconsistent targeted retries for {config}")

    def pilot_runs(groups):
        return {config: summarize([rows[name] for name in sorted(measured & rows.keys())], config.rsplit("-", 1)[1])
                for config, rows in groups.items()}

    originals = pilot_runs(baseline)
    matched = {}
    for setting in SETTINGS:
        h, m = (set(originals[f"{setting}-{policy}"]["proved"]) for policy in ("heuristics", "combined"))
        matched[setting] = dict(proved_by_both=sorted(h & m), heuristics_only=sorted(h - m),
                                combined_only=sorted(m - h))
    return {
        "input_sha256": {label: sha256(path) for label, path in
                         (("original_manifest", original_path), ("revised_manifest", revised_path),
                          ("working_set", working_path), ("status_register", status_path))},
        "pilot_members": members,
        "pilot_originals": originals,
        "pilot_targeted_retries": pilot_runs(retries),
        "pilot_matched_policies": matched,
        "corpus_original_point_proofs": corpus_points,
        "archived_examples": summarize_examples(examples),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=STUDY / "pilot/summary.json")
    args = parser.parse_args()
    write_json(args.output, compare(STUDY / "completed", TRANSLATIONS, EXAMPLES))


if __name__ == "__main__":
    main()
