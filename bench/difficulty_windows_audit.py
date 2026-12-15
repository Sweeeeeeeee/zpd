"""Verify and stratify the completed matched Windows worker test pairs."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import (
    ROOT, SPLIT, clustered_samples, interval, load, prediction_evidence, split_evidence, strata,
)
from bench.latvia.scan import write_json

SESSION = ROOT / "geo-lm/runs/remote/dec14-workers"
PAIRS = (
    ("pc1", "heldout-budget-medium-s101", "heldout-budget-gated-s101"),
    ("pc6", "heldout-budget-medium-s307", "heldout-budget-gated-s307"),
    ("pc1", "heldout-medium-s3-replay", "heldout-gated-s3"),
    ("pc2", "heldout-medium-s17", "heldout-gated-s17-replay"),
    ("pc2", "heldout-batch-gated-m4-s73", "heldout-batch-gated-m16-s73"),
    ("pc3", "heldout-small-s29", "heldout-large-s29"),
    ("pc4", "heldout-small-s43-replay", "heldout-large-s43"),
)


def load_run(folder, job, tests, data_hash):
    status = load(folder / "control.json")["history"][job]
    if status["job"]["kind"] != "test" or status["status"]["state"] != "done":
        raise ValueError(f"{folder.name}/{job}: test did not complete")
    artifact = folder / "artifacts" / job
    config = load(artifact / "run.json")
    result = load(artifact / "test.json")
    epochs = [json.loads(line) for line in (artifact / "log.jsonl").read_text().splitlines() if line.strip()]
    if config["split"]["sha256"]["test"] != data_hash or config["train"]["max_steps"] != epochs[-1]["step"]:
        raise ValueError(f"{folder.name}/{job}: training budget or test provenance differs")
    checkpoint = artifact / "best.pt"
    if checkpoint.is_file():
        with checkpoint.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != result["checkpoint_sha256"]:
                raise ValueError(f"{folder.name}/{job}: local checkpoint bytes do not match the test")
    values = prediction_evidence(tests, result, (artifact / "test-predictions.jsonl.gz").read_bytes(), data_hash)
    training = config["train"]
    details = {
        "job": job, "profile": config["profile"], "seed": training["seed"], "precision": training["precision"],
        "microbatch": training["batch_size"], "training_steps": training["max_steps"], "selected_step": result["step"],
        "checkpoint_sha256": result["checkpoint_sha256"], "verified_checkpoint_file": checkpoint.is_file(),
        "prediction_sha256": result["predictions_sha256"],
        "session_seconds": epochs[-1]["session_seconds"],
    }
    # Test jobs select an existing run. Historical test commands sometimes left the
    # train-only CLI profile and seed at their defaults.
    details["queued_test_labels"] = {"profile": status["job"]["profile"], "seed": status["job"]["seed"]}
    return config, result, details, values[:, 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--session", type=Path, default=SESSION)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    tests, manifest = split_evidence(args.split)
    data_hash = manifest["sha256"]["test"]
    groups, _, partitions = strata(tests)
    pairs = []
    for slot, left_name, right_name in PAIRS:
        lc, lt, left, a = load_run(args.session / slot, left_name, tests, data_hash)
        rc, rt, right, b = load_run(args.session / slot, right_name, tests, data_hash)
        changes = {key: [lc["train"].get(key), rc["train"].get(key)]
                   for key in lc["train"].keys() | rc["train"].keys()
                   if lc["train"].get(key) != rc["train"].get(key)}
        if (lt.get("kv_cache") != rt.get("kv_cache") or lc["split"] != rc["split"] or lc["sources"] != rc["sources"]
                or set(changes) - {"batch_size", "grad_accum"} or
                lc["train"]["batch_size"] * lc["train"]["grad_accum"] != rc["train"]["batch_size"] * rc["train"]["grad_accum"]):
            raise ValueError(f"{slot}: {left_name} and {right_name} are not a controlled comparison")
        categories = {}
        for key in ("all", "one", "two", "three_plus", "multiple"):
            mask = partitions[key]
            l, r = a[mask] != 0, b[mask] != 0
            categories[key] = {"n": int(mask.sum()), "left_hits": int(l.sum()), "right_hits": int(r.sum()),
                               "both": int(np.count_nonzero(l & r)), "left_only": int(np.count_nonzero(l & ~r)),
                               "right_only": int(np.count_nonzero(r & ~l)),
                               "neither": int(np.count_nonzero(~(l | r))),
                               "right_minus_left_rate": round(float((b[mask] - a[mask]).mean()), 6),
                               "figure_bootstrap_95": interval(clustered_samples(b - a, mask, groups))}
        pairs.append({"slot": slot, "left": left, "right": right, "training_setting_changes": changes,
                      "strata": categories})
    write_json(args.output, {"test_sha256": data_hash, "pairs": pairs})


if __name__ == "__main__":
    main()
