"""Run the four archived light proposer configurations on a stratified subset of the JGEX study."""
import argparse
import hashlib
import json
import os
import platform
from collections import Counter
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from statistics import median

from bench.dataset import read_problems
from bench.measurement_cache import measurements, require_single_thread
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.solve import solve

DATASET = ROOT / "bench/compare_problems.txt"
FAILURES = ROOT / "results/jgex_ag_231/ddar_unsolved.txt"
POLICIES = ("heuristics", "mini", "mini_long", "mid")
DOMAINS = ("full", "circles", "no_similarity")
SALT = "zpd-20261125-light-comparison/"


def select(dataset, failed):
    if len(dataset) != 60 or len(failed) != 26 or not failed <= dataset.keys():
        raise ValueError("Expected the archived 60-case comparison with 26 Yuclid baseline failures")
    sample = {}
    for label, names in (("archived_unproved", failed), ("archived_proved", dataset.keys() - failed)):
        for name in sorted(names, key=lambda n: hashlib.sha256((SALT + n).encode()).digest())[:2]:
            sample[name] = label
    return sample


def inputs(domain):
    paths = {policy: ROOT / f"pipeline/configs/compare/{domain}/{policy}.json"
             for policy in ("ddar", *POLICIES)}
    files = [DATASET, FAILURES, *paths.values(), ROOT / f"ddar/configs/domains/{domain}.json"]
    files.extend(ROOT / f"geo-lm/runs/{model}/best.pt" for model in ("mini", "mini_long", "mid"))
    for folder in ("pipeline", "ddar", "geo-lm/geo_lm"):
        files.extend(sorted((ROOT / folder).rglob("*.py")))
    return paths, {str(path.relative_to(ROOT)): sha256(path) for path in files}


def run(domain, output):
    require_single_thread()
    dataset = read_problems(DATASET)
    selected = select(dataset, set(FAILURES.read_text().splitlines()))
    paths, hashes = inputs(domain)
    report = {"domain": domain, "sample_salt": SALT, "sample": selected,
              "python": platform.python_version(),
              "packages": {key: version(key) for key in ("newclid", "torch", "numpy", "sympy", "pydantic")},
              "cpu_affinity": sorted(os.sched_getaffinity(0)), "file_sha256": hashes, "measurements": []}
    with measurements(output, {k: v for k, v in report.items() if k != "measurements"}) as get:
        for i, name in enumerate(selected):
            # Rotate proposer order across cases to distribute possible order effects.
            order = POLICIES[i:] + POLICIES[:i]
            for policy in ("ddar", *order):
                result = get(name, policy, lambda: asdict(solve(dataset[name], paths[policy])))
                report["measurements"].append(dict(name=name, policy=policy, **result))
                print(domain, name, policy, result["failure_reason"] or "proved", flush=True)
                if policy == "ddar" and result["solved"]:
                    break
        write_json(output, report)


def summarize(folder):
    selected = select(read_problems(DATASET), set(FAILURES.read_text().splitlines()))
    lines = [
        "# Light proposers on a matched JGEX subset",
        "",
        "Four of the 60 JGEX entries were selected before running the comparison. "
        "From each historical Yuclid stratum (26 unproved and 34 proved), the sample takes the two "
        "lowest SHA-256 digests of the salt in the report followed by the problem ID. "
        "The same four problems enter all three Python DD-AR domains.",
        "",
        "Each domain first ran deduction. It then ran each of the four light policies on every "
        "case unproved by that contemporaneous baseline. A successful proposer-policy run can "
        "finish during its initial deduction. The added-construction column counts only proofs at depth one.",
        "",
        "| Domain | Policy | Measured / eligible | Proofs | With a construction | Timeouts | Other unproved | Median wall s |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    all_rows = []
    for domain in DOMAINS:
        path = folder / (domain + ".json")
        data = json.loads(path.read_text())
        if (data["domain"] != domain or data["sample"] != selected or data["sample_salt"] != SALT
                or data["file_sha256"] != inputs(domain)[1]):
            raise ValueError(f"Inputs for {domain} differ from the planned comparison")
        rows = data["measurements"]
        by_cell = {(r["policy"], r["name"]): r for r in rows}
        baseline = {name for policy, name in by_cell if policy == "ddar"}
        if baseline != set(selected) or len(by_cell) != len(rows):
            raise ValueError(f"Missing or duplicate baseline or policy record in {path}")
        failures = {name for name in baseline if not by_cell["ddar", name]["solved"]}
        expected = {("ddar", n) for n in baseline} | {(p, n) for p in POLICIES for n in failures}
        if expected != by_cell.keys():
            raise ValueError(f"Measured policies do not cover the baseline failures in {path}")
        for r in rows:
            if (r["solved"] != bool(r["proof"]) or r["solved"] == bool(r["failure_reason"])
                    or (r["solved"] and len(r["aux"]) != r["depth"])):
                raise ValueError(f"Inconsistent solver outcome in {path}")
        for policy in ("ddar", *POLICIES):
            batch = [r for r in rows if r["policy"] == policy]
            wins = sum(r["solved"] for r in batch)
            timeouts = sum((r["failure_reason"] or "").startswith("time limit") for r in batch)
            successes_with_helper = sum(r["solved"] and r["depth"] > 0 for r in batch)
            eligible = len(selected) if policy == "ddar" else len(failures)
            wall = f"{median(r['wall_time'] for r in batch):.1f}" if batch else "—"
            lines.append(f"| {domain} | {policy} | {len(batch)} / {eligible} | {wins} | "
                         f"{successes_with_helper} | {timeouts} | {len(batch)-wins-timeouts} | {wall} |")
        all_rows.extend(rows)
    reasons = Counter(r["failure_reason"] for r in all_rows if not r["solved"])
    lines.extend(["", f"The {len(all_rows)} measurements include {sum(r['solved'] for r in all_rows)} "
                  "proofs across repeated policies. Recorded unsuccessful outcomes were "
                  + ", ".join(f"{n} × {reason}" for reason, n in sorted(reasons.items())) + ".",
                  "", "The 60-second budget begins after loading. Median wall time includes loading. "
                  "Each domain used one pinned logical CPU on the same host; domains and other local jobs ran concurrently. "
                  "The sample has two cases per historical stratum. Larger models and the full 60-case matrix remain open.",
                  "", "[Full rules](full.json) · [Without the 11 selected similarity-related rules](no_similarity.json) · "
                  "[Circle rules](circles.json) · [Earlier 60-case baseline](../compare/table.md)",
                  "", "## Reproduce", "",
                  "From the repository root with the project environment active, choose an empty output directory. "
                  "The three commands can run sequentially. On the study host they used cores 6 (full), 7 (circles) "
                  "and 8 (no_similarity). A new host can produce different runtimes and outcomes near a timeout.",
                  "", "```sh", "export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1",
                  'out=$(mktemp -d)', 'for domain in full circles no_similarity; do',
                  '  python -m bench.compare_light "$domain" "$out/$domain.json"', "done",
                  'python -m bench.compare_light summary "$out"', "```"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=(*DOMAINS, "summary"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.domain == "summary":
        (args.output / "README.md").write_text(summarize(args.output))
    else:
        run(args.domain, args.output)
