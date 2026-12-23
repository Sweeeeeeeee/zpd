"""Compare two scanner budgets on the same recorded, source-reviewed figures."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bench.scanner_comparison import POLICIES, compare, proof_checked
from bench.scanner_placements import figure_points


def read_conditions(report, groups):
    pair = compare(report, "full", "all", groups, check_figures=True)
    if pair["counts"]["incomplete"] or pair["counts"]["unmatched_figure"]:
        raise ValueError("Both search policies must use all reviewed goals and match the original figures.")
    if any(value["engine_errors"] for value in pair["times"].values()):
        raise ValueError("The study contains an engine error. Inspect its raw attempt.")
    outcomes = {(row["id"], row["policy"]): row["result"] for row in report["results"]}
    return outcomes, pair["times"]


def tally(groups, kept):
    return sorted(name for name, goals in groups.items() if goals and set(goals) <= kept)


def resource_budget(outcomes):
    fields = ("time_s", "cpu_s", "load_s", "memory_mb")
    budgets = {tuple(result["limits"][field] for field in fields) for result in outcomes.values()}
    if len(budgets) != 1:
        raise ValueError("The resource budget differs within one run.")
    return dict(zip(fields, budgets.pop(), strict=True))


def compare_budgets(short, long, groups):
    invariant = ("dataset_sha256", "inputs_sha256", "reviewed_plan_sha256", "source_sha256",
                 "configs", "conditions", "seed", "software", "hardware", "inputs")
    if any(short[key] != long[key] for key in invariant):
        raise ValueError("A condition other than the solver budget differs between runs.")
    before, short_times = read_conditions(short, groups)
    after, long_times = read_conditions(long, groups)
    budget = {"short": resource_budget(before), "long": resource_budget(after)}
    if (budget["short"] != {"time_s": 15, "cpu_s": 25, "load_s": 15, "memory_mb": 1024}
            or budget["long"] != {"time_s": 30, "cpu_s": 40, "load_s": 15, "memory_mb": 1024}):
        raise ValueError("Expected the frozen 15- and 30-second budget conditions.")
    if set(before) != set(after):
        raise ValueError("The set of attempted goal-policy pairs differs between budgets.")
    for key, old in before.items():
        new = after[key]
        if (old["input"] != new["input"]
                or not old["source_reviewed"] or not new["source_reviewed"]
                or figure_points(old["original_figure"]) != figure_points(new["original_figure"])):
            raise ValueError(f"{key}: the recorded input or original figure changed between budgets.")

    policies = {}
    for policy in POLICIES:
        measure = {}
        for label, results, times in (("short", before, short_times), ("long", after, long_times)):
            trials = {ident: result for (ident, arm), result in results.items() if arm == policy}
            verified = {ident for ident, result in trials.items() if proof_checked(result)}
            measure[label] = {
                "status": dict(Counter(result["status"] for result in trials.values())),
                "verified_goals": sorted(verified),
                "verified_groups": tally(groups, verified),
                "verified_goals_using_auxiliary": sorted(ident for ident in verified if trials[ident]["proof_uses_auxiliary"]),
                "p95_local_s": times[policy]["p95_local_s"],
            }
        short_groups = set(measure["short"]["verified_groups"])
        long_groups = set(measure["long"]["verified_groups"])
        measure["group_gains"] = sorted(long_groups - short_groups)
        measure["group_losses"] = sorted(short_groups - long_groups)
        measure["formerly_limited"] = dict(Counter(after[ident, arm]["status"]
                                                   for (ident, arm), result in before.items()
                                                   if arm == policy and result["status"] == "resource_limit"))
        policies[policy] = measure
    return {
        "selected_groups": len(groups),
        "included_groups": sum(bool(goals) for goals in groups.values()),
        "goals": len(short["inputs"]),
        "paired_figure_checks": len(before),
        "budget": budget,
        "policies": policies,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, help="directory with the latvian/usamo 15/30-second JSON reports")
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = {}
    for cohort in ("latvian", "usamo"):
        groups = json.loads((args.plan / f"{cohort}-groups.json").read_bytes())
        short, long = ((args.reports / f"{cohort}-{seconds}.json").read_bytes() for seconds in (15, 30))
        result[cohort] = {
            "reports_sha256": {"short": sha256(short).hexdigest(), "long": sha256(long).hexdigest()},
            **compare_budgets(json.loads(short), json.loads(long), groups),
        }
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
