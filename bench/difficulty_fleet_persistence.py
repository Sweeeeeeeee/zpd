"""Measure how reference misses persist over more independently trained checkpoints."""

import argparse
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from bench.difficulty_analysis import SPLIT, split_evidence, strata
from bench.difficulty_fleet_replication import BANDS, collect_studies, rounded
from bench.latvia.scan import write_json


CHECKPOINT_COUNTS = (1, 2, 4, 8, 16, 32, 64)


def missed_after(hits, checkpoints, chosen):
    """Probability of missing after sampling distinct checkpoints uniformly."""
    missed = np.ones_like(hits, dtype=float)
    for draw in range(chosen):
        missed *= np.maximum(0, checkpoints - hits - draw) / (checkpoints - draw)
    return missed


def repeatability(exact):
    midpoint = len(exact) // 2
    earlier = exact[:midpoint].mean(axis=0)
    later = exact[midpoint:].mean(axis=0)
    spearman = (rounded(spearmanr(earlier, later).statistic)
                if len(np.unique(earlier)) > 1 and len(np.unique(later)) > 1 else None)
    earlier_misses, later_misses = earlier == 0, later == 0
    recovered = earlier_misses & ~later_misses
    return {"earlier_checkpoints": midpoint, "later_checkpoints": len(exact) - midpoint,
            "same_figure_success_rate_spearman": spearman,
            "missed_by_earlier_half": int(earlier_misses.sum()),
            "of_these_matched_by_later_half": int(recovered.sum()),
            "missed_in_both_halves": int((earlier_misses & later_misses).sum())}


def measure(values, masks):
    checkpoints = len(values)
    sizes = sorted({n for n in CHECKPOINT_COUNTS if n <= checkpoints} | {checkpoints})
    output = {}
    for band in BANDS:
        block = values[:, masks[band], :]
        exact = block[:, :, 1]
        hits = exact.sum(axis=0)
        missed = hits == 0
        opening = block[:, :, 6].any(axis=0)
        output[band] = {"rows": len(hits), "missed_by_all": int(missed.sum()),
                        "missed_by_all_with_usable_reference_opening": int((missed & opening).sum()),
                        "expected_fraction_missed": {n: rounded(missed_after(hits, checkpoints, n).mean()) for n in sizes},
                        "seed_halves": repeatability(exact) if checkpoints >= 8 else None}
    return output


def audit(evidence, split_path):
    test, split = split_evidence(split_path)
    _, _, masks = strata(test)
    output = []
    for study in collect_studies(evidence, test, split):
        pairs = study["pairs"]
        if not pairs:
            continue
        seeds = sorted(pairs)
        for i, recipe in enumerate(study["arms"]):
            values = np.stack([pairs[seed][i][2] for seed in seeds])
            output.append({"phase": study["phase"], "contrast": study["arms"], "recipe": recipe,
                           "seeds": seeds, "bands": measure(values, masks)})
    return {"test_sha256": split["sha256"]["test"],
            "scope": "Same held-out figures, independent trained checkpoints at a fixed four-rank budget per checkpoint.",
            "sampling": "Without replacement within each observed recipe; split halves by increasing seed number.",
            "recipes": sorted(output, key=lambda row: (row["phase"], row["contrast"], row["recipe"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split))
