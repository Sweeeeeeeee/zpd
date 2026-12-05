"""Atkārto vietējā skenera pārbaudi visos sešos IMO pāros ar oficiāliem punktiem."""

import argparse
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import NamedTemporaryFile

from bench.dataset import read_problems, without_reference_auxiliaries
from bench.imo_student_scores import compare
from bench.scanner_solver import scan_problem, validate_problem

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "results/local-cpu/imo"
DATASET = ROOT / "third_party/Newclid/newclid/problems_datasets/imo.txt"


def measure(output, dataset):
    inputs = read_problems(dataset)
    editions = compare(FOLDER, inputs)["editions"]
    measurements = []
    for edition in editions:
        for item in edition["items"]:
            for name in item["ids"]:
                problem = inputs[name]
                # JGEX puts reference auxiliaries after "|" and before the goal.
                # Preserve the goal, point order and any fixed coordinates.
                scanner_input = without_reference_auxiliaries(problem)
                row = {"id": name, "source_input": problem, "input": scanner_input,
                       "reference_auxiliaries_removed": "|" in problem.partition("?")[0]}
                try:
                    validate_problem(problem)
                except ValueError as exc:
                    row["original_input_error"] = str(exc)
                try:
                    row["result"] = scan_problem(scanner_input, "one_point", "full", True)
                except ValueError as exc:
                    row["result"] = {"status": "invalid_input", "reason": str(exc), "trace_level": None}
                measurements.append(row)
                print(name, row["result"]["status"], flush=True)
    package = {
        "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        "software": {"python": platform.python_version(), "newclid": version("newclid"),
                     "platform": platform.platform()},
        "source_sha256": {file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest() for file in (
            "bench/imo_scanner.py", "bench/scanner_solver.py", "pipeline/solve.py", "pipeline/search.py",
            "ddar/configs/domains/full.json", "pipeline/configs/domains/full.json")},
        "policy": "one_point", "rule_set": "full", "ar": True, "seed": 0,
        "records": measurements,
    }
    # Keep a complete previous measurement if a rerun stops partway.
    with NamedTemporaryFile(mode="w", dir=output.parent, delete=False) as stream:
        json.dump(package, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    Path(stream.name).replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Mērījumu JSON datne")
    parser.add_argument("--dataset", type=Path, default=DATASET)
    args = parser.parse_args()
    measure(args.output, args.dataset)
