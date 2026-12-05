"""Salīdzina vietējā skenera atrastos līmeņus ar Latvijas riņķa līniju eksperimentu."""
import argparse
import hashlib
import json
import platform
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from bench.latvia.scan import ROOT, accepted_cases, write_json
from bench.latvia.scanner_records import browser_records, refuted_angle_input
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_solver import scan_problem


def measure(output):
    require_single_thread()
    inputs = accepted_cases()
    folder = ROOT / "results/latvia-domains/completed"
    archive = browser_records(folder, {name: (name,) for name in inputs})
    reference = {case["id"]: case["levels"]["circles"] for case in archive}
    groups = defaultdict(list)
    for name, problem in sorted(inputs.items()):
        groups[problem].append(name)

    files = ("bench/latvia/live_levels.py", "bench/scanner_solver.py", "bench/latvia/scanner_records.py",
             "bench/scanner_certificate.py", "bench/scanner_replay.py", "pipeline/solve.py",
             "pipeline/search.py", "pipeline/tools.py", "ddar/engine.py", "ddar/runner.py",
             "ddar/configs/domains/circles.json", "pipeline/configs/domains/circles.json")
    metadata = {
        "software": {"python": platform.python_version(), "newclid": version("newclid"),
                     "platform": platform.platform()},
        "source_sha256": {file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest() for file in files},
        "archive": "results/latvia-domains/completed", "domain": "circles", "ar": True,
        "policy": "one_point", "seed": 0,
    }
    inputs_hash = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    with measurements(output, {**metadata, "inputs_sha256": inputs_hash, "archive_levels": reference}) as get:
        observations = []
        for i, (problem, ids) in enumerate(groups.items(), 1):
            result = get(ids[0], problem, lambda: scan(problem))
            observations.append({"ids": ids, "input": problem,
                                 "archive_levels": [reference[name] for name in ids], "result": result})
            print(f"{i}/{len(groups)} {ids[0]} {result['status']} {result['trace_level']}", flush=True)
        write_json(output, {**metadata, "records": observations})


def scan(problem):
    try:
        return scan_problem(problem, "one_point", "circles", True)
    except ValueError as exc:
        return {"status": "invalid_input", "reason": str(exc), "trace_level": None}


def summarize(data):
    excluded, input_hash = refuted_angle_input()
    counts = Counter()
    for row in data["records"]:
        for name, old in zip(row["ids"], row["archive_levels"], strict=True):
            if name == excluded and hashlib.sha256(row["input"].encode()).hexdigest() == input_hash:
                continue
            counts[old, row["result"]["trace_level"]] += 1
    print(f"Vērtēto sacensību ierakstu skaits: {sum(counts.values())}")
    print("Arhīva līmenis | skenera I | skenera II | nenoteikts")
    for old in (1, 2, None):
        print({1: "I", 2: "II", None: "Nenoteikts"}[old], *(counts[old, new] for new in (1, 2, None)), sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Mērījumu JSON datne")
    parser.add_argument("--summary", action="store_true", help="Apkopot iepriekš saglabātu mērījumu")
    args = parser.parse_args()
    if not args.summary:
        measure(args.output)
    summarize(json.loads(args.output.read_text()))
