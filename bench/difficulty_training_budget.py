"""Audit same-seed Medium architecture contrasts at 3,000 and 10,000 updates."""

import argparse
from pathlib import Path

from bench.difficulty_analysis import clustered_samples, interval, split_evidence, strata
from bench.difficulty_windows_audit import load_run
from bench.latvia.scan import write_json


PROFILES = ("medium", "medium-gated")
BUDGETS = (3000, 10000)


def audit_seed(snapshot, tests, digest, groups, partitions, seed):
    results = {}
    configs = {}
    receipts = {}
    for steps in BUDGETS:
        for profile in PROFILES:
            run = (f"dec15-budget-3k-{profile}-m4-s{seed}" if steps == 3000
                   else f"paired-medium-{profile}-m4-s{seed}")
            config, receipt, provenance, hit = load_run(snapshot / "pc6", "test-" + run, tests, digest)
            train = config["train"]
            if (config["profile"], train["seed"], train["max_steps"], train["precision"],
                    train["batch_size"], train["grad_accum"]) != (profile, seed, steps, "bf16", 4, 16):
                raise ValueError(f"{run}: checkpoint training conditions changed")
            results[steps, profile] = (hit, provenance)
            configs[steps, profile] = config
            receipts[steps, profile] = receipt
    reference = configs[10000, "medium"]
    expected_training = {key: value for key, value in reference["train"].items() if key != "max_steps"}
    for condition, config in configs.items():
        actual = {key: value for key, value in config["train"].items() if key != "max_steps"}
        if (actual != expected_training or config["split"] != reference["split"]
                or config["sources"] != reference["sources"]
                or receipts[condition]["kv_cache"] != receipts[10000, "medium"]["kv_cache"]):
            raise ValueError(f"Seed {seed}: a setting besides the designated profile or update cap changed")

    def effect(steps):
        return results[steps, "medium-gated"][0] - results[steps, "medium"][0]

    difference = effect(3000) - effect(10000)
    return {
        "seed": seed,
        "interval_target": "3,000-update architecture difference minus the 10,000-update difference",
        "profiles": {steps: {profile: results[steps, profile][1] for profile in PROFILES} for steps in BUDGETS},
        "outcomes": {
            key: {"n": int(mask.sum()),
                  "hits": {steps: {profile: int(results[steps, profile][0][mask].sum())
                                   for profile in PROFILES} for steps in BUDGETS},
                  "architecture_difference_short_minus_long": round(float(difference[mask].mean()), 6),
                  "figure_bootstrap_95": interval(clustered_samples(difference, mask, groups))}
            for key, mask in partitions.items() if key in ("all", "one", "multiple")
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--seed", type=int, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    tests, manifest = split_evidence(args.split)
    digest = manifest["sha256"]["test"]
    groups, _, partitions = strata(tests)
    pairs = [audit_seed(args.snapshot, tests, digest, groups, partitions, seed) for seed in args.seed]
    write_json(args.output, {"test_sha256": digest, "paired_training_budgets": pairs})
