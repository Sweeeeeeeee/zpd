"""Recheck later paired training receipts against the frozen December difficulty bands."""
import argparse
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median

import numpy as np

from bench.difficulty_analysis import BOOTSTRAP_DRAWS, split_evidence, strata
from bench.difficulty_fleet_horizon import frequency_tiers
from bench.difficulty_fleet_replication import paired_intervals, rounded
from bench.difficulty_fleet_snapshot import checked_studies

FROZEN = Path(__file__).resolve().parents[1] / "results/difficulty/dec23/small-budget-difficulty.json"


def read_snapshot(path, test, split):
    raw = (path / "collected-pairs.json").read_bytes()
    manifest = json.loads(raw)
    studies = {(slot, labels): pairs for slot, labels, pairs in checked_studies(path, manifest, test, split)}
    return manifest, sha256(raw).hexdigest(), studies


def measure(pairs, figures, selected):
    hits = np.asarray([[arm[2][selected, 1] for arm in pair] for pair in pairs.values()])
    left, right = hits[:, 0], hits[:, 1]
    delta = right - left
    means = delta.mean(axis=1)
    return {
        "rows": int(selected.sum()), "figures": len(set(figures[selected])),
        "left": rounded(left.mean()), "right": rounded(right.mean()), "delta": rounded(delta.mean()),
        "gains": int((delta > 0).sum()), "losses": int((delta < 0).sum()),
        "seeds_better": int((means > 0).sum()), "seeds_worse": int((means < 0).sum()),
        "seeds_tied": int((means == 0).sum()),
        **paired_intervals(delta, figures[selected]),
    }


def export_outcomes(path, figures, masks, reference_hits, studies):
    """Release paired outcomes without private logs, task text or model checkpoints."""
    pairs = {seed: pair for study in studies.values() for seed, pair in study.items()}
    seeds = sorted(pairs)
    outcomes = np.stack([pairs[seed][0][2][:, 1] + 2 * pairs[seed][1][2][:, 1] for seed in seeds], axis=1)
    point_bands = np.where(masks["one"], "1", np.where(masks["two"], "2", "3+"))
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["test_row", "figure", "points", "medium_hits", *seeds])
    for i, row in enumerate(outcomes):
        writer.writerow([i, figures[i], point_bands[i], reference_hits[i], *row])
    path.write_bytes(gzip.compress(stream.getvalue().encode(), mtime=0))


def audit(earlier, later, split_path, *, outcomes=None):
    test, split = split_evidence(split_path)
    figures, _, masks = strata(test)
    _, old_hash, old = read_snapshot(earlier, test, split)
    manifest, new_hash, new = read_snapshot(later, test, split)
    prior = json.loads(FROZEN.read_text())
    reference = old["pc8", ("medium-m4-k8", "medium-gated-m4-k8")]
    reference_models = [pair[0] for pair in reference.values()]
    if (old_hash != prior["receipt_plan_sha256"] or split["sha256"]["test"] != prior["test_sha256"]
            or [a[1]["predictions_sha256"] for a in reference_models] != prior["reference"]["predictions_sha256"]):
        raise ValueError("Reference models, test split or snapshot changed")
    old_seeds = {seed for pairs in old.values() for seed in pairs}
    new_seeds = [seed for pairs in new.values() for seed in pairs]
    if old_seeds.intersection(new_seeds) or len(new_seeds) != len(set(new_seeds)):
        raise ValueError("Repeated seed across comparisons")
    counts = [row["eligible_pairs"] for row in manifest["studies"]]
    if sum(counts) != len(new_seeds) or any(row["selected_pairs"] != row["eligible_pairs"]
                                            for row in manifest["studies"]):
        raise ValueError("Incomplete coverage of the eligible pairs")
    reference_hits = np.sum([a[2][:, 1] for a in reference_models], axis=0)
    tiers = frequency_tiers(reference_hits / len(reference_models))
    for name, tier in tiers.items():
        if int((masks["multiple"] & tier).sum()) != prior["difficulty_bands"][f"multiple/{name}"]["rows"]:
            raise ValueError(f"Changed reference band: {name}")
    reports = []
    for (slot, labels), pairs in sorted(new.items()):
        durations = [(a[1]["training_seconds"], b[1]["training_seconds"]) for a, b in pairs.values()]
        ratios = [b / a for a, b in durations if a is not None and b is not None]
        bands = {name: measure(pairs, figures, masks[name]) for name in ("all", "one", "multiple", "three_plus")}
        bands.update({f"multiple/{name}": measure(pairs, figures, masks["multiple"] & tier)
                      for name, tier in tiers.items()})
        reports.append({
            "slot": slot, "arms": labels, "pairs": len(pairs), "timed_pairs": len(ratios),
            "median_paired_training_time_ratio": rounded(median(ratios)) if ratios else None,
            "parameters": [arm[1]["params"] for arm in next(iter(pairs.values()))],
            "bands": bands,
            "predictions": {seed: [arm[1]["predictions_sha256"] for arm in pair] for seed, pair in pairs.items()},
        })
    if outcomes is not None:
        export_outcomes(outcomes, figures, masks, reference_hits, new)
    return {
        "window": [manifest["cutoff"], manifest["collected"]], "phase": manifest["phase"],
        "sampling": manifest["sampling"], "reference_plan_sha256": old_hash, "later_plan_sha256": new_hash,
        "test_sha256": split["sha256"]["test"], "reference_models": len(reference_models),
        "complete_pairs": len(new_seeds), "bootstrap_draws": BOOTSTRAP_DRAWS, "comparisons": reports,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("earlier", "later", "split", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--outcomes", type=Path, help="write the paired outcomes as a gzipped CSV")
    args = parser.parse_args()
    result = audit(args.earlier, args.later, args.split, outcomes=args.outcomes)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
