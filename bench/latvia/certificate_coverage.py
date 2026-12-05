"""Pārbauda katru Latvijas pamateksperimenta mērķi ar vietējo precīzo pārbaudītāju."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from bench.latvia.scan import ROOT, accepted_cases
from bench.latvia.scanner_records import refuted_angle_input
from bench.scanner_certificate import TIME_LIMIT, goal_certificate
from bench.scanner_solver import validate_problem


def audit():
    cases = accepted_cases()
    frozen_path = ROOT / "results/latvia-domains/completed/original-inputs.json"
    frozen = json.loads(frozen_path.read_text())["problems"]
    hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in cases.items()}
    if hashes != frozen:
        raise ValueError("Ievades neatbilst sākotnējā eksperimenta kontrolsummām.")

    excluded, refuted_hash = refuted_angle_input()
    if frozen.get(excluded) != refuted_hash:
        raise ValueError("Leņķa pretpiemērs attiecas uz citu ievadi.")
    cases.pop(excluded)
    calculations = {}
    records = {}
    counts = Counter()
    for name, text in sorted(cases.items()):
        setup, goals = text.split("?")
        records[name] = []
        for goal in goals.split(";"):
            problem = validate_problem(f"{setup} ? {goal}")
            if problem not in calculations:
                calculations[problem] = goal_certificate(problem)
            certificate = calculations[problem]
            row = {"goal": goal.strip(), **certificate}
            records[name].append(row)
            counts[certificate["status"]] += 1

    return {
        "inputs": str(frozen_path.relative_to(ROOT)),
        "excluded": excluded,
        "source_sha256": {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in ("bench/latvia/certificate_coverage.py", "bench/scanner_certificate.py",
                         "bench/latvia/exact_coordinates.py", "bench/scanner_solver.py")
        },
        "coordinate_time_limit_seconds_per_goal": TIME_LIMIT,
        "entries": len(records),
        "different_formalizations": len(set(cases.values())),
        "goal_outcomes": dict(counts),
        "all_goals_verified": [name for name, rows in records.items()
                               if all(row["status"] == "verified" for row in rows)],
        "records": records,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit()
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"Visi mērķi pamatoti {len(result['all_goals_verified'])}/{result['entries']} ierakstos.")
