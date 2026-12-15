"""Reconcile the same-device seed-842 microbatch follow-up."""

import argparse
import json
from pathlib import Path

from bench.difficulty_analysis import split_evidence, strata
from bench.difficulty_windows_audit import load_run
from bench.latvia.scan import write_json


def uninterrupted_time(log, eval_every, target):
    rows = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    started = [row["step"] for row in rows if row["event"] == "start"]
    evaluations = [row for row in rows if "session_seconds" in row]
    elapsed = [row["session_seconds"] for row in evaluations]
    if (started != [0] or not evaluations or evaluations[0]["step"] != eval_every
            or evaluations[-1]["step"] != target or any(b < a for a, b in zip(elapsed, elapsed[1:]))):
        raise ValueError(f"{log.parent.name}: training log does not support a whole-session time comparison")
    return round(elapsed[-1], 3)


def audit(snapshot, split, batches):
    tests, manifest = split_evidence(split)
    test_sha = manifest["sha256"]["test"]
    _, _, partitions = strata(tests)
    folder = snapshot / "pc8"
    findings = {}
    controls = []
    for batch in batches:
        prefix = "dec15-" if batch == 4 else ""
        name = f"test-{prefix}gated-batch-medium-gated-m{batch}-s842"
        config, receipt, provenance, hit = load_run(folder, name, tests, test_sha)
        train = config["train"]
        if (config["profile"], train["seed"], train["precision"], train["batch_size"],
                train["batch_size"] * train["grad_accum"], train["max_steps"]) != (
                    "medium-gated", 842, "bf16", batch, 64, 10000):
            raise ValueError(f"{name}: unexpected training conditions")
        controls.append(({key: value for key, value in train.items() if key not in {"batch_size", "grad_accum", "device"}},
                         config["sources"], config["split"], receipt["kv_cache"], receipt["device"]))
        log = folder / "artifacts" / name / "log.jsonl"
        findings[batch] = {
            "session_seconds": uninterrupted_time(log, train["eval_every"], train["max_steps"]),
            "checkpoint_sha256": provenance["checkpoint_sha256"],
            "prediction_sha256": provenance["prediction_sha256"],
            "selected_step": provenance["selected_step"],
            "hits": {key: int(partitions[key].dot(hit)) for key in ("all", "one", "multiple")},
        }
    if any(control != controls[0] for control in controls):
        raise ValueError("A setting besides microbatch and gradient accumulation differed")
    return {"seed": 842, "test_sha256": test_sha, "by_microbatch": findings}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--batch", type=int, choices=(2, 4, 8), action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_json(args.output, audit(args.snapshot, args.split, args.batch))
