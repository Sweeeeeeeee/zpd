"""Run the stock Yuclid deduction backend on the 43 original-and-repair nonwins."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

from bench.latvia.failure_audit import audit
from bench.latvia.scan import accepted_cases, write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.measurement_cache import require_single_thread
from pipeline.solve import Budget, solve

DEFAULT = ROOT / "results/latvia-domains/yuclid-followup"
SOURCE = ROOT / "results/latvia-domains"
CONFIG = ROOT / "pipeline/configs/ddar_only.json"
RULES = ROOT / "ddar/configs/yuclid.json"
BUDGET = Budget(time_s=8, memory_mb=2048, load_s=15)


def load(path):
    return json.loads(path.read_text())


def inputs(*, include_solver_sources=True):
    original = SOURCE / "completed/original-inputs.json"
    revised = SOURCE / "completed/revised-inputs.json"
    frozen = load(original)["problems"]
    cases = accepted_cases()
    hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in cases.items()}
    if hashes != frozen or hashes != load(revised)["problems"]:
        raise ValueError("Current problem lines differ from the original or revised input manifest")
    audited, _ = audit()
    names = audited["problems_with_no_proof_in_original_or_merge_retry"]
    published = SOURCE / "failure-audit/failure-summary.json"
    if (names != sorted(set(names)) or len(names) != 43
            or load(published)["problems_with_no_proof_in_original_or_merge_retry"] != names):
        raise ValueError("The archived audit must select exactly 43 unique unproved cases")
    source_files = [original, revised, published, SOURCE / "completed/retries.jsonl"]
    source_files.extend(sorted((SOURCE / "completed").glob("*-*.jsonl")))
    if include_solver_sources:
        cfg = load(CONFIG)
        rule_cfg = load(RULES)
        if (cfg["search"]["max_depth"] != 0 or cfg["proposer_order"]
                or {key for key, tool in cfg["tools"].items() if tool["enabled"]} != {"ddar"}
                or cfg["tools"]["ddar"]["options"] != {"seed": 0, "config": str(RULES.relative_to(ROOT))}
                or rule_cfg["engine"] != "yuclid" or rule_cfg["enabled_rules"] != "default" or not rule_cfg["ar"]):
            raise ValueError("Expected stock Yuclid deduction with algebraic reasoning and no proposals")
        source_files.extend((CONFIG, RULES))
        source_files.extend(sorted((ROOT / "pipeline").glob("*.py")))
        source_files.extend(sorted((ROOT / "ddar").glob("*.py")))
    plan = {"backend": "Yuclid native executable with stock rules and algebraic reasoning",
            "seed": 0, "python_hash_seed": 0, "budget": asdict(BUDGET),
            "cases": {name: hashes[name] for name in names},
            "file_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in source_files}}
    return {name: cases[name] for name in names}, plan


def solver_file(path):
    return path.startswith(("pipeline/", "ddar/"))


def matches_archive_inputs(plan, reference):
    """Compare corpus and evidence hashes without depending on a live solver checkout."""
    if any(plan.get(key) != value for key, value in reference.items() if key != "file_sha256"):
        return False
    archived = {name: digest for name, digest in plan.get("file_sha256", {}).items() if not solver_file(name)}
    return archived == reference.get("file_sha256", {})


def require_solver_sources(plan, root=ROOT):
    for name, expected in plan.get("file_sha256", {}).items():
        if solver_file(name) and (not (root / name).is_file() or sha256(root / name) != expected):
            raise ValueError(f"Live solver source differs from the recorded profile: {name}")


def runtime():
    require_single_thread()
    cpus = sorted(os.sched_getaffinity(0))
    if len(cpus) != 1:
        raise ValueError("Pin this diagnostic to one logical CPU")
    binary = shutil.which("yuclid")
    if binary is None:
        raise ValueError("Put the installed Yuclid binary on PATH")
    subprocess.run([binary, "--help"], check=True, timeout=4, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"cpu_affinity": cpus, "python": platform.python_version(), "newclid": version("newclid"),
            "py_yuclid": version("py-yuclid"), "yuclid_binary_sha256": sha256(Path(binary).resolve())}


def record_path(output, name):
    return output / "records" / (name + ".json")


def summarize(output, plan):
    rows = []
    current = set((output / "records").rglob("*.json"))
    expected = {record_path(output, name) for name in plan["cases"]}
    if current - expected:
        raise ValueError("Unexpected records in the Yuclid archive")
    outcomes = Counter()
    for name, problem_hash in plan["cases"].items():
        path = record_path(output, name)
        if path not in current:
            continue
        row = load(path)
        result = row["result"]
        if (row["name"] != name or row["formalization_sha256"] != problem_hash
                or result["solved"] != bool(result["proof"]) or result["solved"] == bool(result["failure_reason"])
                or result["depth"] or result["aux"]
                or (result["solved"] and (result["tools_used"] != ["ddar"] or result["ddar_calls"] != 1))):
            raise ValueError(f"Inconsistent frozen input or terminal result for {name}")
        outcome = result["failure_reason"] or "proved"
        outcomes[outcome] += 1
        rows.append({"name": name, "outcome": outcome, "wall_time": result["wall_time"],
                     "load_time": result["load_time"], "record_sha256": sha256(path)})
    return {"measured": len(rows), "expected": len(expected), "complete": current == expected,
            "outcomes": dict(sorted(outcomes.items())), "rows": rows,
            "unmeasured": [n for n in plan["cases"] if record_path(output, n) not in current]}


def run(output, stop_at):
    cases, plan = inputs()
    plan["runtime"] = runtime()
    output.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest_path = output / "inputs.json"
        if manifest_path.exists() and load(manifest_path) != plan:
            raise ValueError("The saved diagnostic has different inputs or environment")
        write_json(manifest_path, plan)
        summarize(output, plan)
        for name, problem in cases.items():
            path = record_path(output, name)
            if path.exists():
                continue
            if stop_at and datetime.now(timezone.utc) >= stop_at:
                break
            result = asdict(solve(problem, CONFIG, BUDGET))
            write_json(path, {"name": name, "formalization_sha256": plan["cases"][name], "result": result})
            write_json(output / "summary.json", summarize(output, plan))
            print(name, result["failure_reason"] or "proved", f"wall={result['wall_time']:.3f}s", flush=True)
        write_json(output / "summary.json", summarize(output, plan))
    finally:
        os.close(fd)


def check(output, *, validate_replays=True):
    plan = load(output / "inputs.json")
    _, reference = inputs(include_solver_sources=False)
    if not matches_archive_inputs(plan, reference):
        raise ValueError("The stored diagnostic inputs do not match the current frozen archives")
    summary = summarize(output, plan)
    if summary != load(output / "summary.json"):
        raise ValueError("The stored summary differs from the raw terminal records")
    if validate_replays and (output / "replays.json").is_file():
        check_replays(output, summary)
    return summary


def check_replays(output, summary):
    selected = [row for row in summary["rows"] if row["outcome"] == "proved"][:2]
    replays = load(output / "replays.json")
    if not isinstance(replays, list) or len(replays) != len(selected):
        raise ValueError("Replay coverage differs from the first two winning IDs")
    for row, replay in zip(selected, replays, strict=True):
        name = row["name"]
        previous = load(record_path(output, name))["result"]
        result = replay["result"]
        if (replay["name"] != name or replay["source_record_sha256"] != row["record_sha256"]
                or replay["same_transcript"] is not True or not result["solved"]
                or result["proof"] != previous["proof"] or result["failure_reason"]
                or result["depth"] or result["aux"]
                or result["tools_used"] != ["ddar"] or result["ddar_calls"] != 1):
            raise ValueError(f"Yuclid replay did not reproduce the recorded deduction for {name}")


def replay_two(output):
    summary = check(output, validate_replays=False)
    if not summary["complete"]:
        raise ValueError("Complete the planned cohort before selecting the first two proof replays")
    cases, _ = inputs()
    plan = load(output / "inputs.json")
    require_solver_sources(plan)
    if runtime() != plan["runtime"]:
        raise ValueError("Replay requires the same binary, software and CPU allocation")
    selected = [row for row in summary["rows"] if row["outcome"] == "proved"][:2]
    replays = []
    for row in selected:
        name = row["name"]
        previous = load(record_path(output, name))["result"]
        result = asdict(solve(cases[name], CONFIG, BUDGET))
        match = result["solved"] and result["proof"] == previous["proof"]
        replays.append({"name": name, "source_record_sha256": row["record_sha256"],
                        "same_transcript": match, "result": result})
        print(name, "exact transcript match" if match else "replay differed", flush=True)
    write_json(output / "replays.json", replays)
    check_replays(output, summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--stop-at")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--replay-two", action="store_true")
    args = parser.parse_args()
    if args.check:
        result = check(args.output.resolve())
        print(f"Verified {result['measured']}/{result['expected']} Yuclid cells")
    elif args.replay_two:
        replay_two(args.output.resolve())
    else:
        stop_at = datetime.fromisoformat(args.stop_at) if args.stop_at else None
        if stop_at and stop_at.tzinfo is None:
            parser.error("Use an ISO-8601 stop time with a UTC offset")
        run(args.output.resolve(), stop_at)
