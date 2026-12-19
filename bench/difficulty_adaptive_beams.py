"""Measure selective second-beam generation on saved matched predictions."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import PROFILES, SPLIT, archive_models, clustered_samples, interval, kaggle_models, split_evidence, strata
from bench.difficulty_persistent_prediction import one_beam
from bench.difficulty_predictability import FOLDS, VISIBLE, features, fit
from bench.difficulty_proposal_budget import backfill
from bench.difficulty_proposal_predictability import ARCHIVE, PREDICTIONS
from bench.difficulty_windows_batch import STUDIES, load_run, matched
from bench.latvia.scan import write_json


def pair(raw, visible):
    left, right = ([json.loads(line) for line in gzip.decompress(data).splitlines()] for data in raw)
    outcomes = []
    for a, b in zip(left, right, strict=True):
        if a["i"] != b["i"] or a["target"] != b["target"]:
            raise ValueError("The archived beam rows do not match.")
        hit = lambda candidates: any(c["finished"] is True and c["text"] == a["target"] for c in candidates)
        outcomes.append((hit(a["candidates"]), hit(backfill(a["candidates"], b["candidates"]))))
    return np.column_stack((visible, one_beam(raw[0]))), np.asarray(outcomes, dtype=np.int64)


def priority(training, development, folds, excluded=None, *, weights=None):
    """Predict gain minus loss, holding out each figure fold and the evaluated seed."""
    probabilities = np.empty(len(folds))
    for fold in range(FOLDS):
        heldout = folds == fold
        values = np.concatenate([data[~heldout] for seed, (data, _) in training.items() if seed != excluded])
        deltas = np.concatenate([(hit[~heldout, 1] - hit[~heldout, 0]) for seed, (_, hit) in training.items()
                                 if seed != excluded])
        count = len(training) - (excluded is not None)
        sample_weight = np.tile(weights[~heldout], count) if weights is not None else None
        probabilities[heldout] = (fit(values, deltas > 0, development[heldout], sample_weight=sample_weight)
                                  - fit(values, deltas < 0, development[heldout], sample_weight=sample_weight))
    return probabilities


def selected(probabilities, folds, percent):
    result = np.zeros(len(folds), dtype=bool)
    for fold in range(FOLDS):
        rows = np.flatnonzero(folds == fold)
        count = (len(rows) * percent + 99) // 100
        order = np.argsort(-probabilities[rows], kind="stable")
        result[rows[order[:count]]] = True
    return result


def summarize(plans, groups, masks, bands=("all", "one", "multiple", "three_plus")):
    outcomes = np.stack([hits for hits, _ in plans.values()])
    routed = np.stack([row for _, row in plans.values()])
    change = (outcomes[:, :, 1] - outcomes[:, :, 0]) * routed
    result = {"second_beam_calls_per_seed": {seed: int(row.sum()) for seed, (_, row) in plans.items()}, "strata": {}}
    for band in bands:
        include = masks[band]
        baseline = outcomes[:, include, 0]
        delta = change[:, include]
        result["strata"][band] = {"rows_per_seed": int(include.sum()), "mean_baseline": round(float(baseline.mean()), 6),
                                  "mean_routed": round(float((baseline + delta).mean()), 6),
                                  "gains": int((delta > 0).sum()), "losses": int((delta < 0).sum()),
                                  "fixed_seed_figure_bootstrap_95": interval(clustered_samples(change.mean(axis=0), include, groups))}
    return result


def compare(seeds, priorities, weighted, rows, folds, groups, masks):
    arbitrary = np.array([int.from_bytes(sha256(line.partition("<aux>")[0].encode()).digest()[:8], "big")
                          for line in rows], dtype=np.uint64)
    arbitrary = np.argsort(np.argsort(arbitrary, kind="stable"), kind="stable").astype(float)
    report = {}
    for percent in (10, 20, 40, 100):
        schemes = {"hash_order": {seed: arbitrary for seed in seeds},
                   "learned_priority": priorities, "weighted_toward_multi_point": weighted}
        for name, ranking in schemes.items():
            report[f"{percent}%/{name}"] = summarize(
                {seed: (hits, selected(ranking[seed], folds, percent)) for seed, (_, hits) in seeds.items()}, groups, masks)
    return report


def audit(evidence, kaggle_archive, split_path):
    test, split = split_evidence(split_path)
    visible, folds, _ = features(test)
    visible = visible[:, :len(VISIBLE)]
    groups, _, masks = strata(test)
    weights = np.where(masks["multiple"], 4.0, 1.0)
    seeds, arms = STUDIES["activation"]
    windows, digests = {}, {}
    for seed in seeds:
        loaded, raw = [], []
        for arm in arms:
            artifact, = evidence.glob(f"pc*/artifacts/test-d16-activation-{arm}-s{seed}")
            loaded.append(load_run(artifact, arm, seed, test, split))
            raw.append((artifact / PREDICTIONS).read_bytes())
        matched(*loaded, "activation")
        digests[seed] = [row[1]["checkpoint_sha256"] for row in loaded]
        windows[seed] = pair(raw, visible)
    priorities = {seed: priority(windows, data, folds, seed) for seed, (data, _) in windows.items()}
    weighted = {seed: priority(windows, data, folds, seed, weights=weights) for seed, (data, _) in windows.items()}
    result = {"test_sha256": split["sha256"]["test"], "windows_checkpoints": digests,
              "reference_training_weights": {"one": 1, "multiple": 4},
              "windows": compare(windows, priorities, weighted, test, folds, groups, masks)}

    test_hash = split["sha256"]["test"]
    archives = {2: pair([(ARCHIVE / profile / PREDICTIONS).read_bytes() for profile in PROFILES], visible)}
    old = {(seed, name): receipt["checkpoint_sha256"] for name, seed, receipt, _ in archive_models(test, test_hash)
           if name in PROFILES}
    old.update({(seed, name): receipt["checkpoint_sha256"] for name, seed, receipt, _ in
                kaggle_models(test, test_hash, kaggle_archive)})
    if set(old.values()) & {digest for pair_hashes in digests.values() for digest in pair_hashes}:
        raise ValueError("Archived Kaggle checkpoints overlap the Windows training pairs.")
    with ZipFile(kaggle_archive) as bundle:
        archives[11] = pair([bundle.read(f"{profile}/{PREDICTIONS}") for profile in PROFILES], visible)
    priorities = {seed: priority(windows, data, folds) for seed, (data, _) in archives.items()}
    weighted = {seed: priority(windows, data, folds, weights=weights) for seed, (data, _) in archives.items()}
    result.update(kaggle_checkpoints={f"{name}-s{seed}": digest for (seed, name), digest in old.items()},
                  kaggle=compare(archives, priorities, weighted, test, folds, groups, masks))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("kaggle_archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.kaggle_archive, args.split))


if __name__ == "__main__":
    main()
