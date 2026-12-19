"""Reconcile queue receipts and estimate uncertainty over both seeds and figures."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median

import numpy as np
from scipy.stats import spearmanr

from bench.difficulty_analysis import BOOTSTRAP_DRAWS, BOOTSTRAP_SEED, SPLIT, interval, split_evidence, strata
from bench.difficulty_fleet_followup import arm_key, arm_name, budget_crossover, checked_pair, load, read_arm
from bench.latvia.scan import write_json


BASE_PLAN = "dec17-gpu-48h-plan.json"
TOPUPS = {"dec18-72h-topup.json": "dec18", "dec19-72h-topup.json": "dec19",
          "dec19-horizon-bridge.json": "dec19-horizon-bridge", "dec19-small-8k-holdout.json": "dec19-small-8k-holdout",
          "dec19-medium-microbatch.json": "dec19-medium-microbatch", "dec19-medium-8k-holdout.json": "dec19-medium-8k-holdout",
          "dec19-small-5k-ensemble.json": "dec19-small-5k-ensemble", "dec19-medium-m8-holdout.json": "dec19-medium-m8-holdout",
          "dec19-medium-7k-small-10k.json": "dec19-medium-7k-small-10k"}
BANDS = ("all", "one", "two", "three_plus", "multiple")


def plan_groups(evidence):
    base = load(evidence / BASE_PLAN)
    for slot, assignment in sorted(base.items()):
        yield "dec17", slot, assignment["jobs"]
    for filename, phase in TOPUPS.items():
        path = evidence / filename
        if not path.is_file():
            continue
        by_slot = defaultdict(list)
        for batch in load(path):
            for slot, jobs in batch["jobs"].items():
                by_slot[slot].extend(jobs)
        for slot, jobs in sorted(by_slot.items()):
            yield phase, slot, jobs


def planned_pairs(jobs):
    trains, tests, ids = defaultdict(list), {}, set()
    for job in jobs:
        if job["id"] in ids:
            raise ValueError(f"Duplicate job in the saved plan: {job['id']}")
        ids.add(job["id"])
        if job["kind"] == "train" and job["id"] == job["run"]:
            trains[job["seed"]].append(job)
        elif job["kind"] == "test" and job["after"] is not None:
            if job["after"] in tests:
                raise ValueError(f"Multiple planned tests for {job['after']}")
            tests[job["after"]] = job
    grouped, unpaired = defaultdict(dict), 0
    for seed, choices in sorted(trains.items()):
        arms = sorted(choices, key=arm_key)
        labels = tuple(map(arm_name, arms))
        if len(arms) != 2 or len(set(labels)) != 2 or any(job["id"] not in tests for job in arms):
            unpaired += 1
            continue
        selected = [(job, tests[job["id"]]) for job in arms]
        if any((test["run"], test["seed"], test["profile"], test["steps"], test["samples"]) !=
               (job["run"], job["seed"], job["profile"], job["steps"], 0) for job, test in selected):
            raise ValueError(f"Held-out test settings disagree with the matching training job at seed {seed}.")
        grouped[labels][seed] = selected
    return grouped, unpaired


def collect_studies(evidence, test, split, phases=()):
    for phase, slot, jobs in plan_groups(evidence):
        if phases and phase not in phases:
            continue
        groups, unpaired = planned_pairs(jobs)
        for labels, planned in groups.items():
            pairs, coverage = {}, Counter()
            for seed, arms in planned.items():
                observed = [read_arm(evidence / slot / "artifacts", train, test_job, test, split) for train, test_job in arms]
                if all(value is not None for value in observed):
                    checked_pair(*observed, [train for train, _ in arms])
                    pairs[seed] = observed
                    coverage["complete"] += 1
                elif any(value is not None for value in observed):
                    coverage["one_arm"] += 1
                else:
                    coverage["no_test"] += 1
            yield {"phase": phase, "slot": slot, "arms": labels, "planned": planned,
                   "coverage": dict(coverage), "unpaired_plan_seeds": unpaired, "pairs": pairs}


def paired_intervals(delta, group_ids, *, draws=BOOTSTRAP_DRAWS, seed=BOOTSTRAP_SEED):
    """Use common figure multiplicities across independently resampled seed pairs."""
    _, groups = np.unique(group_ids, return_inverse=True)
    counts = np.bincount(groups)
    sums = np.stack([np.bincount(groups, weights=row) for row in delta])
    generator = np.random.default_rng(seed)
    n_seeds, n_figures = sums.shape
    results = defaultdict(list)
    for batch_start in range(0, draws, 128):
        size = min(128, draws - batch_start)
        figure_draws = generator.integers(n_figures, size=(size, n_figures))
        denom = counts[figure_draws].sum(axis=1)
        mean = sums.mean(axis=0)
        results["fixed_seed_figure_bootstrap_95"].extend(mean[figure_draws].sum(axis=1) / denom)
        if n_seeds >= 2:
            seed_counts = generator.multinomial(n_seeds, np.full(n_seeds, 1 / n_seeds), size=size)
            avg = seed_counts @ (sums / n_seeds)
            results["fixed_figure_seed_bootstrap_95"].extend(avg.sum(axis=1) / counts.sum())
            results["crossed_seed_figure_bootstrap_95"].extend(
                np.take_along_axis(avg, figure_draws, axis=1).sum(axis=1) / denom)
    return {name: interval(draw_values) for name, draw_values in results.items()}


def rounded(n):
    return round(float(n), 6)


def validation_association(records, hits):
    losses = [record["best_val_loss"] for record in records]
    totals = hits.mean(axis=1)
    if len(losses) < 6 or len(set(losses)) < 2 or len(set(totals)) < 2:
        return None
    return rounded(spearmanr(losses, totals).statistic)


def summarize_study(study, groups, masks):
    result = {key: study[key] for key in ("phase", "arms", "coverage", "unpaired_plan_seeds")}
    pairs = study["pairs"]
    result["complete_pairs"] = len(pairs)
    if not pairs:
        return result
    left = np.stack([row[0][2] for row in pairs.values()])
    right = np.stack([row[1][2] for row in pairs.values()])
    stats = {}
    for band in BANDS:
        mask = masks[band]
        a, b = left[:, mask, 1], right[:, mask, 1]
        delta = b - a
        effects = delta.mean(axis=1)
        stats[band] = {"rows": int(mask.sum()), "unique_figures": len(set(groups[mask])),
                       "left_exact_at_four": rounded(a.mean()), "right_exact_at_four": rounded(b.mean()),
                       "delta": rounded(delta.mean()),
                       "seed_result_counts": {"right_better": int((effects > 0).sum()),
                                              "left_better": int((effects < 0).sum()), "tie": int((effects == 0).sum())},
                       **paired_intervals(delta, groups[mask]),
                       "per_seed_exact_at_four": {seed: [int(x), int(y)] for seed, x, y in
                                                  zip(pairs, a.sum(axis=1), b.sum(axis=1), strict=True)}}
    timings = [tuple(arm[1]["training_seconds"] for arm in pair) for pair in pairs.values()]
    timed = [(a, b) for a, b in timings if a is not None and b is not None]
    result.update(strata=stats, timed_pairs=len(timed),
                  median_training_seconds=[rounded(median(row[i] for row in timed)) for i in range(2)] if timed else None,
                  median_paired_time_ratio=rounded(median(b/a for a,b in timed)) if timed else None,
                  validation_loss_vs_multi_point_exact_spearman=[
                      validation_association([row[i][1] for row in pairs.values()], values[:, masks["multiple"], 1])
                      for i, values in enumerate((left, right))])
    if study["arms"][0].split("-k")[1] != study["arms"][1].split("-k")[1]:
        result["validation_loss_crossover"] = budget_crossover(pairs)
    keys = ("checkpoint_sha256", "predictions_sha256", "params", "best_step")
    result["evidence"] = {seed: [{key: row[1][key] for key in keys} for row in pair] for seed, pair in pairs.items()}
    return result


def audit(evidence, split_path, phases=()):
    test, split = split_evidence(split_path)
    groups, _, masks = strata(test)
    comparisons = [summarize_study(study, groups, masks) for study in collect_studies(evidence, test, split, phases)]
    plans = {name:sha256((evidence/name).read_bytes()).hexdigest()
             for name in (BASE_PLAN, *TOPUPS) if (evidence/name).is_file()}
    return {"plans_sha256": plans, "test_sha256": split["sha256"]["test"], "bootstrap_draws": BOOTSTRAP_DRAWS,
            "scope": "Same-device paired runs. Both seed pairs and normalized figures are resampled in the crossed intervals.",
            "complete_pairs": sum(row["complete_pairs"] for row in comparisons),
            "comparisons": sorted(comparisons, key=lambda row: (row["phase"], row["arms"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--phase", action="append", default=[], choices=("dec17", *TOPUPS.values()))
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, args.phase))
