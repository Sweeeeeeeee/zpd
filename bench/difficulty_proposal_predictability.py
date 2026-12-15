"""Measure whether generated proposals can signal a likely reference miss."""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import PROFILES, ROOT, SPLIT, archive_models, kaggle_models, split_evidence
from bench.difficulty_predictability import FOLDS, VISIBLE, features, fit, miss, scores
from bench.latvia.scan import write_json

PREDICTIONS = "test-predictions.jsonl.gz"
ARCHIVE = ROOT / "results/compare-cloud/dec09-t4-training"
CANDIDATE_FEATURES = ("agree_at_rank_one", "complete_set_overlap", "distinct_completed", "completed",
                      "translatable", "mean_proposal_points", "range_proposal_points")


def point_count(candidate):
    return sum(len(clause.partition(":")[0].split()) for clause in candidate.split(";") if ":" in clause)


def proposal_features(read):
    """Derived only from model predictions, independently of the provided answer."""
    records = [[json.loads(line)["candidates"] for line in gzip.decompress(read(f"{profile}/{PREDICTIONS}")).splitlines()]
               for profile in PROFILES]
    result = []
    for left, right in zip(*records, strict=True):
        completed = [item for item in (*left, *right) if item["finished"]]
        guesses = [{item["text"] for item in arm if item["finished"]} for arm in (left, right)]
        union = guesses[0] | guesses[1]
        top = [arm[0]["text"] if arm and arm[0]["finished"] else None for arm in (left, right)]
        points = [point_count(item["text"]) for item in completed]
        result.append([top[0] is not None and top[0] == top[1],
                       len(guesses[0] & guesses[1]) / len(union) if union else 0,
                       len(union), len(completed), sum(item["translatable"] for item in completed),
                       np.mean(points) if points else 0, max(points) - min(points) if points else 0])
    return np.asarray(result, dtype=float)


def routed(outcomes, probabilities, folds):
    selected = 0
    found = 0
    for fold in range(FOLDS):
        candidates = np.flatnonzero(folds == fold)
        count = (len(candidates) + 4) // 5
        top = np.argsort(-probabilities[candidates], kind="stable")[:count]
        found += int(outcomes[candidates[top]].sum())
        selected += count
    return {"selected_rows": selected, "selected_joint_misses": found,
            "fraction_of_joint_misses_selected": round(found / int(outcomes.sum()), 6)}


def evaluate(values, folds, primary, replicate, proposal_values, replicate_values):
    sets = {"input_only": (values, values), "proposals_only": (proposal_values, replicate_values),
            "input_and_proposals": (np.column_stack((values, proposal_values)),
                                    None if replicate_values is None else np.column_stack((values, replicate_values)))}
    report = {}
    for name, (original, transfer) in sets.items():
        out = np.zeros(len(primary))
        new = np.zeros(len(primary))
        for fold in range(FOLDS):
            heldout = folds == fold
            train = ~heldout
            out[heldout] = fit(original[train], primary[train], original[heldout])
            if replicate is not None:
                new[heldout] = fit(original[train], primary[train], transfer[heldout])
        report[name] = {"seed2_out_of_fold": {**scores(primary, out, folds), **routed(primary, out, folds)}}
        if replicate is not None:
            report[name]["seed11_same_figures"] = {**scores(replicate, new, folds), **routed(replicate, new, folds)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-evidence", type=Path)
    args = parser.parse_args()
    test, split = split_evidence(args.split)
    data_hash = split["sha256"]["test"]
    primary = miss(list(archive_models(test, data_hash)), 2)
    if primary is None:
        raise ValueError("The matched seed-2 pair is required")
    proposal_values = proposal_features(lambda name: (ARCHIVE / name).read_bytes())
    replicate = replicate_values = None
    if args.kaggle_evidence:
        replicate = miss(list(kaggle_models(test, data_hash, args.kaggle_evidence)), 11)
        if replicate is not None:
            with ZipFile(args.kaggle_evidence) as evidence:
                replicate_values = proposal_features(evidence.read)
    values, folds, _ = features(test)
    report = evaluate(values[:, :len(VISIBLE)], folds, primary, replicate, proposal_values, replicate_values)
    write_json(args.output, {"test_sha256": data_hash, "candidate_features": CANDIDATE_FEATURES,
                            "joint_misses_seed2": int(primary.sum()),
                            "joint_misses_seed11": None if replicate is None else int(replicate.sum()), "models": report})


if __name__ == "__main__":
    main()
