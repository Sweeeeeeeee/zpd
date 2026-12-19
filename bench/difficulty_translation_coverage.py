"""Measure translation coverage for the same saved proposals across code revisions."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

from bench.difficulty_analysis import SPLIT, load, prediction_evidence, split_evidence, strata
from bench.difficulty_staged_solver import original_jgex
from bench.latvia.scan import ROOT, write_json
from bench.scanner_solver import validate_problem
from pipeline.translate import aux_to_clauses


def problem_failure(error):
    message = str(error)
    if message.startswith("no construction for 'eqangle"):
        return "unsupported_angle"
    if message == "Unsupported starting declaration":
        return "unsupported_declaration"
    return "other_translation_failure"


def measure(evidence_paths, split_path):
    test, split = split_evidence(split_path)
    _, _, masks = strata(test)
    records, inputs = {}, []
    for path in evidence_paths:
        receipt = load(path / "test.json")
        raw = (path / "test-predictions.jsonl.gz").read_bytes()
        prediction_evidence(test, receipt, raw, split["sha256"]["test"])
        paths = {name: receipt[name] for name in ("checkpoint_sha256", "predictions_sha256")}
        inputs.append(paths)
        records[paths["checkpoint_sha256"]] = [json.loads(row) for row in gzip.decompress(raw).splitlines()]
    if len(records) != len(evidence_paths):
        raise ValueError("Every saved beam must correspond to a distinct checkpoint.")
    rows = []
    for i, line in enumerate(test):
        band = next(name for name in ("one", "two", "three_plus") if masks[name][i])
        try:
            problem, names = original_jgex(line)
        except ValueError as error:
            rows.append({"row": i, "band": band, "setup": problem_failure(error)})
            continue
        setup, goal = problem.split(" ? ")
        counts = []
        for checkpoint in records.values():
            successful = []
            for rank, item in enumerate(checkpoint[i]["candidates"], 1):
                if not item["finished"]:
                    continue
                text = item["text"]
                if any(len(part.partition(":")[2].split(",")) > 2 for part in text.split(";")):
                    continue
                try:
                    clauses = aux_to_clauses(text, names)
                    validate_problem(f"{setup}; {'; '.join(clauses)} ? {goal}")
                except ValueError:
                    continue
                successful.append(rank)
            counts.append(successful)
        rows.append({"row": i, "band": band, "setup": "translated", "translated_ranks": counts})
    source_paths = ("bench/difficulty_translation_coverage.py", "pipeline/translate.py", "bench/difficulty_staged_solver.py",
                    "bench/scanner_solver.py")
    return {"inputs": inputs, "test_sha256": split["sha256"]["test"], "rows": rows,
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in source_paths}}


def compare(prior, current):
    if any(prior[key] != current[key] for key in ("test_sha256", "inputs")):
        raise ValueError("The translation comparison must use identical inputs and beams.")
    datasets = {}
    for band in ("all", "one", "two", "three_plus"):
        rows = [(a, b) for a, b in zip(prior["rows"], current["rows"], strict=True) if band in ("all", a["band"])]
        counts = [dict(Counter(row[position]["setup"] for row in rows)) for position in range(2)]
        comparison = {"setups": counts,
                      "new_setup_rows": [b["row"] for a,b in rows if a["setup"]!="translated" and b["setup"]=="translated"],
                      "lost_setup_rows": [b["row"] for a,b in rows if a["setup"]=="translated" and b["setup"]!="translated"], "beams": []}
        for i in range(len(prior["inputs"])):
            common = [(a["row"], set(a["translated_ranks"][i]), set(b["translated_ranks"][i]))
                      for a,b in rows if "translated_ranks" in a and "translated_ranks" in b]
            comparison["beams"].append({"common_setups": len(common), "translated_candidates":
                                         [sum(len(item[position]) for item in common) for position in (1, 2)],
                                         "setups_with_a_candidate": [sum(bool(item[position]) for item in common) for position in (1, 2)],
                                         "additional_candidate_rows": [row for row, left, right in common if right - left],
                                         "lost_candidate_rows": [row for row, left, right in common if left - right]})
        datasets[band] = comparison
    return {"scope": "Syntactic JGEX translation and validation before drawing or proof search",
            "test_sha256": current["test_sha256"], "inputs": current["inputs"], "bands": datasets,
            "source_sha256": [prior["source_sha256"], current["source_sha256"]]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    score = actions.add_parser("measure")
    score.add_argument("output", type=Path)
    score.add_argument("receipts", type=Path, nargs="+")
    score.add_argument("--split", type=Path, default=SPLIT)
    paired = actions.add_parser("compare")
    paired.add_argument("before", type=Path)
    paired.add_argument("after", type=Path)
    paired.add_argument("output", type=Path)
    args = parser.parse_args()
    report = measure(args.receipts, args.split) if args.action == "measure" else compare(load(args.before), load(args.after))
    write_json(args.output, report)
