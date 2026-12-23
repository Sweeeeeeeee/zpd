"""Audit recent SS2 pairs against the frozen figure split."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import BOOTSTRAP_DRAWS, split_evidence, strata
from bench.difficulty_fleet_followup import checked_pair, read_arm
from bench.difficulty_fleet_horizon import frequency_tiers
from bench.difficulty_fleet_replication import paired_intervals, planned_pairs, summarize_study


def checked_studies(evidence, manifest, test, split):
    cohorts = defaultdict(list)
    for row in manifest["studies"]:
        cohorts[row["slot"]].extend(row["jobs"])
    for slot, jobs in sorted(cohorts.items()):
        planned, unpaired = planned_pairs(jobs)
        if unpaired:
            raise ValueError(f"{slot}: unpaired seeds ({unpaired}) in complete-pair snapshot")
        for labels, arm_plan in sorted(planned.items()):
            observed = {}
            for seed, pair in arm_plan.items():
                arms = [read_arm(evidence / slot / "artifacts", train, evaluation, test, split)
                        for train, evaluation in pair]
                if any(arm is None for arm in arms):
                    raise ValueError(f"{slot}/{seed}: paired receipt incomplete")
                checked_pair(*arms, [train for train, _ in pair])
                observed[seed] = arms
            yield slot, labels, observed


def audit(evidence, split_path):
    manifest_path = evidence / "collected-pairs.json"
    manifest = json.loads(manifest_path.read_text())
    test, split = split_evidence(split_path)
    figures, _, masks = strata(test)
    reports = []
    for slot, labels, observed in checked_studies(evidence, manifest, test, split):
        report = summarize_study({"phase": manifest.get("phase", "dec20–23 receipt snapshot"), "arms": labels,
                                  "coverage": {"complete": len(observed)}, "unpaired_plan_seeds": 0,
                                  "pairs": observed}, figures, masks)
        report["slot"] = slot
        reports.append(report)
    sampling_counts = [{key: value for key, value in row.items() if key != "jobs"}
                       for row in manifest["studies"]]
    data = {"scope": "Completed pairs only, matched within the same worker. Selection by ascending seed per phase and contrast.",
            "collected": manifest["collected"], "cutoff": manifest["cutoff"],
            "sampling": manifest["sampling"], "receipt_plan_sha256": sha256(manifest_path.read_bytes()).hexdigest(),
            "test_sha256": split["sha256"]["test"], "bootstrap_draws": BOOTSTRAP_DRAWS,
            "sampling_counts": sampling_counts, "complete_pairs": sum(r["complete_pairs"] for r in reports),
            "comparisons": reports}
    return data


def audit_small_difficulty(evidence, split_path):
    """Measure Small's budget effect by difficulty tiers from separate Medium models."""
    manifest = (evidence / "collected-pairs.json").read_bytes()
    test, split = split_evidence(split_path)
    figures, _, masks = strata(test)
    studies = {(slot, labels): pairs for slot, labels, pairs in checked_studies(evidence, json.loads(manifest), test, split)}
    reference_pairs = studies["pc8", ("medium-m4-k8", "medium-gated-m4-k8")]
    target_pairs = studies["pc2", ("small-m8-k6", "small-m8-k10")]
    standard = [left for left, _ in reference_pairs.values()]
    frequency = np.mean([values[:, 1] for _, _, values in standard], axis=0)
    arms = np.asarray([[arm[2][:, 1] for arm in pair] for pair in target_pairs.values()])
    before, after = arms[:, 0], arms[:, 1]
    delta = after - before
    effects = {}
    for name in ("multiple", "three_plus"):
        for tier, membership in frequency_tiers(frequency).items():
            included = masks[name] & membership
            if not included.any():
                continue
            changes = delta[:, included]
            effects[f"{name}/{tier}"] = {
                "rows": int(included.sum()),
                "unique_figures": len(set(figures[included])),
                "left_match": round(float(before[:, included].mean()), 6),
                "right_match": round(float(after[:, included].mean()), 6),
                "delta": round(float(changes.mean()), 6),
                "gains": int((changes > 0).sum()),
                "losses": int((changes < 0).sum()),
                **paired_intervals(changes, figures[included]),
            }
    return {
        "receipt_plan_sha256": sha256(manifest).hexdigest(),
        "test_sha256": split["sha256"]["test"],
        "reference": {"worker": "o3", "recipe": "medium-m4-k8", "models": len(standard),
                      "predictions_sha256": [receipt["predictions_sha256"] for _, receipt, _ in standard]},
        "target": {"worker": "o8", "recipes": ["small-m8-k6", "small-m8-k10"], "pairs": len(target_pairs)},
        "difficulty_bands": effects,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("split", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--small-difficulty", action="store_true", help="compare Small budgets by separate Medium difficulty tiers")
    args = parser.parse_args()
    analyze = audit_small_difficulty if args.small_difficulty else audit
    report = analyze(args.evidence, args.split)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
