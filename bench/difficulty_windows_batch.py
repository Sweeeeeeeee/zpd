"""Audit the matched 10,000-update Windows study from saved predictions."""

import argparse
from collections import Counter
import gzip
from itertools import combinations
import json
from pathlib import Path, PureWindowsPath
from statistics import median

import numpy as np

from bench.difficulty_analysis import (
    PROFILES, SPLIT, archive_models, clustered_samples, interval, kaggle_models, load, prediction_evidence,
    reference_structure, sha256, split_evidence, strata,
)
from bench.difficulty_proposal_budget import backfill
from bench.latvia.scan import write_json


STUDIES = {
    "activation": (range(32201, 32211), ("medium-m4", "medium-gated-m4")),
    "capacity": (range(32301, 32308), ("small-m4", "medium-m4", "large-m4")),
    "large-batch": (range(32101, 32109), ("large-m4", "large-m8")),
    "gated-batch": (range(32401, 32405), ("medium-gated-m4", "medium-gated-m8")),
}
STRATA = ("all", "one", "two", "three_plus", "multiple", "short_one", "short_multiple",
          "long_one", "long_multiple")


def load_run(artifact, arm, seed, test, split):
    config = load(artifact / "run.json")
    metrics = load(artifact / "test.json")
    log = [json.loads(line) for line in (artifact / "log.jsonl").read_text().splitlines() if line.strip()]
    start, finish = log[0], log[-1]
    best = min((row for row in log if row["event"] == "eval"), key=lambda row: row["val_loss"])
    train = config["train"]
    profile, microbatch = arm.rsplit("-m", 1)
    if not (config["profile"] == profile and train["seed"] == seed and train["batch_size"] == int(microbatch)
            and train["batch_size"] * train["grad_accum"] == 64
            and train["precision"] == start["precision"] == "bf16"
            and train["device"] == start["device"] == metrics["device"] == "cuda"
            and train["max_steps"] == finish["step"] == 10000 and finish["event"] == "finish"
            and start["step"] == 0 and finish["session_seconds"] > 0
            and config["split"]["sha256"] == split["sha256"]
            and config["split"]["rows"] == split["rows"]
            and best["step"] == metrics["step"] and PureWindowsPath(metrics["checkpoint"]).name == "best.pt"
            and metrics["kv_cache"] is False):
        raise ValueError(f"{artifact.name}: run differs from the matched study design")
    scores = prediction_evidence(test, metrics, (artifact / "test-predictions.jsonl.gz").read_bytes(),
                                 split["sha256"]["test"])
    provenance = {
        "job": artifact.name, "slot": artifact.parent.parent.name, "params": start["params"],
        "torch": start["torch_version"], "step": metrics["step"], "seconds": finish["session_seconds"],
        "checkpoint_sha256": metrics["checkpoint_sha256"], "predictions_sha256": metrics["predictions_sha256"],
    }
    return config, provenance, scores


def matched(left, right, study):
    lc, lp, _ = left
    rc, rp, _ = right
    settings = {key for key in lc["train"].keys() | rc["train"].keys()
                if lc["train"].get(key) != rc["train"].get(key)}
    allowed = {"batch_size", "grad_accum"} if study.endswith("-batch") else set()
    same_hardware = lp["slot"] == rp["slot"] and lp["torch"] == rp["torch"]
    model_changes = {key for key in lc["model"].keys() | rc["model"].keys()
                     if lc["model"].get(key) != rc["model"].get(key)}
    if study.endswith("-batch"):
        valid_model = not model_changes and lp["params"] == rp["params"]
    elif study == "activation":
        valid_model = model_changes == {"feed_forward"} and lp["params"] == rp["params"]
    else:
        valid_model = model_changes <= {"n_layer", "n_head", "n_embd"} and lp["params"] < rp["params"]
    if not (same_hardware and settings == allowed and valid_model and lc["sources"] == rc["sources"]):
        raise ValueError(f"Unmatched settings for {lp['job']} and {rp['job']}")


def distribution(numbers):
    return {"median": round(float(median(numbers)), 6),
            "min": round(float(min(numbers)), 6), "max": round(float(max(numbers)), 6)}


def prefix_coverage(test, all_scores, partitions):
    shapes, single_start = zip(*(reference_structure(line) for line in test), strict=True)
    shapes = np.asarray(shapes)
    missed = ~all_scores[:, :, 1].any(axis=0)
    result = {}
    for label in ("two", "three_plus"):
        for shape in sorted(set(shapes)):
            mask = partitions[label] & (shapes == shape)
            if not mask.any():
                continue
            eligible = mask & missed & single_start
            result[f"{label}_{shape}"] = {
                "rows": int(mask.sum()),
                "all_missed": int((mask & missed).sum()),
                "all_missed_with_one_point_opening": int(eligible.sum()),
                "any_completed_matching_opening": int((eligible & all_scores[:, :, 5].any(axis=0)).sum()),
                "any_standalone_translatable_opening": int((eligible & all_scores[:, :, 6].any(axis=0)).sum()),
                "any_translatable_candidate": int((mask & missed & all_scores[:, :, 2].any(axis=0)).sum()),
            }
    return result


def compare_rank_policies(pairs, evidence, groups, partitions):
    values = {}
    for seed, (left, right) in pairs.items():
        beams = []
        for _, entry, _ in (left, right):
            with gzip.open(evidence / entry["slot"] / "artifacts" / entry["job"] /
                           "test-predictions.jsonl.gz", "rt", encoding="utf-8") as stream:
                beams.append([json.loads(line) for line in stream])
        hits = []
        for a, b in zip(*beams, strict=True):
            l, r = a["candidates"], b["candidates"]
            proposals = (l, r, l[:2] + r[:2], backfill(l, r))
            hits.append([any(c["finished"] and c["text"] == a["target"] for c in choice)
                         for choice in proposals])
        values[seed] = np.asarray(hits, dtype=np.int64)
    result = {}
    names = ("gelu_four", "swiglu_four", "fixed_two_plus_two", "interleaved_distinct")
    all_seeds = np.stack(list(values.values()))
    for label in ("all", "one", "two", "three_plus", "multiple"):
        mask = partitions[label]
        result[label] = {}
        for i, policy in enumerate(names):
            delta = all_seeds[:, :, i] - all_seeds[:, :, 0]
            row_delta = delta.mean(axis=0)
            result[label][policy] = {
                "mean_rate": round(float(all_seeds[:, mask, i].mean()), 6),
                "mean_delta_from_gelu": round(float(row_delta[mask].mean()), 6),
                "fixed_seeds_figure_bootstrap_95": interval(clustered_samples(row_delta, mask, groups)),
                "hits_by_seed": {seed: int(data[mask, i].sum()) for seed, data in values.items()},
            }
    return result


def summarize(pairs, groups, partitions):
    left = np.stack([runs[0][2] for runs in pairs.values()])
    right = np.stack([runs[1][2] for runs in pairs.values()])
    per_seed = {}
    summaries = {}
    for seed, (l, r) in pairs.items():
        ratio = r[1]["seconds"] / l[1]["seconds"]
        per_seed[seed] = {"left": l[1], "right": r[1], "right_over_left_seconds": round(ratio, 6), "hits": {}}
    for label in STRATA:
        mask = partitions[label]
        a = left[:, mask, 1]
        b = right[:, mask, 1]
        counts = b.sum(axis=1) - a.sum(axis=1)
        for i, seed in enumerate(pairs):
            per_seed[seed]["hits"][label] = {"left": int(a[i].sum()), "right": int(b[i].sum())}
        delta = (right[:, :, 1] - left[:, :, 1]).mean(axis=0)
        summaries[label] = {
            "rows_per_seed": int(mask.sum()), "left_mean_rate": round(float(a.mean()), 6),
            "right_mean_rate": round(float(b.mean()), 6), "mean_delta": round(float(delta[mask].mean()), 6),
            "fixed_seeds_figure_bootstrap_95": interval(clustered_samples(delta, mask, groups)),
            "seed_delta_hits": distribution(counts), "right_seed_wins": int((counts > 0).sum()),
            "ties": int((counts == 0).sum()), "left_seed_wins": int((counts < 0).sum()),
            "all_checkpoints_missed": int((~(a.any(axis=0) | b.any(axis=0))).sum()),
            "left_mean_first_rank_rate": round(float(left[:, mask, 0].mean()), 6),
            "right_mean_first_rank_rate": round(float(right[:, mask, 0].mean()), 6),
            "left_mean_translatable_rate": round(float(left[:, mask, 2].mean()), 6),
            "right_mean_translatable_rate": round(float(right[:, mask, 2].mean()), 6),
        }
    return {
        "seed_count": len(pairs), "seeds": per_seed, "strata": summaries,
        "right_over_left_seconds": distribution([seed["right_over_left_seconds"] for seed in per_seed.values()]),
    }


def audit(evidence, split_dir, kaggle_archive=None):
    test, split = split_evidence(split_dir)
    groups, cutoff, partitions = strata(test)
    artifacts = {}
    for path in evidence.glob("pc*/artifacts/test-d16-*"):
        if path.name in artifacts:
            raise ValueError(f"Duplicate test artifact: {path.name}")
        artifacts[path.name] = path
    records, missing, results, rank_policies = {}, {}, {}, {}
    for study, (seeds, arms) in STUDIES.items():
        for seed in seeds:
            for arm in arms:
                name = f"test-d16-{study}-{arm}-s{seed}"
                path = artifacts.pop(name, None)
                if path is None or not (path / "test.json").is_file():
                    missing[name] = {"slot": path.parent.parent.name if path else None, "has_test_report": False}
                    continue
                records[study, seed, arm] = load_run(path, arm, seed, test, split)
        for l_arm, r_arm in combinations(arms, 2):
            pairs = {}
            for seed in seeds:
                l = records.get((study, seed, l_arm))
                r = records.get((study, seed, r_arm))
                if l is not None and r is not None:
                    matched(l, r, study)
                    pairs[seed] = (l, r)
            if not pairs:
                raise ValueError(f"{study}: no completed pairs for {l_arm} vs {r_arm}")
            results[f"{study}:{l_arm}:{r_arm}"] = summarize(pairs, groups, partitions)
            if study == "activation":
                rank_policies = compare_rank_policies(pairs, evidence, groups, partitions)
    if artifacts:
        raise ValueError(f"Unrecognized test artifacts: {', '.join(artifacts)}")
    all_scores = np.stack([run[2] for run in records.values()])
    hits_per_row = Counter(all_scores[:, :, 1].sum(axis=0).tolist())
    coverage = {}
    for label in STRATA:
        counts = all_scores[:, partitions[label], 1].sum(axis=0)
        coverage[label] = {"rows": len(counts), "always_hit": int((counts == len(records)).sum()),
                           "always_missed": int((counts == 0).sum()),
                           "median_checkpoints_with_hit": float(median(counts))}
    report = {"split": split, "prompt_cutoff": cutoff, "training_steps": 10000, "effective_batch": 64,
              "decoder": {"beam": 4, "max_new_tokens": 64, "kv_cache": False},
              "completed_evaluations": len(records), "missing_evaluations": missing,
              "coverage_across_checkpoints": coverage, "rows_by_number_of_checkpoint_hits": hits_per_row,
              "repeated_miss_openings": prefix_coverage(test, all_scores, partitions),
              "matched_activation_rank_policies": rank_policies,
              "comparisons": results}
    if kaggle_archive is not None:
        test_sha = split["sha256"]["test"]
        models = [model for model in archive_models(test, test_sha) if model[0] in PROFILES]
        models.extend(kaggle_models(test, test_sha, kaggle_archive))
        if sorted((name, seed) for name, seed, _, _ in models) != sorted(
                (name, seed) for name in PROFILES for seed in (2, 11)):
            raise ValueError("Expected the two complete archived Kaggle Medium pairs")
        kaggle_hit = np.stack([value[:, 1] for _, _, _, value in models]).any(axis=0)
        missed = ~all_scores[:, :, 1].any(axis=0)
        report["archived_kaggle_rescues"] = {
            "matched_seed11_archive_sha256": sha256(kaggle_archive.read_bytes()),
            "models": {f"{name}-s{seed}": {key: receipt[key] for key in ("checkpoint_sha256", "predictions_sha256")}
                       for name, seed, receipt, _ in models},
            "strata": {label: {"windows_misses": int((mask & missed).sum()),
                               "rescued_by_kaggle": int((mask & missed & kaggle_hit).sum())}
                       for label, mask in partitions.items() if label in STRATA},
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-archive", type=Path)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, args.kaggle_archive))


if __name__ == "__main__":
    main()
