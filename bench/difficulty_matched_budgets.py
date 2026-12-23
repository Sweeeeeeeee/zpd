"""Audit the same three training budgets on each completed matched seed."""

import argparse
from collections import Counter
import json
from pathlib import Path

from bench.difficulty_analysis import BOOTSTRAP_DRAWS, split_evidence, strata
from bench.difficulty_fleet_followup import arm_name, checked_pair, read_arm
from bench.difficulty_fleet_replication import summarize_study


BUDGETS = (6000, 8000, 10000)


def read_json(path):
    return json.loads(path.read_bytes())


def index_jobs(jobs):
    return ({job["id"]: job for job in jobs if job["kind"] == "train"},
            {job["after"]: job for job in jobs if job["kind"] == "test"})


def audit(controls, additions, split_path):
    test, split = split_evidence(split_path)
    groups, _, masks = strata(test)
    prior = read_json(controls / "collected-pairs.json")
    plan = read_json(additions / "targeted-budget-plan.json")
    output = {"test_sha256": split["sha256"]["test"], "bootstrap_draws": BOOTSTRAP_DRAWS,
              "budget_updates": BUDGETS, "slots": {}}
    for slot, assignment in plan["slots"].items():
        prior_jobs = [job for study in prior["studies"] if study["slot"] == slot for job in study["jobs"]]
        historical_trains, historical_tests = index_jobs(prior_jobs)
        new_trains, new_tests = index_jobs(assignment["jobs"])
        coverage = Counter()
        full = {}
        for record in assignment["controls"]:
            seed = record["seed"]
            arms = [
                (controls, historical_trains[job], historical_tests[job]) for job in record["controls"]
            ] + [
                (additions, train, new_tests[train["id"]]) for train in new_trains.values() if train["seed"] == seed
            ]
            arms.sort(key=lambda row: row[1]["steps"])
            if tuple(train["steps"] for _, train, _ in arms) != BUDGETS:
                raise ValueError(f"{slot}/{seed}: incorrect training budgets")
            if len({(job["profile"], job["microbatch"], job["seed"]) for _, job, _ in arms}) != 1:
                raise ValueError(f"{slot}/{seed}: profile, microbatch or seed changed")
            receipts = [
                read_arm(location / slot / "artifacts", train, evaluation, test, split)
                for location, train, evaluation in arms
            ]
            completed = sum(receipt is not None for receipt in receipts)
            coverage[str(completed)] += 1
            if completed != len(arms):
                continue
            for i, j in ((0, 1), (1, 2), (0, 2)):
                checked_pair(receipts[i], receipts[j], [arms[i][1], arms[j][1]])
            full[seed] = (arms, receipts)
        comparisons = []
        if full:
            sample = next(iter(full.values()))[0]
            for i, j in ((0, 1), (1, 2), (0, 2)):
                labels = [arm_name(sample[k][1]) for k in (i, j)]
                paired = {seed: [row[1][i], row[1][j]] for seed, row in full.items()}
                study = {"arms": labels, "phase": "dec23-targeted-budget",
                         "coverage": {"complete": len(full)},
                         "unpaired_plan_seeds": len(assignment["controls"]) - len(full), "pairs": paired}
                comparisons.append(summarize_study(study, groups, masks))
        output["slots"][slot] = {"worker": assignment["label"], "seeds_planned": len(assignment["controls"]),
                                 "completed_arms_per_seed": dict(coverage), "complete_three_arm_seeds": sorted(full),
                                 "comparisons": comparisons}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls", type=Path)
    parser.add_argument("new_receipts", type=Path)
    parser.add_argument("split", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = audit(args.controls, args.new_receipts, args.split)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
