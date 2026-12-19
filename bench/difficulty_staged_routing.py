"""Allocate continuation decoding using only the initial prompt and beam."""

import argparse
from pathlib import Path

import numpy as np

from bench.difficulty_adaptive_beams import priority, selected, summarize
from bench.difficulty_analysis import SPLIT, load, sha256, split_evidence, strata
from bench.difficulty_beam_width import MODELS, read_beam, select
from bench.difficulty_fleet_horizon import REFERENCE, frequency_tiers
from bench.difficulty_fleet_replication import collect_studies, paired_intervals
from bench.difficulty_persistent_prediction import one_beam
from bench.difficulty_predictability import VISIBLE, features
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.latvia.scan import write_json
from pipeline.translate import first_translatable_opening


def openable(sample, baseline, continued):
    eligible = []
    for text, first, second in zip(sample, baseline, continued, strict=True):
        problem = text.partition("<aux>")[0].partition("?")[0]
        points = {point: point for clause in problem.split(";") for point in clause.partition(":")[0].split()}
        opening = first_translatable_opening(first["candidates"], points)
        reason = second.get("reason")
        if reason == "prompt_too_long":
            if opening is None:
                raise ValueError(f"Continuation row {first['i']} is too long without an opening.")
        elif second.get("opening") != opening or (opening is None) != (reason == "no_opening"):
            raise ValueError(f"Continuation row {first['i']} differs from its first usable opening.")
        eligible.append(opening is not None and reason != "prompt_too_long")
    return np.asarray(eligible, dtype=bool)


def matched_budget(scores, folds, percent, eligible):
    choice = np.zeros(len(folds), dtype=bool)
    for fold in np.unique(folds):
        block = folds == fold
        count = (int(block.sum()) * percent + 99) // 100
        candidates = np.flatnonzero(block & eligible)
        order = np.argsort(-scores[candidates], kind="stable")
        choice[candidates[order[:count]]] = True
    return choice


def prioritize_ordinary(ordinary, continuation):
    primary = backfill(ordinary, [], 3)
    return backfill([*primary, *continuation, *ordinary], [])


def seed_sensitivity(plans, seeds, groups, masks, bands):
    deltas = []
    for seed in seeds:
        seed_plans = [plans[f"{model}-{seed}"] for model in MODELS]
        changes = [(hits[:, 1] - hits[:, 0]) * selected_rows for hits, selected_rows in seed_plans]
        deltas.append(np.mean(changes, axis=0))
    values = np.asarray(deltas)
    return {band: {"mean_delta_by_seed": dict(zip(seeds, values[:, masks[band]].mean(axis=1).round(6).tolist(), strict=True)),
                   **paired_intervals(values[:, masks[band]], groups[masks[band]])} for band in bands}


def study(folders, split_path, per_band, fleet_evidence=None):
    test, split = split_evidence(split_path)
    manifest, _ = select(test, split["sha256"]["test"], per_band)
    sample = [test[row] for row in manifest["rows"]]
    visible, folds, _ = features(sample)
    groups, _, masks = strata(sample)
    if len(set(groups)) != len(sample):
        raise ValueError("The study must hold out entire figures.")
    hashes = [sha256(row.partition("<aux>")[0].encode()) for row in sample]
    hash_order = np.argsort(np.argsort(hashes, kind="stable"), kind="stable")
    measurements, evidence, eligibility, three_ordinary = {}, {}, {}, {}
    for folder in folders:
        design = load(folder / "design.json")
        if design["test_sha256"] != manifest["test_sha256"]:
            raise ValueError(f"{folder.name} uses a different original split.")
        for model, checkpoint in zip(MODELS, design["checkpoints"], strict=True):
            baseline, before = read_beam(folder, model, 4, sample, manifest, checkpoint)
            continued, after = read_beam(folder, model, 4, sample, manifest, checkpoint, mode="proposed",
                                         opening_hash=before["predictions_sha256"])
            values = np.column_stack((visible[:, :len(VISIBLE)], one_beam((folder / f"{model}-b4.jsonl.gz").read_bytes())))
            hits = np.asarray([(bool(first_hit(a)), bool(first_hit({"target": a["target"],
                                "candidates": backfill(a["candidates"], b["candidates"])})))
                               for a, b in zip(baseline, continued, strict=True)], dtype=np.int64)
            key = design["seed"], model
            if key in measurements:
                raise ValueError(f"Duplicate training seed and model {key}.")
            measurements[key] = values, hits
            eligibility[key] = openable(sample, baseline, continued)
            safer = [bool(first_hit({"target": a["target"],
                                    "candidates": prioritize_ordinary(a["candidates"], b["candidates"])}))
                     for a, b in zip(baseline, continued, strict=True)]
            three_ordinary[key] = np.column_stack((hits[:, 0], np.asarray(safer, dtype=np.int64)))
            evidence[f"{model}-{design['seed']}"] = {"first": before, "continuation": after}

    difficulty = None
    if fleet_evidence is not None:
        reference, = (study for study in collect_studies(fleet_evidence, test, split, phases=("dec17",))
                      if study["arms"] == REFERENCE and study["pairs"])
        evaluated = {row["first"]["checkpoint_sha256"] for row in evidence.values()}
        candidates = [left for left, _ in reference["pairs"].values()]
        independent = [row for row in candidates if row[1]["checkpoint_sha256"] not in evaluated]
        if not independent:
            raise ValueError("No independent reference checkpoints remain for the difficulty tiers.")
        frequency = np.mean([values[manifest["rows"], 1] for _, _, values in independent], axis=0)
        difficulty = {"reference_recipe": REFERENCE[0], "reference_models": len(independent),
                      "excluded_evaluated_models": len(candidates) - len(independent),
                      "reference_predictions_sha256": [receipt["predictions_sha256"] for _, receipt, _ in independent]}
        for name, tier in frequency_tiers(frequency).items():
            subset = masks["multiple"] & tier
            if subset.any():
                masks[f"multiple/{name}"] = subset
    report_bands = ("all", "one", "multiple", "three_plus", *(name for name in masks if name.startswith("multiple/")))

    seeds = sorted({seed for seed, _ in measurements})
    multiple_seeds = len(seeds) > 1
    rankings = {}
    for key, (values, _) in measurements.items():
        included = {k: item for k, item in measurements.items() if k[0] != key[0]} if multiple_seeds else {
            k: item for k, item in measurements.items() if k != key}
        rankings[key] = priority(included, values, folds)
    budgets, matched_budgets = {}, {}
    # Prompt length is the first visible feature. Use digest order to break ties.
    length_order = np.lexsort((hash_order, visible[:, 0]))
    length_ranks = np.argsort(length_order, kind="stable")
    for percent in (20, 40, 100):
        learned, fixed, differences = {}, {}, {}
        real_plans = {name: {} for name in ("learned", "digest", "longest_prompt", "learned_three_ordinary")}
        real_differences = {name: {} for name in ("digest", "longest_prompt")}
        fixed_choice = selected(hash_order, folds, percent)
        for (seed, model), (_, hits) in measurements.items():
            key = f"{model}-{seed}"
            learned_choice = selected(rankings[seed, model], folds, percent)
            learned[key], fixed[key] = (hits, learned_choice), (hits, fixed_choice)
            before, delta = hits[:, 0], hits[:, 1] - hits[:, 0]
            differences[key] = (np.column_stack((before + delta * fixed_choice, before + delta * learned_choice)),
                                np.ones(len(sample), dtype=bool))
            scores = {"learned": rankings[seed, model], "digest": hash_order, "longest_prompt": length_ranks}
            choices = {name: matched_budget(score, folds, percent, eligibility[seed, model]) for name, score in scores.items()}
            for name, choice in choices.items():
                real_plans[name][key] = hits, choice
            real_plans["learned_three_ordinary"][key] = three_ordinary[seed, model], choices["learned"]
            for name, plans in real_differences.items():
                values = np.column_stack((before + delta * choices[name], before + delta * choices["learned"]))
                plans[key] = values, np.ones(len(sample), dtype=bool)
        budgets[f"{percent}%/learned"] = summarize(learned, groups, masks)
        budgets[f"{percent}%/fixed_hash"] = summarize(fixed, groups, masks)
        budgets[f"{percent}%/learned_minus_fixed_hash"] = summarize(differences, groups, masks)["strata"]
        matched_budgets[f"{percent}%"] = {**{name: summarize(plans, groups, masks, report_bands)
                                             for name, plans in real_plans.items()},
                                         **{f"learned_minus_{name}": summarize(plans, groups, masks, report_bands)["strata"]
                                            for name, plans in real_differences.items()}}
        if percent == 40 and multiple_seeds:
            matched_budgets[f"{percent}%"]["seed_and_figure_sensitivity"] = {
                "learned_minus_ordinary": seed_sensitivity(real_plans["learned"], seeds, groups, masks, report_bands),
                **{f"learned_minus_{name}": seed_sensitivity(plans, seeds, groups, masks, report_bands)
                   for name, plans in real_differences.items()},
            }
    checkpoint_outcomes = {f"{model}-{seed}": {band: hits[masks[band]].sum(axis=0).tolist() for band in ("one", "multiple")}
                           for (seed, model), (_, hits) in measurements.items()}
    return {"sample": manifest, "holdout": "training seed and figure fold" if multiple_seeds else "model and figure fold",
            "evidence": evidence, "checkpoint_hits_before_and_after_continuation": checkpoint_outcomes, "results": budgets,
            "eligible_figures": {f"{model}-{seed}": int(values.sum()) for (seed, model), values in eligibility.items()},
            "matched_decoder_calls": matched_budgets, "difficulty_reference": difficulty}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--per-band", type=int, default=256)
    parser.add_argument("--fleet-evidence", type=Path, help="stratify multi-point rows using independent fleet checkpoints")
    args = parser.parse_args()
    if args.per_band < 1:
        parser.error("Require a positive sample size per band.")
    write_json(args.output, study(args.folders, args.split, args.per_band, args.fleet_evidence))
