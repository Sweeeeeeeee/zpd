"""Audit the matched training and held-out jobs in the December 17 fleet plan."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
from statistics import median

import numpy as np

from bench.difficulty_analysis import SPLIT, clustered_samples, interval, prediction_evidence, split_evidence, strata
from bench.latvia.scan import write_json


BANDS = ("all", "one", "two", "three_plus", "multiple")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def arm_key(job):
    capacity = {"small": 0, "medium": 1, "medium-gated": 2, "large": 3}
    return job["steps"], capacity[job["profile"]], job["microbatch"]


def arm_name(job):
    return f"{job['profile']}-m{job['microbatch']}-k{job['steps'] // 1000}"


def read_arm(artifacts, job, evaluation, test, split):
    train_dir, test_dir = artifacts / job["id"], artifacts / evaluation["id"]
    config_path, metric_path = train_dir / "run.json", test_dir / "test.json"
    if not config_path.is_file() or not metric_path.is_file():
        return None
    config, receipt = load(config_path), load(metric_path)
    events = [json.loads(line) for line in (train_dir / "log.jsonl").read_text().splitlines() if line.strip()]
    train = config["train"]
    starts = [event for event in events if event["event"] == "start"]
    finish = events[-1]
    validations = [event for event in events if event["event"] == "eval"]
    best = min(validations, key=lambda event: event["val_loss"])
    checkpoint = PureWindowsPath(receipt["checkpoint"])
    if not (config["profile"] == job["profile"] and train["seed"] == job["seed"]
            and train["batch_size"] == job["microbatch"]
            and train["batch_size"] * train["grad_accum"] == 64
            and train["device"] == receipt["device"] == "cuda" and train["precision"] == "bf16"
            and config["split"]["sha256"] == split["sha256"] and config["split"]["rows"] == split["rows"]
            and train["max_steps"] == finish["step"] == job["steps"] and finish["event"] == "finish"
            and best["step"] == receipt["step"] and checkpoint.name == "best.pt"
            and checkpoint.parent.name == job["run"] and receipt["kv_cache"] is False
            and starts and starts[0]["step"] == 0 and finish["session_seconds"] > 0):
        raise ValueError(f"{job['id']}: recorded run does not match the fleet plan")
    if any((row["device"], row["precision"], row["torch_version"], row["params"]) !=
           (starts[0]["device"], starts[0]["precision"], starts[0]["torch_version"], starts[0]["params"])
           for row in starts):
        raise ValueError(f"{job['id']}: runtime changed between training sessions")
    values = prediction_evidence(test, receipt, (test_dir / "test-predictions.jsonl.gz").read_bytes(), split["sha256"]["test"])
    provenance = {"run": job["run"], "evaluation": evaluation["id"], "torch": starts[0]["torch_version"],
                  "params": starts[0]["params"], "best_val_loss": best["val_loss"], "best_step": best["step"],
                  "validation_at_6000": next((row["val_loss"] for row in validations if row["step"] == 6000), None),
                  "validation_at_finish": next((row["val_loss"] for row in validations if row["step"] == finish["step"]), None),
                  "validation_history": [{field: row[field] for field in ("step", "val_loss", "session_seconds")}
                                         for row in validations],
                  "session_count": len(starts), "training_seconds": finish["session_seconds"] if len(starts) == 1 else None,
                  "checkpoint_sha256": receipt["checkpoint_sha256"], "predictions_sha256": receipt["predictions_sha256"]}
    return config, provenance, values


def checked_pair(left, right, arms):
    a, left_receipt, _ = left
    b, right_receipt, _ = right
    train_changes = {name for name in a["train"].keys() | b["train"].keys()
                     if a["train"].get(name) != b["train"].get(name)}
    model_changes = {name for name in a["model"].keys() | b["model"].keys()
                     if a["model"].get(name) != b["model"].get(name)}
    allowed_training = set()
    if arms[0]["steps"] != arms[1]["steps"]:
        allowed_training.add("max_steps")
    if arms[0]["microbatch"] != arms[1]["microbatch"]:
        allowed_training.update({"batch_size", "grad_accum"})
    profiles = {arm["profile"] for arm in arms}
    if len(profiles) == 1:
        allowed_model = set()
    elif profiles == {"medium", "medium-gated"}:
        allowed_model = {"feed_forward"}
    else:
        allowed_model = {"n_layer", "n_head", "n_embd", "feed_forward"}
    if (train_changes != allowed_training or not model_changes <= allowed_model
            or a["sources"] != b["sources"] or left_receipt["torch"] != right_receipt["torch"]):
        raise ValueError(f"{left_receipt['run']} vs {right_receipt['run']}: unmatched runtime or settings")


def summary(pairs, groups, masks):
    left = np.stack([pair[0][2] for pair in pairs.values()])
    right = np.stack([pair[1][2] for pair in pairs.values()])
    delta = (right[:, :, 1] - left[:, :, 1]).mean(axis=0)
    outcomes = {}
    for band in BANDS:
        mask = masks[band]
        outcomes[band] = {"rows_per_seed": int(mask.sum()),
                          "left_exact_at_four": round(float(left[:, mask, 1].mean()), 6),
                          "right_exact_at_four": round(float(right[:, mask, 1].mean()), 6),
                          "delta": round(float(delta[mask].mean()), 6),
                          "fixed_seed_figure_bootstrap_95": interval(clustered_samples(delta, mask, groups)),
                          "seeds": {seed: [int(pair[0][2][mask, 1].sum()), int(pair[1][2][mask, 1].sum())]
                                    for seed, pair in pairs.items()}}
    ratios = [r[1]["training_seconds"] / l[1]["training_seconds"] for l, r in pairs.values()
              if l[1]["training_seconds"] is not None and r[1]["training_seconds"] is not None]
    return {"complete_pairs": len(pairs), "timed_pairs": len(ratios), "paired_median_training_ratio":
            round(float(median(ratios)), 6) if ratios else None, "strata": outcomes,
            "checkpoints": {seed: [record[1] for record in pair] for seed, pair in pairs.items()}}


def budget_validation(pairs):
    """Keep the shared-step and within-run comparisons separate."""
    rows = {}
    for seed, (left, right) in pairs.items():
        short, long = left[1], right[1]
        values = [short["validation_at_6000"], long["validation_at_6000"], long["validation_at_finish"]]
        if any(value is None for value in values):
            continue
        rows[seed] = {"short_at_6000": values[0], "long_at_6000": values[1], "long_at_10000": values[2],
                      "long_minus_short_at_6000": round(values[1] - values[0], 6),
                      "long_10000_minus_6000": round(values[2] - values[1], 6)}
    return rows


def budget_crossover(pairs):
    """Find when each longer schedule first matches the shorter schedule's best validation loss."""
    rows = {}
    for seed, (left, right) in pairs.items():
        short, long = left[1], right[1]
        threshold = short["best_val_loss"]
        reached = next((point for point in long["validation_history"] if point["val_loss"] <= threshold), None)
        comparable_times = reached is not None and short["training_seconds"] is not None and long["training_seconds"] is not None
        rows[seed] = {"short_best_loss": threshold, "long_best_loss": long["best_val_loss"],
                      "first_long_step_at_short_best": reached["step"] if reached is not None else None,
                      "elapsed_vs_short_finish": round(reached["session_seconds"] / short["training_seconds"], 6)
                      if comparable_times else None}
    steps = [row["first_long_step_at_short_best"] for row in rows.values() if row["first_long_step_at_short_best"] is not None]
    times = [row["elapsed_vs_short_finish"] for row in rows.values() if row["elapsed_vs_short_finish"] is not None]
    return {"complete_pairs": len(rows), "reached": len(steps), "timed": len(times),
            "median_first_long_step": median(steps) if steps else None,
            "median_elapsed_vs_short_finish": round(median(times), 6) if times else None, "seeds": rows}


def audit(evidence, split_dir):
    test, split = split_evidence(split_dir)
    groups, _, masks = strata(test)
    plan_path = evidence / "dec17-gpu-48h-plan.json"
    result = {"plan_sha256": sha256(plan_path.read_bytes()).hexdigest(), "test_sha256": split["sha256"]["test"], "workers": {}}
    for slot, assignment in load(plan_path).items():
        originals, evaluations = defaultdict(list), {}
        for job in assignment["jobs"]:
            if job["kind"] == "train" and job["id"] == job["run"]:
                originals[job["seed"]].append(job)
            elif job["kind"] == "test" and job["after"] is not None:
                evaluations[job["after"]] = job
        pairs, arms, one_test = {}, None, 0
        for seed, jobs in originals.items():
            if len(jobs) != 2:
                raise ValueError(f"{slot} seed {seed}: plan must provide both arms")
            ordered = sorted(jobs, key=arm_key)
            names = tuple(map(arm_name, ordered))
            if arms is not None and names != arms:
                raise ValueError(f"{slot} seed {seed}: contrast changed within a worker")
            arms = names
            observed = [read_arm(evidence / slot / "artifacts", job, evaluations[job["id"]], test, split) for job in ordered]
            if all(observed):
                checked_pair(*observed, ordered)
                pairs[seed] = observed
            elif any(observed):
                one_test += 1
        result["workers"][assignment["name"]] = {"slot": slot, "arms": arms, "planned_pairs": len(originals),
                                                "incomplete_pairs_with_one_test": one_test,
                                                "paired": summary(pairs, groups, masks) if pairs else None}
        if arms[0].endswith("-k6") and arms[1].endswith("-k10"):
            result["workers"][assignment["name"]]["schedule_validation"] = budget_validation(pairs)
            result["workers"][assignment["name"]]["schedule_crossover"] = budget_crossover(pairs)
    return result


def public_summary(report):
    comparisons = []
    for study in report["workers"].values():
        comparison = {name: study[name] for name in ("arms", "planned_pairs", "incomplete_pairs_with_one_test")}
        paired = study["paired"]
        if paired is not None:
            comparison.update({name: paired[name] for name in
                               ("complete_pairs", "timed_pairs", "paired_median_training_ratio", "strata")})
            comparison["checkpoints"] = {seed: [{field: receipt[field] for field in
                                                 ("checkpoint_sha256", "predictions_sha256", "params", "best_step")}
                                                for receipt in pair] for seed, pair in paired["checkpoints"].items()}
        else:
            comparison["complete_pairs"] = 0
        if study.get("schedule_validation"):
            comparison["schedule_validation"] = study["schedule_validation"]
            comparison["schedule_crossover"] = study["schedule_crossover"]
        comparisons.append(comparison)
    return {"plan_sha256": report["plan_sha256"], "test_sha256": report["test_sha256"],
            "comparisons": sorted(comparisons, key=lambda row: row["arms"]),
            "complete_pairs": sum(row["complete_pairs"] for row in comparisons)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--public", action="store_true", help="export recipe comparisons and checkpoint digests")
    args = parser.parse_args()
    report = audit(args.evidence, args.split)
    write_json(args.output, public_summary(report) if args.public else report)


if __name__ == "__main__":
    main()
