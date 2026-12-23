"""Audit recent SS2 pairs against the frozen figure split."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from bench.difficulty_analysis import BOOTSTRAP_DRAWS, split_evidence, strata
from bench.difficulty_fleet_followup import checked_pair, read_arm
from bench.difficulty_fleet_replication import planned_pairs, summarize_study


def audit(evidence, split_path):
    manifest_path = evidence / "collected-pairs.json"
    manifest = json.loads(manifest_path.read_text())
    test, split = split_evidence(split_path)
    figures, _, masks = strata(test)
    cohorts = defaultdict(list)
    for row in manifest["studies"]:
        cohorts[row["slot"]].extend(row["jobs"])
    reports = []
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
            report = summarize_study({"phase": manifest.get("phase", "dec20–23 receipt snapshot"), "arms": labels,
                                      "coverage": {"complete": len(observed)}, "unpaired_plan_seeds": unpaired,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("split", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = audit(args.evidence, args.split)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
