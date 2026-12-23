"""Compare two scanner budgets on the same recorded, source-reviewed figures."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bench.scanner_comparison import POLICIES, compare, proof_checked
from bench.scanner_placements import figure_points
from bench.scanner_replay import replay
from ddar.domains import domain_config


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


def check_recovered_transcript(result, rules):
    certificate = result["goal_certificate"]
    options = {name: certificate.get(name, ()) for name in ("noncollinear", "orientations", "distinct")}
    problem, proof = result["input"], result["proof"]
    checked = replay(problem, proof, rules, ratio_algebra=True, angle_algebra=True, **options)
    if checked != result["transcript_check"]:
        raise ValueError(f"{result['goal']}: the recovered proof could not be reproduced.")
    used = {step["rule"] for step in checked["steps"]}
    theorem = next((rule for rule in rules if rule in used), None)
    reference = " : Proved " + checked["goal_reference"]
    if proof.count(reference) != 1 or "[999999]" in proof:
        raise ValueError("The goal reference cannot be modified unambiguously.")
    controls = {"invalid_goal_reference": replay(problem, proof.replace(reference, " : Proved [999999]"), rules,
                                                 ratio_algebra=True, angle_algebra=True, **options)}
    if theorem is not None:
        controls["missing_theorem"] = replay(problem, proof, [rule for rule in rules if rule != theorem],
                                             ratio_algebra=True, angle_algebra=True, **options)
    if "AR:angle" in used:
        controls["angle_algebra_disabled"] = replay(problem, proof, rules, ratio_algebra=True, angle_algebra=False, **options)
    if any(check["status"] != "unchecked" for check in controls.values()):
        raise ValueError(f"{result['goal']}: a modified proof passed replay.")
    return {"proof_sha256": sha256(proof.encode()).hexdigest(), "steps": len(checked["steps"]),
            "withheld_theorem": theorem, "rejected_controls": list(controls)}


def compare_recovery(raw, allowance_raw, primary, groups):
    recovery, allowance = json.loads(raw), json.loads(allowance_raw)
    if (recovery["source_sha256"] != allowance["source_sha256"]
            or recovery["baseline_sha256"] != {cohort: sha256(value).hexdigest() for cohort, value in primary.items()}
            or recovery["options"] != {"traceback_recovery_s": 3}):
        raise ValueError("Recovery runs need the same measured source tree and frozen primary archives.")
    if allowance["recovery_seconds"] != [3, 6]:
        raise ValueError("Expected the frozen three- and six-second recovery allowances.")
    recovered_by_goal = {row["id"]: row["recovery"] for row in recovery["cases"] if row["cohort"] == "latvian"}
    for row in allowance["cases"]:
        short, long = row["results"]["3"], row["results"]["6"]
        if (short != recovered_by_goal.get(row["id"]) or short["input"] != long["input"]
                or short["limits"] != long["limits"]
                or figure_points(short["original_figure"]) != figure_points(long["original_figure"])):
            raise ValueError(f"{row['id']}: the recovery allowance changed more than the recovery setting.")

    trials = {}
    controls = {}
    rules = domain_config("full", "all")["enabled_rules"]
    for cohort, baseline in primary.items():
        baseline = {row["id"]: row["result"] for row in json.loads(baseline)["results"] if row["policy"] == "deduction"}
        cases = {case["id"]: case for case in recovery["cases"] if case["cohort"] == cohort}
        if set(baseline) != set(cases):
            raise ValueError("Recovery needs the complete source-reviewed deduction cohort.")
        stored, checked = set(), set()
        for ident, original in baseline.items():
            row = cases[ident]
            replayed = row["recovery"]
            if (row["baseline"] != original or replayed["input"] != original["input"]
                    or not replayed["source_reviewed"] or replayed["limits"] != original["limits"]
                    or figure_points(replayed["original_figure"]) != figure_points(original["original_figure"])):
                raise ValueError(f"{ident}: recovery changed the input, figure or search budget.")
            if proof_checked(original):
                stored.add(ident)
            if proof_checked(replayed):
                checked.add(ident)
        trials[cohort] = {
            "goals": len(baseline),
            "baseline_groups": tally(groups[cohort], stored),
            "recovery_groups": tally(groups[cohort], checked),
            "gained_goals": sorted(checked - stored),
            "lost_goals": sorted(stored - checked),
            "recovered_transcripts": sum(row["recovery"]["traceback_recovered"] for row in cases.values()),
        }
        for ident in sorted(checked - stored):
            controls[ident] = check_recovered_transcript(cases[ident]["recovery"], rules)
    return {
        "reports_sha256": {"allowance": sha256(allowance_raw).hexdigest(), "holdout": sha256(raw).hexdigest()},
        "search_seconds": 15,
        "recovery_seconds": 3,
        "deduction": trials,
        "replay_controls": controls,
        "allowance_diagnostic": {
            "goals": len(allowance["cases"]),
            "verified_goals": {seconds: sorted(case["id"] for case in allowance["cases"]
                                                if proof_checked(case["results"][seconds]))
                               for seconds in ("3", "6")},
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, help="directory with the latvian/usamo 15/30-second JSON reports")
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--with-recovery", action="store_true", help="audit the optional recovery follow-up in the report directory")
    args = parser.parse_args()
    result = {}
    groups, primary = {}, {}
    for cohort in ("latvian", "usamo"):
        groups[cohort] = json.loads((args.plan / f"{cohort}-groups.json").read_bytes())
        short, long = ((args.reports / f"{cohort}-{seconds}.json").read_bytes() for seconds in (15, 30))
        primary[cohort] = short
        result[cohort] = {
            "reports_sha256": {"short": sha256(short).hexdigest(), "long": sha256(long).hexdigest()},
            **compare_budgets(json.loads(short), json.loads(long), groups[cohort]),
        }
    if args.with_recovery:
        result["traceback_recovery"] = compare_recovery(
            (args.reports / "recovery-holdout-raw.json").read_bytes(),
            (args.reports / "recovery-allowance-raw.json").read_bytes(),
            primary, groups,
        )
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
