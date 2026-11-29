"""Repeat two observed proposer failures with a single budget intervention per model."""
import argparse
from datetime import datetime, timezone
import fcntl
from hashlib import sha256 as sha256_bytes
from importlib.metadata import version
import json
import os
import platform
from pathlib import Path
import tempfile
import time

from bench import compare_external as external
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256

DEFAULT = external.ROOT / "results/compare-external/budget-controls"
TRACE = DEFAULT.parent / "nov29/circle-traces.json"
CHANGES = {"smollm2_360m": ("memory_mb", 4096), "qwen3_0_6b_base": ("time_s", 180)}


def prepare():
    archived = json.loads(TRACE.read_text())
    texts = external.read_problems(external.DATASET)
    text = texts[external.JGEX_NAME]
    if sha256_bytes(text.encode()).hexdigest() != archived["problem_sha256"]:
        raise ValueError("Changed formalization")
    policies = {}
    order = [("ddar", "control", 1)]
    for name in ("ddar", *CHANGES):
        path = external.ROOT / "pipeline/configs/compare" / external.JGEX_DOMAIN / f"{name}.json"
        if sha256(path) != archived["policy_config_sha256"][name]:
            raise ValueError("Changed policy file")
        cfg = json.loads(path.read_text())
        policies[name] = {"control": cfg}
        if name in CHANGES:
            k, v = CHANGES[name]
            policies[name]["raised"] = {**cfg, "budget": {**cfg["budget"], k: v}}
            order.extend((name, arm, repeat) for arm, repeat in
                         (("control", 1), ("raised", 1), ("raised", 2), ("control", 2)))
    files = external.fingerprints(list(CHANGES))
    if any(archived["files_sha256"].get(k) != h for k, h in files.items()):
        raise ValueError("Assets differ from the original matched trace")
    versions = {package: version(package) for package in external.PACKAGES}
    recorded_python = json.loads((TRACE.parent / "inventory.json").read_text())["python"]
    if (versions != archived["packages"] or external.cpu_name() != archived["cpu"]
            or platform.python_version() != recorded_python):
        raise ValueError("Different runtime from the previous external trace")
    return dict(protocol_sha256=sha256(DEFAULT / "protocol.md"), source_trace_sha256=sha256(TRACE),
                problem=text, name=external.JGEX_NAME, domain=external.JGEX_DOMAIN, configurations=policies,
                order=[list(item) for item in order], files_sha256=files, packages=versions, cpu=archived["cpu"],
                python=recorded_python, cpu_affinity=[2], nice=8, reserve_mib=external.RESERVE_MIB)


def study(out, check, until):
    manifest = prepare()
    plan_path = out / "plan.json"
    if not check and not plan_path.exists():
        if any(out.glob("run-*.json")):
            raise ValueError("The plan for existing measurements is missing")
        write_json(plan_path, manifest)
    if json.loads(plan_path.read_text()) != manifest:
        raise ValueError("Changed study plan")
    if not check and (list(os.sched_getaffinity(0)) != manifest["cpu_affinity"] or os.nice(0) != manifest["nice"]
                      or os.getenv("PYTHONHASHSEED") != "0"
                      or any(os.getenv(k) != "1" for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"))):
        raise ValueError("Use CPU 2, niceness 8, hash seed zero, and one library thread")
    results = []
    for name, arm, repeat in manifest["order"]:
        cfg = manifest["configurations"][name][arm]
        path = out / f"run-{name}-{arm}-{repeat}.json"
        identity = dict(plan_sha256=sha256(plan_path), model=name, arm=arm, repeat=repeat)
        if not check and not path.exists():
            while external.available_memory_mib() < cfg["budget"]["memory_mb"] + external.RESERVE_MIB:
                if until and datetime.now(timezone.utc) >= until:
                    raise TimeoutError("Launch cutoff reached")
                time.sleep(15)
            if until and datetime.now(timezone.utc) >= until:
                raise TimeoutError("Launch cutoff reached")
            with tempfile.TemporaryDirectory() as scratch:
                config = Path(scratch) / "config.json"
                write_json(config, cfg)
                result = external.jgex_run(manifest["problem"], name, config, observed=True)
            write_json(path, {**identity, "result": result})
        row = json.loads(path.read_text())
        r = row["result"]
        if (any(row[k] != v for k, v in identity.items()) or r["status"] != "measured"
                or r["solved"] != bool(r["proof"]) or r["solved"] == bool(r["failure_reason"])):
            raise ValueError(f"Invalid record {path.name}")
        results.append(dict(**identity, record_sha256=sha256(path), outcome=r["failure_reason"] or "proved",
                            events=r.get("events", []), tool_calls=r["tool_calls"], ddar_calls=r["ddar_calls"]))
        if not check:
            print(path.name, results[-1]["outcome"], flush=True)
    if len(list(out.glob("run-*.json"))) != len(results):
        raise ValueError("Unexpected raw records")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.until and args.until.utcoffset() is None:
        parser.error("--until requires a UTC offset")
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = study(args.output, args.check, args.until)
        target = args.output / "summary.json"
        if args.check:
            if json.loads(target.read_text()) != rows:
                raise ValueError("Summary differs from the measurements")
            print("Verified the control and all eight matched policy runs")
        else:
            write_json(target, rows)
