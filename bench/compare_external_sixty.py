"""Extend the external model benchmark, resuming each fingerprinted local measurement."""

import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import time

from bench.compare_external import available_memory_mib
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256

sys.path.insert(0, str(ROOT / "kaggle"))
from zpd_accel import comparison

OUTPUT = ROOT / "results/compare-external/jgex-sixty"
PRIOR = OUTPUT.parent / "jgex-four"
LIGHT = ROOT / "results/compare-full/inputs.json"
MODELS = (
    "smollm2_135m",
    "smollm2_360m",
    "qwen3_0_6b_base",
    "qwen25_1_5b",
    "genesisgeo",
    "ag1",
)
DOMAINS = ("circles", "full", "no_similarity")
CPUS = (4, 6, 8, 10)


def load(p):
    return json.loads(p.read_text())


def inputs():
    args = SimpleNamespace(
        domains=DOMAINS,
        models=MODELS,
        device="cpu",
        hf_dtype=None,
        memory_mib=None,
        load_seconds=120,
        search_seconds=60,
    )
    configs, files, status, errors, runtime = comparison.plan(args)
    if errors:
        raise ValueError(errors)
    hashes = comparison.fingerprints(files)
    names = load(LIGHT)["case_order"]
    texts = comparison.read_problems(comparison.DATASET)
    prior_ids = (PRIOR / "problems.txt").read_text().splitlines()
    prior = {}
    for domain in DOMAINS:
        d = load(PRIOR / f"{domain}.json")
        i = d["inputs"]
        if (
            set(i["problem_ids"]) != set(prior_ids)
            or set(prior_ids) - set(names)
            or i["domain"] != domain
            or i["configs"] != configs[domain]
            or i["file_sha256"] != hashes
            or i["policies"] != status[domain]
            or i["runtime"] != runtime
            or comparison.summarize(d["measurements"], i["problem_ids"], i["configs"])
            != d["summary"]
        ):
            raise ValueError("Four-case reference differs from current CPU experiment")
        for r in d["measurements"]:
            prior[(domain, r["policy"], r["name"])] = r
    if len(prior) != 84 or len(set(names)) != 60:
        raise ValueError("Unexpected historical cohorts")
    return (
        dict(
            names=names,
            configs=configs,
            files_sha256=hashes,
            runtime=runtime,
            cpu_pool=CPUS,
            nice=8,
            minimum_host_reserve_mib=1024,
            nominal_pool_mib=7000,
            source_reports={d: sha256(PRIOR / f"{d}.json") for d in DOMAINS},
            light_plan_sha256=sha256(LIGHT),
            protocol_sha256=sha256(OUTPUT / "protocol.md"),
        ),
        texts,
        prior,
    )


def measure(cpu, problem, cfg):
    os.sched_setaffinity(0, [cpu])
    return asdict(comparison.solve(problem, cfg))


def schedule(keys, out, plan, texts, rows, signature, until):
    pending = [k for k in keys if k not in rows]
    active = {}
    idle = set(CPUS)
    with ProcessPoolExecutor(max_workers=len(CPUS)) as pool:
        while pending or active:
            while pending and idle and datetime.now(timezone.utc) < until:
                d, q, n = pending[0]
                cfg = plan["configs"][d][q]
                reserve = 512 if q == "ddar" else cfg["budget"]["memory_mb"]
                if (
                    sum(v[2] for v in active.values()) + reserve
                    > plan["nominal_pool_mib"]
                    or available_memory_mib()
                    < reserve + plan["minimum_host_reserve_mib"]
                ):
                    break
                key = pending.pop(0)
                cpu = min(idle)
                idle.remove(cpu)
                active[pool.submit(measure, cpu, texts[n], cfg)] = (key, cpu, reserve)
            if not active:
                if datetime.now(timezone.utc) >= until:
                    break
                time.sleep(2)
                continue
            finished, _ = wait(active, timeout=2, return_when=FIRST_COMPLETED)
            for f in finished:
                (d, q, n), cpu, _ = active.pop(f)
                row = dict(**f.result(), policy=q, name=n)
                path = out / "records" / d / q / (n + ".json")
                write_json(
                    path, dict(inputs_sha256=signature, cpu=cpu, domain=d, result=row)
                )
                rows[(d, q, n)] = row
                idle.add(cpu)
                print(d, q, n, row["failure_reason"] or "proved", flush=True)


def study(out, until):
    comparison.require_single_thread()
    plan, texts, rows = inputs()
    path = out / "inputs.json"
    if not path.exists():
        if not until or (out / "records").exists():
            raise ValueError("Missing input manifest")
        write_json(path, plan)
    if load(path) != json.loads(json.dumps(plan)):
        raise ValueError("Changed protocol or inputs")
    signature = sha256(path)
    for f in (out / "records").rglob("*.json"):
        raw = load(f)
        r = raw["result"]
        k = (raw["domain"], r["policy"], r["name"])
        if (
            k in rows
            or raw["inputs_sha256"] != signature
            or raw["cpu"] not in CPUS
            or f != out / "records" / k[0] / k[1] / (k[2] + ".json")
        ):
            raise ValueError(f"Invalid record {f}")
        rows[k] = r
    controls = [(d, "ddar", n) for n in plan["names"] for d in DOMAINS]
    if until:
        affinity = os.sched_getaffinity(0)
        priority = os.getpriority(os.PRIO_PROCESS, 0)
        if priority < plan["nice"]:
            os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
            priority = os.getpriority(os.PRIO_PROCESS, 0)
        if not set(CPUS) <= affinity or priority != plan["nice"]:
            raise ValueError(f"Expected CPUs {CPUS} and nice 8, got {sorted(affinity)} and nice {priority}")
        schedule(controls, out, plan, texts, rows, signature, until)
    eligible = [
        (d, q, n)
        for n in plan["names"]
        for q in MODELS
        for d in DOMAINS
        if (d, "ddar", n) in rows and not rows[(d, "ddar", n)]["solved"]
    ]
    if until:
        schedule(eligible, out, plan, texts, rows, signature, until)
    if set(rows) - set(controls) - set(eligible):
        raise ValueError("Unexpected or ineligible cells")
    if any(
        r["solved"] != bool(r["proof"]) or r["solved"] == bool(r["failure_reason"])
        for r in rows.values()
    ):
        raise ValueError("Outcome disagrees with returned proof")
    detail = {}
    for q in ("ddar", *MODELS):
        sample = [r for (_, p, _), r in rows.items() if p == q]
        detail[q] = dict(
            measured=len(sample),
            outcomes=dict(Counter(r["failure_reason"] or "proved" for r in sample)),
            after_construction=sum(bool(r["solved"] and r["aux"]) for r in sample),
        )
    result = dict(
        inputs_sha256=signature,
        controls_measured=detail["ddar"]["measured"],
        controls_planned=180,
        eligible_proposer_cells_known=len(eligible),
        proposer_measured=len(rows) - detail["ddar"]["measured"],
        reused=84,
        total_measured=len(rows),
        policies=detail,
    )
    summary = out / "summary.json"
    if until:
        write_json(summary, result)
    elif load(summary) != result:
        raise ValueError("Published summary does not reproduce")
    print(result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.until and args.until.utcoffset() is None:
        parser.error("Supply the UTC offset")
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        study(args.output, args.until)
