"""Replay the saved ordinary and staged model proposals under the same solver budget."""

import argparse
from copy import deepcopy
from dataclasses import asdict
import gzip
import hashlib
import json
import os
from pathlib import Path

from bench.difficulty_analysis import load
from bench.difficulty_scanner_mix import attempt, settings
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_solver import validate_problem
from pipeline.solve import Budget
from pipeline.tools import AuxConstruction, Tool
from pipeline.translate import UntranslatableAux, aux_to_clauses


ARMS = ("gelu-beam4", "gelu-staged", "swiglu-beam4", "swiglu-staged")
BUDGETS = {
    "short": (Budget(time_s=18, load_s=15, cpu_s=24, memory_mb=1024), 4, 3),
    "longer": (Budget(time_s=42, load_s=15, cpu_s=48, memory_mb=1024), 16, 6),
}


class CachedProposals(Tool):
    name = "cached"

    def __init__(self, proposals):
        super().__init__()
        self.proposals = [AuxConstruction(tuple(clauses), self.name) for clauses in proposals]

    def run(self, state):
        self.calls += 1
        return self.proposals


def original_jgex(line):
    setup, _, goal = line.split("<aux>", 1)[0].partition("?")
    names = {}
    clauses = []
    for declaration in setup.split(";"):
        point_names, _, predicates = declaration.partition(":")
        name, predicates = point_names.strip(), predicates.strip()
        if len(name.split()) != 1 or name in names or len(predicates.split(",")) > 2:
            raise ValueError("Unsupported starting declaration")
        if predicates:
            clause, = aux_to_clauses(declaration, names)
            if clause.split()[0] != name:
                raise ValueError("Starting names differ after translation")
        else:
            clause = f"{name} = free {name}"
        clauses.append(clause)
        names[name] = name
    return validate_problem("; ".join(clauses) + " ? " + goal), names


def proposals(row, names):
    result = []
    for item in row["candidates"]:
        if not item["finished"] or not item["translatable"]:
            continue
        try:
            clauses = aux_to_clauses(item["text"], names)
        except UntranslatableAux:
            continue
        if clauses not in result:
            result.append(clauses)
    return result[:4]


def run(directory, output, budget_profile="short"):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Run the symbolic comparison with one logical CPU")
    design = load(directory / "beam-design.json")
    raw = (directory / "beam-inputs.txt").read_bytes()
    if hashlib.sha256(raw).hexdigest() != design["inputs_sha256"]:
        raise ValueError("Input figures differ from the frozen decoding study")
    predictions, digests = {}, {}
    for arm in ARMS:
        receipt = load(directory / f"{arm}.json")
        compressed = (directory / f"{arm}.jsonl.gz").read_bytes()
        digest = hashlib.sha256(compressed).hexdigest()
        if not (receipt["predictions_sha256"] == digest
                and receipt["data_sha256"] == design["inputs_sha256"]
                and receipt["checkpoint_sha256"] == design["checkpoints"][arm.split("-")[0]]["sha256"]
                and receipt["beam"] == 4):
            raise ValueError(f"{arm}: source predictions or scoring protocol differ")
        predictions[arm] = [json.loads(line) for line in gzip.decompress(compressed).splitlines()]
        digests[arm] = digest
    cases = []
    exclusions = []
    for row, (line, *beams) in enumerate(zip(raw.decode().splitlines(), *predictions.values(), strict=True)):
        if any(beam["i"] != row or beam["target"] != beams[0]["target"] for beam in beams):
            raise ValueError(f"Prediction rows do not align at index {row}")
        try:
            problem, names = original_jgex(line)
        except ValueError as exc:
            exclusions.append({"row": row, "reason": str(exc)})
            continue
        cases.append((row, problem, {arm: proposals(beam, names) for arm, beam in zip(ARMS, beams, strict=True)}))
    control = load(ROOT / "results/difficulty/dec14/scanner-positive-control.json")
    cases.insert(0, ("positive_control", control["input"], {arm: [] for arm in ARMS}))
    config, rules = settings({}, (0, 0))
    budget, initial_slice, candidate_slice = BUDGETS[budget_profile]
    config["tools"]["ddar"]["options"].update(initial_slice_s=initial_slice, candidate_slice_s=candidate_slice)
    paths = ("bench/difficulty_staged_solver.py", "bench/difficulty_scanner_mix.py", "bench/scanner_replay.py",
             "bench/scanner_certificate.py", "pipeline/translate.py", "pipeline/solve.py", "pipeline/search.py")
    source = {
        "inputs_sha256": design["inputs_sha256"], "prediction_sha256": digests, "budget": asdict(budget),
        "config": config, "original_validation_exclusions": exclusions,
        "source_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths},
    }
    results = []
    with measurements(output, source) as get:
        for i, (row, problem, proposals_by_arm) in enumerate(cases):
            order = ARMS[i % len(ARMS):] + ARMS[:i % len(ARMS)]
            outcomes = {}
            for arm in order:
                arm_config = deepcopy(config)
                arm_config["proposer_order"] = ["cached"]
                arm_config["tools"]["cached"] = {"class": "bench.difficulty_staged_solver:CachedProposals",
                                                 "options": {"proposals": proposals_by_arm[arm]}}
                outcomes[arm] = get(row, arm, lambda: attempt(problem, arm_config, rules, budget))
                item = outcomes[arm]
                print(row, arm, len(proposals_by_arm[arm]), item["transcript"], item["verification"]["status"],
                      item["reason"], flush=True)
            figures = {json.dumps(item["original_figure"], sort_keys=True) for item in outcomes.values()
                       if item["original_figure"]}
            results.append({"row": row, "problem": problem, "outcomes": outcomes,
                            "matching_observed_figures": len(figures) == 1, "available_figures": sum(
                                bool(item["original_figure"]) for item in outcomes.values()),
                            "available_proposals": {arm: len(values) for arm, values in proposals_by_arm.items()}})
        write_json(output, {**source, "rows": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--budget", choices=BUDGETS, default="short")
    args = parser.parse_args()
    run(args.directory, args.output, args.budget)
