"""Run the two exact Yuclid control inputs with a fingerprinted Python DDAR engine."""

import argparse
import hashlib
import json
import os
import platform
import sys
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOMAIN = REPO / "results/latvia-domains"
NATIVE = DOMAIN / "yuclid-saturation-control"
ARCHIVE = DOMAIN / "completed"
OUTPUT = DOMAIN / "python-midpoint-control"
PROFILE = REPO / "results/latvia-domain-plan.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def prepare():
    native = read(NATIVE / "plan.json")
    inputs = {arm: read(NATIVE / f"{arm}.json")["problem"] for arm in native["order"]}
    setup, goal = inputs["unaugmented"].split(" ? ")
    if inputs["midpoint_ac"] != f"{setup}; {native['intervention']} ? {goal}":
        raise ValueError("The second input does not add just the predefined midpoint")
    input_hashes = {arm: sha(text.encode()) for arm, text in inputs.items()}
    original = read(ARCHIVE / "original-inputs.json")
    if (input_hashes != native["problem_sha256"]
            or input_hashes["unaugmented"] != original["problems"][native["name"]]
            or original["configuration_manifest_sha256"] != digest(PROFILE)):
        raise ValueError("Unexpected frozen formalization or configuration")
    if digest(REPO / native["source_statement"]) != native["source_statement_sha256"]:
        raise ValueError("The official statement transcription has changed")
    profile = read(PROFILE)
    payload = {
        "name": native["name"], "engine": "python", "configuration": "full-deduction", "algebraic_reasoning": True,
        "native_plan_sha256": digest(NATIVE / "plan.json"),
        "native_record_sha256": {arm: digest(NATIVE / f"{arm}.json") for arm in inputs},
        "source_statement": native["source_statement"], "source_statement_sha256": native["source_statement_sha256"],
        "historical_configuration_manifest_sha256": digest(PROFILE),
        "configuration_sha256": profile["configs"]["full-deduction.json"],
        "rule_source_sha256": profile["sources"]["ddar/configs/domains/full.json"],
        "budget": {"time_s": 60, "memory_mb": 2048, "cpu_s": 0},
        "seed": 0, "python_hash_seed": 0, "cpu_affinity": [9], "nice": 10, "threads": 1,
        "order": native["order"], "problem_sha256": input_hashes, "problems": inputs,
        "source_manifests_sha256": {tag: digest(ARCHIVE / f"{tag}-inputs.json") for tag in ("revised", "original")},
    }
    plan = OUTPUT / "plan.json"
    if plan.exists():
        if read(plan) != payload:
            raise ValueError("The established plan differs from the requested experiment")
    else:
        write(plan, payload)
    return payload


def frozen_solver(checkout, role, plan):
    archive = read(ARCHIVE / f"{role}-inputs.json")
    packages = {name: version(name) for name in archive["packages"]}
    source_hashes = {relative: digest(checkout / relative) for relative in archive["solver_sources"]}
    if (source_hashes != archive["solver_sources"] or packages != archive["packages"]
            or platform.python_version() != archive["python"]
            or archive["configuration_manifest_sha256"] != plan["historical_configuration_manifest_sha256"]):
        raise ValueError(f"Checkout or interpreter does not match the {role} frozen solver manifest")
    if (sorted(os.sched_getaffinity(0)) != plan["cpu_affinity"] or os.nice(0) != plan["nice"]
            or os.getenv("PYTHONHASHSEED") != str(plan["python_hash_seed"])
            or any(os.getenv(key) != "1" for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"))):
        raise ValueError("Use the CPU affinity, niceness and thread settings recorded in the plan")

    config = read(checkout / "pipeline/configs/domains/full.json")
    config.pop("_comment", None)
    config["strict_tools"] = True
    config["tools"]["heuristics"]["enabled"] = False
    config["proposer_order"] = []
    config["search"]["max_depth"] = 0
    rules = checkout / config["tools"]["ddar"]["options"]["config"]
    if (sha((json.dumps(config, indent=2) + "\n").encode()) != plan["configuration_sha256"]
            or digest(rules) != plan["rule_source_sha256"] or config["budget"] != plan["budget"]
            or config["tools"]["ddar"]["options"]["seed"] != plan["seed"]
            or not read(rules)["ar"]):
        raise ValueError("The configured run does not match the frozen rule, seed or budget plan")

    sys.path.insert(0, str(checkout))
    os.environ["PYTHONPATH"] = str(checkout)
    from pipeline import solve

    if Path(solve.__file__).resolve() != checkout / "pipeline/solve.py":
        raise ValueError("Python loaded a different solver checkout")
    return config, solve.solve


def run(checkout, role):
    plan = prepare()
    config, run_solver = frozen_solver(checkout, role, plan)
    for arm in plan["order"]:
        output = OUTPUT / role / (arm + ".json")
        signature = {"version": role, "condition": arm, "plan_sha256": digest(OUTPUT / "plan.json"),
                     "source_manifest_sha256": plan["source_manifests_sha256"][role],
                     "configuration_sha256": plan["configuration_sha256"],
                     "formalization_sha256": plan["problem_sha256"][arm]}
        if output.exists():
            previous = read(output)
            if any(previous.get(k) != v for k, v in signature.items()):
                raise ValueError(f"Stale result at {output.name}")
            continue
        result = run_solver(plan["problems"][arm], config)
        if result.solved != bool(result.proof):
            raise ValueError("Solver reported a proof status inconsistent with its transcript")
        write(output, {**signature, "result": asdict(result)})
        print(role, arm, result.failure_reason or "proved", flush=True)


def verify():
    if not (OUTPUT / "plan.json").is_file():
        raise ValueError("The paired experiment has not been prepared")
    plan = prepare()
    plan_sha = digest(OUTPUT / "plan.json")
    archive_path = ARCHIVE / "full-deduction.jsonl"
    historical = [line for line in archive_path.read_bytes().splitlines(keepends=True)
                  if json.loads(line)["name"] == plan["name"]]
    if len(historical) != 1:
        raise ValueError("Expected one matching original full-deduction record")
    historical_result = json.loads(historical[0])
    if historical_result["config"] != plan["configuration"]:
        raise ValueError("The original archive record uses a different configuration")
    recorded = {}
    for role in ("revised", "original"):
        rows = []
        for arm in plan["order"]:
            path = OUTPUT / role / (arm + ".json")
            if not path.is_file():
                continue
            row = read(path)
            if (row["version"], row["condition"], row["plan_sha256"], row["source_manifest_sha256"],
                    row["configuration_sha256"], row["formalization_sha256"]) != (
                    role, arm, plan_sha, plan["source_manifests_sha256"][role],
                    plan["configuration_sha256"], plan["problem_sha256"][arm]):
                raise ValueError(f"Unexpected provenance for {role} {arm}")
            result = row["result"]
            if (result["solved"] != bool(result["proof"]) or result["solved"] == bool(result["failure_reason"])
                    or result["aux"] or result["depth"] != 0):
                raise ValueError(f"Inconsistent deduction outcome for {role} {arm}")
            rows.append({"condition": arm, "record_sha256": digest(path), "proved": result["solved"],
                         "failure_reason": result["failure_reason"], "wall_time": result["wall_time"],
                         "peak_memory_mb": result["peak_memory_mb"]})
        recorded[role] = {"complete": [r["condition"] for r in rows] == plan["order"], "records": rows}
    if not recorded["revised"]["complete"]:
        raise ValueError("The reviewed solver pair is incomplete")
    original_control = OUTPUT / "original/unaugmented.json"
    matches_archive = None
    if original_control.is_file():
        control_result = read(original_control)["result"]
        matches_archive = all(control_result[field] == historical_result[field]
                              for field in ("solved", "failure_reason", "rules_fired"))
    write(OUTPUT / "summary.json", {
        "name": plan["name"], "plan_sha256": plan_sha,
        "previous_original_record": {"archive_sha256": digest(archive_path), "record_line_sha256": sha(historical[0]),
                                     "proved": historical_result["solved"],
                                     "failure_reason": historical_result["failure_reason"],
                                     "wall_time": historical_result["wall_time"]},
        "original_control_matches_archived_outcome_and_rule_counts": matches_archive,
        "paired_replays": recorded,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("revised", "original", "verify"))
    parser.add_argument("checkout", type=Path, nargs="?")
    args = parser.parse_args()
    if args.role == "verify":
        verify()
    elif args.checkout is not None:
        run(args.checkout.resolve(), args.role)
    else:
        parser.error("Running a pair requires the corresponding solver checkout")
