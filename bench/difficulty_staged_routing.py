"""Allocate continuation decoding using only the initial prompt and beam."""

import argparse
from pathlib import Path

import numpy as np

from bench.difficulty_adaptive_beams import priority, selected, summarize
from bench.difficulty_analysis import SPLIT, load, sha256, split_evidence, strata
from bench.difficulty_beam_width import MODELS, read_beam, select
from bench.difficulty_persistent_prediction import one_beam
from bench.difficulty_predictability import VISIBLE, features
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.latvia.scan import write_json


def study(folders, split_path, per_band):
    test, split = split_evidence(split_path)
    manifest, _ = select(test, split["sha256"]["test"], per_band)
    sample = [test[row] for row in manifest["rows"]]
    visible, folds, _ = features(sample)
    groups, _, masks = strata(sample)
    if len(set(groups)) != len(sample):
        raise ValueError("The study must hold out entire figures.")
    hashes = [sha256(row.partition("<aux>")[0].encode()) for row in sample]
    hash_order = np.argsort(np.argsort(hashes, kind="stable"), kind="stable")
    measurements, evidence = {}, {}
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
            evidence[f"{model}-{design['seed']}"] = {"first": before, "continuation": after}

    multiple_seeds = len(folders) > 1
    rankings = {}
    for key, (values, _) in measurements.items():
        included = {k: item for k, item in measurements.items() if k[0] != key[0]} if multiple_seeds else {
            k: item for k, item in measurements.items() if k != key}
        rankings[key] = priority(included, values, folds)
    budgets = {}
    for percent in (20, 40, 100):
        learned, fixed, differences = {}, {}, {}
        fixed_choice = selected(hash_order, folds, percent)
        for (seed, model), (_, hits) in measurements.items():
            key = f"{model}-{seed}"
            learned_choice = selected(rankings[seed, model], folds, percent)
            learned[key], fixed[key] = (hits, learned_choice), (hits, fixed_choice)
            before, delta = hits[:, 0], hits[:, 1] - hits[:, 0]
            differences[key] = (np.column_stack((before + delta * fixed_choice, before + delta * learned_choice)),
                                np.ones(len(sample), dtype=bool))
        budgets[f"{percent}%/learned"] = summarize(learned, groups, masks)
        budgets[f"{percent}%/fixed_hash"] = summarize(fixed, groups, masks)
        budgets[f"{percent}%/learned_minus_fixed_hash"] = summarize(differences, groups, masks)["strata"]
    return {"sample": manifest, "holdout": "training seed and figure fold" if multiple_seeds else "model and figure fold",
            "evidence": evidence, "results": budgets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--per-band", type=int, default=256)
    args = parser.parse_args()
    if args.per_band < 1:
        parser.error("Require a positive sample size per band.")
    write_json(args.output, study(args.folders, args.split, args.per_band))
