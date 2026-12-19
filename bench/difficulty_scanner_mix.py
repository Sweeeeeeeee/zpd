"""Probe mixed checkpoint proposals under a four-branch symbolic search budget."""

import argparse
from copy import deepcopy
from hashlib import file_digest
import json
import os
from pathlib import Path

from bench.latvia.scan import write_json
from bench.measurement_cache import measurements, require_single_thread
from bench.scanner_replay import distinct_requests, orientation_requests, replay
from bench.scanner_solver import certify_construction, domain_config, goal_certificate, noncollinear_requests
from pipeline.solve import Budget, solve


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/difficulty/dec14"
CHECKPOINTS = ("medium", "medium-gated")
CASES = ("latvia/national/1982-83_33/grade11/p5", "latvia/open/1988-89_16/grade08/p4")
ARMS = {"medium": (4, 0), "medium-gated": (0, 4), "mixed": (2, 2)}


def load(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def settings(weights, slots):
    config = deepcopy(load(ROOT / "pipeline/configs/domains/full.json"))
    rules = domain_config("full", "all")
    config["tools"]["ddar"]["options"].update(config=rules, initial_slice_s=6, candidate_slice_s=6)
    config["tools"] = {"ddar": config["tools"]["ddar"]}
    config["strict_tools"] = True
    config["proposer_order"] = []
    config["search"].update(max_depth=1, branching=4, max_ddar_calls=5, time_limit=0)
    for model, count in zip(CHECKPOINTS, slots, strict=True):
        if count:
            config["proposer_order"].append(model)
            config["tools"][model] = {
                "class": "pipeline.transformer_tool:TransformerTool",
                "options": {"checkpoint": str(weights[model]), "beam_size": 4, "max_candidates": count,
                            "max_new_tokens": 64, "device": "cpu", "kv_cache": True},
            }
    return config, rules["enabled_rules"]


def check_proof(problem, result, allowed, *, decoded=False):
    if not result.solved or not result.proof:
        return {"status": "unchecked", "reason": "No transcript returned"}
    figure = goal_certificate(problem, noncollinear=noncollinear_requests(problem, result.proof),
                              orientations=orientation_requests(problem, result.proof),
                              distinct=distinct_requests(problem, result.proof))
    if figure["status"] != "verified":
        return {"status": "unchecked", "reason": "Original construction was not certified"}
    options = {"ratio_algebra": True, "angle_algebra": True, "noncollinear": figure.get("noncollinear", ()),
               "orientations": figure.get("orientations", ()), "distinct": figure.get("distinct", ())}
    checked = replay(problem, result.proof, allowed, **options)
    if checked["status"] != "verified" and result.aux:
        auxiliary = certify_construction(problem, result.aux, decoded=decoded)
        if auxiliary is not None:
            checked = replay(problem, result.proof, allowed, auxiliary=auxiliary, **options)
    return checked


def attempt(problem, config, rules, budget):
    observed = {}
    result = solve(problem, config, budget, observations=observed)
    return {"transcript": result.solved and bool(result.proof),
            "proof": result.proof, "aux": result.aux,
            "verification": check_proof(problem, result, rules, decoded=True),
            "reason": result.failure_reason, "deduction_starts": len(observed.get("deduction_starts_s", ())),
            "original_figure": observed.get("original_figure"), "traceback_recovered": result.traceback_recovered,
            "wall_time_s": result.wall_time, "peak_memory_mb": result.peak_memory_mb}


def run(weights, output):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Pin this study to a single logical CPU with taskset")
    archive_path = BASE / "kaggle-sliced-replay.json"
    control_path = BASE / "scanner-positive-control.json"
    positive = load(control_path)
    inputs = {positive["id"]: positive["input"]}
    inputs.update((case["id"], case["input"]) for case in load(archive_path)["cases"] if case["id"] in CASES)
    if set(inputs) != {positive["id"], *CASES}:
        raise ValueError("The fixed positive control or diagnostics are missing")
    weights = {model: (weights / model / "best.pt").resolve() for model in CHECKPOINTS}
    configs = {arm: settings(weights, slots) for arm, slots in ARMS.items()}
    budget = Budget(time_s=35, load_s=30, cpu_s=45, memory_mb=2048)
    provenance = {
        "input_sha256": {path.name: digest(path) for path in (archive_path, control_path)},
        "checkpoints": {model: digest(path) for model, path in weights.items()},
        "code_sha256": {path: digest(ROOT / path) for path in ("bench/difficulty_scanner_mix.py",
                        "bench/scanner_auxiliary.py", "bench/scanner_replay.py", "pipeline/search.py",
                        "pipeline/solve.py", "pipeline/transformer_tool.py")},
        "proposer_slots": {arm: list(slots) for arm, slots in ARMS.items()}, "budget": vars(budget),
    }
    expected = load(BASE / "analysis.json")["holdout"]["models"]
    for model, checksum in provenance["checkpoints"].items():
        if not any(item["profile"] == model and item["seed"] == 2 and item["checkpoint_sha256"] == checksum
                   for item in expected.values()):
            raise ValueError(f"{model}: expected the archived seed-2 T4 checkpoint")
    data = {}
    with measurements(output, provenance) as get:
        for offset, (case, input_text) in enumerate(inputs.items()):
            order = tuple(ARMS)[offset:] + tuple(ARMS)[:offset]
            outcomes = {}
            for arm in order:
                config, rules = configs[arm]
                outcomes[arm] = get(case, arm, lambda: attempt(input_text, config, rules, budget))
                item = outcomes[arm]
                print(case, arm, item["transcript"], item["verification"]["status"], item["deduction_starts"], flush=True)
            figures = {json.dumps(item["original_figure"], sort_keys=True) for item in outcomes.values()
                       if item["original_figure"]}
            if len(figures) > 1:
                raise ValueError(f"{case}: original figure changed between policies")
            data[case] = outcomes
        write_json(output, {**provenance, "cases": data})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.weights, args.output)
