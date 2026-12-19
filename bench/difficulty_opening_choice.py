"""Choose one continuation source using the prompt and saved ordinary beam."""

import argparse
from pathlib import Path

import numpy as np

from bench.difficulty_adaptive_beams import priority, summarize
from bench.difficulty_analysis import ROOT, SPLIT, load, sha256, split_evidence, strata
from bench.difficulty_beam_width import MODELS, read_beam, select
from bench.difficulty_cache_parity import prediction_rows, ranked
from bench.difficulty_persistent_prediction import one_beam
from bench.difficulty_predictability import VISIBLE, features
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.difficulty_staged_routing import openable, seed_sensitivity
from bench.latvia.scan import write_json


def outcome(ordinary, continuation):
    return bool(first_hit({"target": ordinary["target"],
                           "candidates": backfill(ordinary["candidates"], continuation["candidates"])}))


def study(folders, prefixes, split_path):
    test, split = split_evidence(split_path)
    manifest, _ = select(test, split["sha256"]["test"], 256)
    sample = [test[row] for row in manifest["rows"]]
    prefix_manifest = load(prefixes / "retrieved-prefix.json")
    raw = (prefixes / "retrieved-prefix.jsonl.gz").read_bytes()
    if (prefix_manifest["lookup_scope"] != "all prompts with equivalent figures excluded from proposals"
            or prefix_manifest["test_sha256"] != manifest["test_sha256"]
            or prefix_manifest["data_sha256"] != manifest["data_sha256"]
            or prefix_manifest["train_sha256"] != split["sha256"]["train"]
            or prefix_manifest["prefix_sha256"] != sha256(raw)):
        raise ValueError("The retrieval record differs from the frozen prompt-based lookup.")
    neighbors = prediction_rows(raw)
    if any(neighbors[row["i"]]["candidates"] for row in prefix_manifest["neighbors"] if row["same_figure"]):
        raise ValueError("An equivalent training figure supplied an opening.")
    visible, folds, _ = features(sample)
    groups, _, masks = strata(sample)
    digest = np.asarray([int(sha256(line.partition("<aux>")[0].encode()), 16) % 2 == 0 for line in sample])
    training, filters, evidence, checkpoints = {}, {}, {}, set()
    for folder in folders:
        design = load(folder / "design.json")
        if design["test_sha256"] != manifest["test_sha256"]:
            raise ValueError(f"{folder.name} uses a different original split.")
        for model, checkpoint in zip(MODELS, design["checkpoints"], strict=True):
            key = design["seed"], model
            if key in training or checkpoint in checkpoints:
                raise ValueError(f"A training seed and model, or its checkpoint, was reused for {key}.")
            checkpoints.add(checkpoint)
            ordinary, before = read_beam(folder, model, 4, sample, manifest, checkpoint)
            own, own_receipt = read_beam(folder, model, 4, sample, manifest, checkpoint, mode="proposed",
                                         opening_hash=before["predictions_sha256"])
            retrieved, other_receipt = read_beam(folder, model, 4, sample, manifest, checkpoint, mode="retrieved-all",
                                                opening_hash=prefix_manifest["prefix_sha256"])
            use_own, use_retrieved = openable(sample, ordinary, own), openable(sample, neighbors, retrieved)
            differing = np.asarray([x.get("opening") != y.get("opening") for x, y in zip(own, retrieved, strict=True)])
            alternative = use_own & use_retrieved & differing
            identical = use_own & use_retrieved & ~differing
            if any(ranked(own[i]) != ranked(retrieved[i]) for i in np.flatnonzero(identical)):
                raise ValueError(f"Equal openings produced different continuations for {model} in {folder.name}.")
            agreements = []
            for first, other in zip(ordinary, retrieved, strict=True):
                opening = other.get("opening")
                agreements.append(sum(item["finished"] and item["text"].partition(";")[0].strip() == opening
                                      for item in first["candidates"]))
            baseline = np.asarray([bool(first_hit(row)) for row in ordinary], dtype=np.int64)
            own_hits = np.asarray([outcome(a, b) for a, b in zip(ordinary, own, strict=True)], dtype=np.int64)
            retrieved_hits = np.asarray([outcome(a, b) for a, b in zip(ordinary, retrieved, strict=True)], dtype=np.int64)
            input_values = np.column_stack((visible[:, :len(VISIBLE)], one_beam((folder / f"{model}-b4.jsonl.gz").read_bytes()), agreements))
            hits = np.column_stack((np.where(use_own, own_hits, retrieved_hits), np.where(use_retrieved, retrieved_hits, own_hits)))
            training[key] = input_values, hits
            filters[key] = baseline, alternative, use_own, use_retrieved
            evidence[f"{model}-{design['seed']}"] = {"ordinary": before, "model_opening": own_receipt, "retrieved_opening": other_receipt}

    seeds = sorted({seed for seed, _ in training})
    if len(seeds) < 2:
        raise ValueError("Source selection requires two or more training seeds.")
    policies = {name: {} for name in ("model_first", "retrieval_first", "digest", "learned")}
    relative, per_checkpoint = {}, {}
    for (seed, model), (values, hits) in training.items():
        baseline, alternative, use_own, use_retrieved = filters[seed, model]
        included = {key: pair for key, pair in training.items() if key[0] != seed}
        choose_retrieved = priority(included, values, folds) > 0
        label = f"{model}-{seed}"
        eligible = use_own | use_retrieved
        options = {"model_first": hits[:, 0], "retrieval_first": hits[:, 1],
                   "digest": np.where(digest, hits[:, 1], hits[:, 0]),
                   "learned": np.where(choose_retrieved, hits[:, 1], hits[:, 0])}
        for name, result in options.items():
            policies[name][label] = np.column_stack((baseline, result)), eligible
        relative[label] = np.column_stack((options["model_first"], options["learned"])), eligible
        per_checkpoint[label] = {"calls": int(eligible.sum()), "different_available_openings": int(alternative.sum()),
                                 "retrieved_on_different_openings": int((choose_retrieved & alternative).sum())}
    paths = ("bench/difficulty_opening_choice.py", "bench/difficulty_retrieved_continuation.py",
             "bench/difficulty_staged_routing.py", "bench/difficulty_training_neighbors.py")
    return {"sample": manifest, "holdout": "training seed and figure fold", "opening_lookup_sha256": prefix_manifest["prefix_sha256"],
            "scope": "One continuation per eligible input for each policy, with the other opening as a fallback.",
            "source_sha256": {name: sha256((ROOT / name).read_bytes()) for name in paths},
            "evidence": evidence, "selection_counts": per_checkpoint,
            "rates": {name: summarize(plans, groups, masks)["strata"] for name, plans in policies.items()},
            "learned_minus_model_first": seed_sensitivity(relative, seeds, groups, masks, ("one", "multiple"))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, study(args.folders, args.prefixes, args.split))
