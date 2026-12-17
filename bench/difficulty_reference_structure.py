"""Describe held-out exact matching by dependencies within the reference construction."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import PROFILES, SPLIT, archive_models, clustered_samples, interval, kaggle_models, split_evidence, strata
from bench.difficulty_equivalent_proposals import notation_keys, windows_runs
from bench.latvia.scan import write_json
from geo_lm.tokenizer import pretokenize


def reference_structure(line):
    prompt, reference = line.split("<aux>", 1)
    parsed = notation_keys(prompt, reference)
    if parsed is None:
        return None
    depth = {}
    for declared, facts in parsed[0]:
        parents = {point for _, points in facts for point in points if point in depth}
        layer = 1 + max((depth[point] for point in parents), default=0)
        depth.update(dict.fromkeys(declared, layer))
    return len(depth), max(depth.values())


def compact_rate(values, mask):
    return round(float(values[mask].mean()), 6) if mask.any() else None


def describe(checkpoints, groups, partitions, lengths):
    scores = np.stack([hits for _, hits in checkpoints]).astype(bool)
    average = scores.mean(axis=0)
    persistent = ~scores.any(axis=0)
    return {"checkpoints": [checksum for checksum, _ in checkpoints], "categories": {
        name: {"rows": int(mask.sum()), "figures": int(np.unique(groups[mask]).size),
               "median_target_tokens": float(np.median(lengths[mask])) if mask.any() else None,
               "checkpoint_row_combinations": int(mask.sum() * len(scores)),
               "mean_exact_at_four": compact_rate(average, mask),
               "fixed_checkpoint_figure_bootstrap_95":
                   interval(clustered_samples(average, mask, groups)) if mask.any() else None,
               "missed_by_every_checkpoint": int((persistent & mask).sum()),
               "missed_by_every_checkpoint_rate": compact_rate(persistent, mask)}
        for name, mask in partitions.items()}}


def standardize(checkpoints, cells):
    accuracy = np.stack([hits for _, hits in checkpoints]).mean(axis=0)
    rows = []
    for band, length, independent, dependent in cells:
        rows.append({"prompt_band": band, "target_tokens": length,
                     "independent_rows": int(independent.sum()), "dependent_rows": int(dependent.sum()),
                     "independent_rate": compact_rate(accuracy, independent),
                     "dependent_rate": compact_rate(accuracy, dependent)})
    weights = [row["dependent_rows"] for row in rows]
    return {"shared_cells": rows, "dependent_rows": sum(weights),
            "standardized_independent_rate": round(float(np.average([row["independent_rate"] for row in rows], weights=weights)), 6),
            "dependent_rate": round(float(np.average([row["dependent_rate"] for row in rows], weights=weights)), 6)}


def audit(evidence, kaggle_archive, split_path):
    test, split = split_evidence(split_path)
    groups, _, bands = strata(test)
    structures = [reference_structure(line) for line in test]
    lengths = np.asarray([len(pretokenize(line.split("<aux>", 1)[1])) + 1 for line in test])
    size = np.asarray([item[0] if item else 0 for item in structures])
    depth = np.asarray([item[1] if item else 0 for item in structures])
    covered = size > 0
    partitions = {"one_point": size == 1, "two_points_depth_one": (size == 2) & (depth == 1),
                  "two_points_depth_two": (size == 2) & (depth == 2),
                  "three_plus_depth_one": (size >= 3) & (depth == 1),
                  "three_plus_depth_two": (size >= 3) & (depth == 2),
                  "three_plus_depth_three_or_more": (size >= 3) & (depth >= 3),
                  "unsupported_reference": ~covered}
    # Compare both structures on the common target-length range, retaining the two prompt bands.
    independent, dependent = (partitions[name] for name in ("two_points_depth_one", "two_points_depth_two"))
    if not independent.any() or not dependent.any():
        raise ValueError("Two-point reference structure groups are missing.")
    overlap = set(lengths[independent]) & set(lengths[dependent])
    common = np.isin(lengths, sorted(overlap))
    cells = []
    for name in ("short", "long"):
        partitions[f"two_independent_common_target_{name}_prompt"] = independent & common & bands[name]
        partitions[f"two_dependent_common_target_{name}_prompt"] = dependent & common & bands[name]
        for length in sorted(overlap):
            mask = bands[name] & (lengths == length)
            left, right = independent & mask, dependent & mask
            if left.any() and right.any():
                cells.append((name, int(length), left, right))
    if not cells:
        raise ValueError("Two-point reference structure groups have no shared length cells.")
    data_hash = split["sha256"]["test"]
    windows = [(receipt["checkpoint_sha256"], hits[:, 1]) for _, receipt, hits in windows_runs(evidence, test, split)]
    cloud = [*(row for row in archive_models(test, data_hash) if row[0] in PROFILES),
             *kaggle_models(test, data_hash, kaggle_archive)]
    if {(profile, seed) for profile, seed, _, _ in cloud} != {(profile, seed) for profile in PROFILES for seed in (2, 11)}:
        raise ValueError("Expected the two archived matched Kaggle pairs.")
    kaggle = [(receipt["checkpoint_sha256"], hits[:, 1]) for _, _, receipt, hits in cloud]
    return {"test_sha256": data_hash, "rows": len(test), "references_parsed": int(covered.sum()),
            "reference_points_and_dependency_depth": {f"{count}:{layer}": rows for (count, layer), rows in
                                                       sorted(Counter(zip(size[covered], depth[covered])).items())},
            "shared_target_lengths_in_tokens_including_eos": [int(length) for length in sorted(overlap)],
            "windows": describe(windows, groups, partitions, lengths) | {"length_standardized": standardize(windows, cells)},
            "kaggle": describe(kaggle, groups, partitions, lengths) | {"length_standardized": standardize(kaggle, cells)}}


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
