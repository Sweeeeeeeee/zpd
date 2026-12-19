"""Locate training gains by reference difficulty from a separate worker."""

import argparse
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import SPLIT, split_evidence, strata
from bench.difficulty_fleet_replication import collect_studies, paired_intervals
from bench.latvia.scan import write_json


REFERENCE = ("medium-m4-k10", "medium-gated-m4-k10")
CONTRASTS = (
    ("large-m8-k6", "large-m8-k10"),
    ("medium-gated-m4-k6", "medium-gated-m4-k10"),
    ("small-m4-k10", "medium-gated-m4-k10"),
    ("small-m4-k10", "small-m8-k10"),
)


def retrieval_by_band(test, split_path, masks):
    from bench.difficulty_analysis import reference_format, sha256
    from bench.difficulty_equivalent_proposals import notation_keys
    from bench.difficulty_training_neighbors import matches, neighbors, retrieved_auxiliary
    from datagen.audit_genesisgeo_split import example_keys

    train_bytes = (split_path / "train.txt").read_bytes()
    train = [example_keys(line) for line in train_bytes.decode().splitlines()]
    selected = np.flatnonzero(np.logical_or.reduce([mask for band, mask in masks.items() if band.startswith("multiple/")]))
    neighbors_for_rows, _ = neighbors(train, [example_keys(test[i]) for i in selected], symmetric_figure_audit=True)
    hits = np.zeros(len(test), dtype=bool)
    equivalent = np.zeros(len(test), dtype=bool)
    for row, neighbor in zip(selected, neighbors_for_rows, strict=True):
        equivalent[row] = neighbor["same_figure_with_symmetric_arguments"]
        index = neighbor["training_row"]
        if index is None:
            continue
        prompt, reference = test[row].split("<aux>", 1)
        proposal = retrieved_auxiliary(prompt, train[index][3][1])
        hits[row] = matches(prompt, proposal, reference_format(reference), notation_keys(prompt, reference))
    return {"training_sha256": sha256(train_bytes), "training_rows": len(train),
            "multi_point_bands": {band: {"rows": int(mask.sum()), "retrieved_matches": int((mask & hits).sum()),
                                       "retrieved_matches_on_distinct_figures": int((mask & hits & ~equivalent).sum()),
                                       "reordered_or_symmetric_neighbors": int((mask & equivalent).sum())}
                                  for band, mask in masks.items() if band.startswith("multiple/")}}


def audit(evidence, split_path, *, retrieval=False):
    test, split = split_evidence(split_path)
    groups, _, strata_masks = strata(test)
    studies = [study for study in collect_studies(evidence, test, split)
               if study["phase"] == "dec17" and study["pairs"]]
    reference, = [study for study in studies if study["arms"] == REFERENCE]
    standard = [left for left, _ in reference["pairs"].values()]
    frequency = np.mean([values[:, 1] for _, _, values in standard], axis=0)
    tiers = {"zero": frequency == 0, "up_to_third": (frequency > 0) & (frequency <= 1 / 3),
             "up_to_two_thirds": (frequency > 1 / 3) & (frequency <= 2 / 3), "over_two_thirds": frequency > 2 / 3}
    masks = {f"{band}/{tier}": strata_masks[band] & included
             for band in ("one", "multiple") for tier, included in tiers.items()}
    comparisons = []
    for study in studies:
        if study["arms"] not in CONTRASTS:
            continue
        if study["slot"] == reference["slot"]:
            raise ValueError(f"Difficulty and evaluation must be measured on different devices for {study['arms']}.")
        arms = np.asarray([[arm[2][:, 1] for arm in pair] for pair in study["pairs"].values()])
        before, after = arms[:, 0], arms[:, 1]
        delta = after - before
        effects = {band: {"rows": int(included.sum()), "unique_figures": len(set(groups[included])),
                          "left_match": float(before[:, included].mean()), "right_match": float(after[:, included].mean()),
                          "mean_change": float(delta[:, included].mean()),
                          "new_matches": int((delta[:, included] > 0).sum()),
                          "lost_matches": int((delta[:, included] < 0).sum()),
                          "references_matched_by_any_left": int(before[:, included].any(axis=0).sum()),
                          "references_matched_by_any_right": int(after[:, included].any(axis=0).sum()),
                          "references_matched_only_by_right": int((after[:, included].any(axis=0)
                                                                   & ~before[:, included].any(axis=0)).sum()),
                          **paired_intervals(delta[:, included], groups[included])}
                   for band, included in masks.items() if included.any()}
        comparisons.append({"arms": study["arms"], "pairs": len(study["pairs"]), "difficulty_bands": effects})
    result = {"test_sha256": split["sha256"]["test"], "reference_models": len(standard),
              "reference_predictions_sha256": [receipt["predictions_sha256"] for _, receipt, _ in standard],
              "reference_recipe": REFERENCE[0], "difficulty": "Empirical matching frequency on the same held-out figures, on a separate worker",
              "comparisons": comparisons}
    if retrieval:
        retrieval_result = retrieval_by_band(test, split_path, masks)
        if retrieval_result["training_sha256"] != split["sha256"]["train"]:
            raise ValueError("Training input changed during the retrieval study.")
        result["training_neighbor_replay"] = retrieval_result
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--retrieval", action="store_true", help="compare one training-set neighbor on multi-point difficulty bands")
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, retrieval=args.retrieval))
