"""Restore subsets of cited similarity rules and repeat the matched deductions."""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
import fcntl
from itertools import combinations
import json
import os
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

from bench.latvia.paired_ar import records
from bench.latvia.restricted_budget import digest
from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.solve import solve

ARCHIVE = ROOT / "results/latvia-domains/completed"
RESULTS = ROOT / "results/latvia-domains/rule-addback"
FULL = "full-deduction"
REDUCED = "no_similarity-deduction"
SATURATED = "DDAR saturated and no proposer tools are enabled"
THREADS = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}


def read_json(path):
    return json.loads(path.read_text())


def source_plan(archive=ARCHIVE):
    full_path = archive / (FULL + ".jsonl")
    reduced_path = archive / (REDUCED + ".jsonl")
    full = records(full_path, FULL)
    reduced = records(reduced_path, REDUCED)
    original_path = archive / "original-inputs.json"
    revised_path = archive / "revised-inputs.json"
    original = read_json(original_path)
    revised = read_json(revised_path)
    if full.keys() != reduced.keys() or full.keys() != original["problems"].keys():
        raise ValueError("Full and reduced deduction must cover the archived problem IDs")
    if any(revised.get(key) != value for key, value in original.items() if key != "solver_sources"):
        raise ValueError("Original and revised manifests differ outside the solver source hashes")

    frozen_path = ROOT / "results/latvia-domain-plan.json"
    frozen = read_json(frozen_path)
    if sha256(frozen_path) != original["configuration_manifest_sha256"]:
        raise ValueError("The current frozen configuration manifest differs from the original study")
    rule_paths = {FULL: "ddar/configs/domains/full.json", REDUCED: "ddar/configs/domains/no_similarity.json"}
    if any(sha256(ROOT / path) != frozen["sources"][path] for path in rule_paths.values()):
        raise ValueError("The full or no-similarity rule source differs from the archived manifest")
    rules = {label: read_json(ROOT / path) for label, path in rule_paths.items()}
    full_ids, reduced_ids = (set(rules[label]["enabled_rules"]) for label in (FULL, REDUCED))
    if (len(full_ids) != 70 or len(reduced_ids) != 59 or not reduced_ids < full_ids
            or any(c["engine"] != "python" or c["ar"] is not True for c in rules.values())):
        raise ValueError("Expected the frozen Python full and no-similarity rules with AR enabled")
    removed = full_ids - reduced_ids
    variants = {REDUCED: rules[REDUCED], FULL: rules[FULL]}
    cases = []
    for name in sorted(full):
        if not full[name]["solved"] or reduced[name]["failure_reason"] != SATURATED:
            continue
        cited = sorted(removed & full[name]["rules_in_proof"].keys())
        via = [REDUCED]
        for size in range(1, len(cited) + 1):
            for subset in combinations(cited, size):
                label = "restore-" + "-".join(subset)
                restored = reduced_ids.union(subset)
                variants[label] = {**rules[REDUCED], "enabled_rules": [
                    rule for rule in rules[FULL]["enabled_rules"] if rule in restored
                ]}
                via.append(label)
        via.append(FULL)
        cases.append({"name": name, "formalization_sha256": original["problems"][name],
                      "original_full_row_sha256": digest(full[name]),
                      "original_reduced_row_sha256": digest(reduced[name]),
                      "cited_removed_rules": cited, "variants": via})
    if not cases:
        raise ValueError("The archive yielded no full-rule wins with saturated reduced deduction")

    plan = {
        "archive_sha256": {p.name: sha256(p) for p in (original_path, revised_path, full_path, reduced_path)},
        "selection": "Original full deduction proved and reduced deduction saturated",
        "removed_rules": sorted(removed),
        "cases": cases,
        "variants": {
            label: {"rule_count": len(cfg["enabled_rules"]),
                    "restored_rules": sorted(set(cfg["enabled_rules"]) - reduced_ids),
                    "rule_config_sha256": digest(cfg)}
            for label, cfg in variants.items()
        },
    }
    return plan, variants


def describe_outcome(row):
    if row["solved"]:
        return "proved"
    if row["failure_reason"] == SATURATED:
        return "saturated"
    return row["failure_reason"]


def cell_path(output, case, label):
    return output / "records" / label / f"{case['name']}.json"


def summarize(output, plan):
    rows = []
    attempts = Counter()
    planned_paths = set()
    for case in plan["cases"]:
        for label in case["variants"]:
            path = cell_path(output, case, label)
            planned_paths.add(path)
            if not path.exists():
                continue
            row = read_json(path)
            expected = (case["name"], label, case["formalization_sha256"],
                        plan["variants"][label]["rule_config_sha256"])
            got = (row["name"], row["config"], row["formalization_sha256"], row["rule_config_sha256"])
            if got != expected:
                raise ValueError(f"Stored record differs from the experiment plan: {path}")
            result = row["result"]
            if (result["solved"] != bool(result["proof"]) or result["solved"] == bool(result["failure_reason"])
                    or result["depth"] != 0 or result["aux"]):
                raise ValueError(f"Inconsistent deduction result: {path}")
            enabled = set(plan["variants"][label]["restored_rules"])
            cited = sorted(set(plan["removed_rules"]) & result["rules_in_proof"].keys())
            if set(cited) - enabled:
                raise ValueError(f"Proof cites a disabled rule: {path}")
            outcome = describe_outcome(result)
            attempts[outcome] += 1
            rows.append({"name": case["name"], "config": label, "outcome": outcome,
                         "cited_restored_rules": cited, "wall_time": result["wall_time"],
                         "load_time": result["load_time"], "cpu_time": result["cpu_time"],
                         "peak_memory_mb": result["peak_memory_mb"], "record_sha256": sha256(path)})
    if set((output / "records").rglob("*.json")) - planned_paths:
        raise ValueError("An unplanned experiment record is present")
    expected = len(planned_paths)
    return {"attempts": len(rows), "expected": expected, "complete": len(rows) == expected,
            "outcomes": dict(sorted(attempts.items())), "rows": rows}


def run(output):
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1 or any(os.environ.get(k) != v for k, v in THREADS.items()):
        raise ValueError("Pin one logical CPU and set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1")
    plan, rules = source_plan()
    with TemporaryDirectory() as directory:
        work = Path(directory)
        problems, _ = prepare(work)
        if read_json(work / "inputs.json") != read_json(ARCHIVE / "revised-inputs.json"):
            raise ValueError("Use the solver sources and environment fingerprinted in the revised scan")
        full_cfg = read_json(work / "configs" / (FULL + ".json"))
        reduced_cfg = read_json(work / "configs" / (REDUCED + ".json"))
        compare = deepcopy(full_cfg)
        compare["tools"]["ddar"]["options"]["config"] = reduced_cfg["tools"]["ddar"]["options"]["config"]
        if compare != reduced_cfg:
            raise ValueError("Full and reduced controls differ outside their rule-config paths")
        plan["pipeline_config_sha256"] = sha256(work / "configs" / (REDUCED + ".json"))
        plan["settings"] = {"cpu_affinity": affinity, "machine": platform.machine(),
                            "cpu_model": cpu_model(), "threads": THREADS, "hash_seed": 0,
                            "diagram_seed": reduced_cfg["tools"]["ddar"]["options"]["seed"],
                            "search_max_depth": reduced_cfg["search"]["max_depth"], **reduced_cfg["budget"]}
        plan_path = output / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Stored plan or execution settings differ. Choose a new output directory.")
        write_json(plan_path, plan)
        summarize(output, plan)
        for label, rule_cfg in rules.items():
            write_json(work / "rules" / f"{label}.json", rule_cfg)
        for case in plan["cases"]:
            name = case["name"]
            for label in case["variants"]:
                dst = cell_path(output, case, label)
                if dst.exists():
                    continue
                cfg = deepcopy(reduced_cfg)
                cfg["tools"]["ddar"]["options"]["config"] = str(work / "rules" / f"{label}.json")
                result = asdict(solve(problems[name], cfg))
                write_json(dst, {"name": name, "config": label,
                                 "formalization_sha256": case["formalization_sha256"],
                                 "rule_config_sha256": plan["variants"][label]["rule_config_sha256"],
                                 "result": result})
                print(f"{name}  {label}  {describe_outcome(result)}", flush=True)
            write_json(output / "summary.json", summarize(output, plan))


def cpu_model():
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.partition(":")[2].strip()
    return platform.processor()


def check(output):
    plan = read_json(output / "plan.json")
    expected, _ = source_plan()
    if any(plan.get(key) != value for key, value in expected.items()):
        raise ValueError("Stored plan differs from the archive-derived experiment")
    frozen = read_json(ROOT / "results/latvia-domain-plan.json")
    if plan["pipeline_config_sha256"] != frozen["configs"][REDUCED + ".json"]:
        raise ValueError("Stored plan does not use the frozen deduction config")
    settings = plan["settings"]
    budget = {"time_s": 60, "memory_mb": 2048, "cpu_s": 0}
    if ({k: settings.get(k) for k in budget} != budget or settings["threads"] != THREADS
            or len(settings["cpu_affinity"]) != 1 or settings["hash_seed"] != 0
            or settings["diagram_seed"] != 0 or settings["search_max_depth"] != 0):
        raise ValueError("Stored run settings differ from the experiment protocol")
    summary = summarize(output, plan)
    if not summary["complete"] or summary != read_json(output / "summary.json"):
        raise ValueError("Results are incomplete or differ from the recorded summary")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=RESULTS)
    parser.add_argument("--check", action="store_true", help="Verify existing records without running the solver")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.check:
        summary = check(output)
        print(f"Verified {summary['attempts']} rule-restoration cells")
        return
    output.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(output)
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
