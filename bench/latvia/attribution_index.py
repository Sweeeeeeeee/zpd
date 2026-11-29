"""Join reproducible diagnostics for every entry unproved in both historical scans."""

import json
from collections import Counter
from pathlib import Path

from bench.latvia.scan_plan import ROOT, sha256


DOMAIN = ROOT / "results/latvia-domains"
AUDIT = DOMAIN / "failure-audit"
PENTAGON = "latvia/national/1984-85_35/extra/grade08-09/p4"
STOPS = ("wall_time_limit", "deduction_exhausted", "depth_limited", "line_merge_error")
CHECKS = {
    "already_available": "Target available on repeat",
    "ordinary_matcher_generates_target": "Ordinary matcher returned target",
    "valid_mapping_omitted_by_matcher": "Explicit substitution passed. Matcher did not return target",
    "valid_mapping_matcher_unresolved": "Explicit substitution passed. Matcher result censored",
    "inspection_censored_or_error": "Rule inspection censored",
    "no_valid_mapping_among_cited_points": "No valid substitution found on cited points",
    "watchdog_wall": "Rule inspection hit wall limit",
    "watchdog_memory": "Rule inspection hit memory limit",
}


def load(path):
    return json.loads(path.read_text())


def short_outcome(outcome):
    if not outcome:
        return "—"
    if "time limit" in outcome:
        return "Time"
    if "LineMerge" in outcome:
        return "Merge"
    if "saturated" in outcome:
        return "Sat"
    if outcome == "proved":
        return "Proof"
    raise ValueError(f"Unknown replay outcome {outcome}")


def main():
    inputs = {}

    def source(relpath):
        path = DOMAIN / relpath
        inputs[relpath] = sha256(path)
        return load(path)

    summary = source("failure-audit/failure-summary.json")
    cohort = set(summary["problems_with_no_proof_in_original_or_merge_retry"])
    historical_path = AUDIT / "problem-outcomes.jsonl"
    inputs["failure-audit/problem-outcomes.jsonl"] = sha256(historical_path)
    historical = {
        row["name"]: row
        for row in map(json.loads, historical_path.read_text().splitlines())
    }
    replay = {
        row["name"]: row for row in source("native-rule-replay/summary.json")["rows"]
    }
    frontier = source("native-trace-frontier/summary.json")["cases"]
    followup = source("native-rule-followup/summary.json")["rows"]
    checks = source("frontier-rule-check/summary.json")["cases"]
    transfers = source("mapper-transfer/summary.json")["cases"]
    direct = source("explicit-rule-witnesses/index-analysis.json")["cases"]
    continuations = source("frontier-continuation/summary.json")["cases"]
    forked_checks = source("matched-mapper-omissions/summary.json")
    chord = "latvia/regional/1975-76_26/grade09/p3"
    chord_dir = f"matched-mapper-omissions/records/{chord}"
    chord_certificate = source(f"{chord_dir}/certificate.json")
    for i in (1, 2):
        pipeline = source(f"{chord_dir}/pipeline-{i}.json")
        last = pipeline["events"][-1]
        if (pipeline["result"]["solved"] or last["stage"] != "extract_proof_dependencies"
                or last["phase"] != "begin" or not any(e.get("goal_check") for e in pipeline["events"])):
            raise ValueError("Chord pipeline stage evidence changed")
    expected = {
        n
        for n, r in checks.items()
        if r["status"] == "valid_mapping_omitted_by_matcher"
    }
    if set(continuations) != expected or any(
        v["status"] == "unmeasured" for v in continuations.values()
    ):
        raise ValueError("Missing a prespecified continuation")
    mechanisms = {
        "literal_not_enumerated": "The mapper omits the numerical literal",
        "repeated_assignment_forbidden": "The enumerator forbids this repeated point",
        "assignment_missing_from_premise_index": "A required tuple is absent from a premise index",
        "mapper_returned_before_all_indices": "The complete set of required indices was unavailable",
        "assignment_compatible_with_inspected_indices": "All inspected premise indices admitted this assignment",
        "index_inspection_censored": "The index inspection was censored",
        "index_unavailable": "The index inspection was unavailable",
    }
    restored = source("historical-trace-restoration/summary.json")["cases"]
    recovered_mapper_goals = {}
    for name, arm in {
        "latvia/national/2017-18_68/grade11/p2": "both-restored",
        "latvia/tst/2023_imo/day2/p5": "sas-geometric-restoration",
    }.items():
        rel = f"mapper-transfer/exports/{name}/{arm}.json"
        report = source(rel)
        proof = report.get("restored", report)
        if not all(proof["goals"].values()) or proof["unresolved"]:
            raise ValueError(f"The restored goal is incomplete for {name}")
        recovered_mapper_goals[name] = dict(
            path=rel, external_lemma=report.get("lemma")
        )
    pentagon = source("yuclid-source-intersections/pentagon/summary.json")
    if (
        len(cohort) != 43
        or cohort != set(replay) | {PENTAGON}
        or set(replay) != set(frontier)
        or {n for n, r in frontier.items() if r["first"]} != set(checks)
        or set(restored)
        != {n for n, r in frontier.items() if r["outcome"] == "goal_reached"}
        or not set(transfers) <= set(replay)
        or pentagon["certificate"]["expanded_sum"] != "0"
    ):
        raise ValueError("Evidence sets disagree with the frozen cohorts")
    interventions = {n: {} for n in replay}
    for row in followup:
        name = row["name"]
        key = row["change"] + "-" + row["arm"]
        if not row["completed"] or key in interventions[name]:
            raise ValueError(f"Incomplete or duplicated follow-up {name} {key}")
        interventions[name][key] = row["outcome"]
    rows = {}
    lines = [
        "# What happened on each of the 43 historical nonwins?",
        "",
        "The original scan returned transcripts on 21 of 65 contest IDs. A selected retry after repairing the line-merge exception added one. The table covers the remaining 43. Each row gives the original 18 outcomes in the order time limit / deduction exhausted / depth limit / exception. One ID can exhibit several stops across configurations. [Original measurements](problem-outcomes.jsonl) · [Formalizations and geometric derivations](../exact-coordinates/case-index.md)",
        "",
        "The two 60-second Python columns use either all rules or those cited in a known native proof. “Aux” means the replay received the same auxiliary construction. The 180-second column repeats only eligible full-rule timeouts. Repair repeats only arms that raised the merge exception, with F for full rules and R for restricted rules. “Sat” means deduction exhausted its rules. A dash means the test did not apply.",
        "",
        "The final column records a reproduced event on the indicated figure. A missing step belongs to one known proof. Another proof can take a different route. For an explicit substitution the recorded premises passed on the captured drawing, and an ordinary matcher was called separately on the resulting state. Time limits censor what a longer search could find. [Rule replay](../native-rule-replay/) · [Budget and repair](../native-rule-followup/) · [Matcher checks](../frontier-rule-check/) · [Factorial matcher experiment](../mapper-transfer/) · [Proof extraction](../historical-stage-timing/)",
        "",
        "| Contest ID | Original 18 | Native input | Python full / restricted | Full 180 s | Merge repair 60 s | Evidence on this input |",
        "|---|---:|---|---|---|---|---|",
    ]
    for name in sorted(cohort):
        archived = historical[name]
        stops = Counter(archived["original"].values())
        if sum(stops.values()) != 18 or set(stops) - set(STOPS):
            raise ValueError(name)
        counts = " / ".join(str(stops[k]) for k in STOPS)
        case_label = name.removeprefix("latvia/")
        if name == PENTAGON:
            rows[name] = {
                "original_counts": dict(stops),
                "signed_area_certificate": True,
            }
            lines.append(
                f"| {case_label} | {counts} | — | — | — | — | [Exact signed-area identity](../yuclid-source-intersections/pentagon/). At two convex seeds all eight midpoint-subset trials exhausted deduction. |"
            )
            continue
        case, state = replay[name], frontier[name]
        changes = interventions[name]
        reference = "Aux" if case["augmented"] else "Root"
        paired = " / ".join(
            short_outcome(case["outcomes"][a]) for a in ("full", "restricted")
        )
        budget = short_outcome(changes.get("budget180-full"))
        repair = (
            ", ".join(
                a[0].upper() + " " + short_outcome(changes["repair60-" + a])
                for a in ("full", "restricted")
                if "repair60-" + a in changes
            )
            or "—"
        )
        facts = []
        if name in restored:
            rr = restored[name]
            text = (
                "All goals reconstructed"
                if rr["all_goals"]
                else "Independent source certificate"
            )
            facts.append(
                f"[Timeout during proof extraction](../historical-stage-timing/records/{name}.json). {rr['cycles']} self-referencing justification(s). [{text}](../historical-trace-restoration/)."
            )
        if case["identical_repeat"]:
            facts.append("Rule restriction returned the same transcript twice.")
        if name in checks:
            check = checks[name]
            first = state["first"]
            if check["rule"] and check["rule"] != first["rule"].split()[0]:
                raise ValueError(name)
            facts.append(
                f"[{first['rule'].split()[0]}, step {first['step']}](../frontier-rule-check/records/{name}.json). {CHECKS[check['status']]}."
            )
        if (
            name in direct
            and direct[name]["ordinary"] == "valid_mapping_omitted_by_matcher"
        ):
            trial = direct[name]
            if trial["supplied"] != "target_returned":
                raise ValueError(f"Unreproduced supplied assignment for {name}")
            facts.append(
                f"[Supplied assignment returned the target](../explicit-rule-witnesses/records/{name}.json). {mechanisms[trial['explanation']]}."
            )
        if name in continuations:
            trial = continuations[name]
            label = {
                "already_stored": "Target was already stored on the continuation replay",
                "not_returned": "Supplied assignment was unavailable on the continuation replay",
                "watchdog_wall": "The paired continuation reached its external wall limit",
                "watchdog_memory": "The paired continuation reached its external memory limit",
                "target_cached_in_check": "The state already contained the target after checking its premises",
            }.get(trial["status"])
            if trial["status"] == "paired":
                a, b = (trial["arms"][k]["stop"] for k in ("control", "add"))
                if a == b:
                    outcome = {
                        "time_limit": "timed out",
                        "saturated": "exhausted deduction",
                        "goal_reached": "reached the goal",
                    }.get(a)
                    if outcome is None and "LineMerge" in a:
                        outcome = "hit the merge exception"
                    label = f"Both continuations {outcome or a}"
                else:
                    label = f"Continuation outcomes {a} (control), {b} (supplied step)"
            if label is None:
                raise ValueError(f"Unclassified continuation for {name}")
            facts.append(f"[{label}](../frontier-continuation/records/{name}.json).")
        if name in transfers:
            arms = transfers[name]
            gained = [
                tag
                for tag, item in arms.items()
                if item["transcript"] and not arms["control"]["transcript"]
            ]
            if gained:
                facts.append("Transcript with " + ", ".join(gained) + " correction.")
        matched = [forked_checks[f"{name}/{i}"] for i in (1, 2) if f"{name}/{i}" in forked_checks]
        if matched:
            if len(matched) != 2 or not all(r["stored"] and r["arms"]["ordinary"]["exact_assignment"] == 1 for r in matched):
                raise ValueError(f"The paired enumeration findings changed for {name}")
            facts.append(f"[Two forked replays](../matched-mapper-omissions/records/{name}/) found the target already stored and enumerated the exact assignment.")
        if name == chord:
            facts.append(f"Two full pipeline runs timed out extracting the proof. [The two circular perpendiculars and an exact final identity](../{chord_dir}/certificate.json) follow from the given construction.")
        if name in recovered_mapper_goals:
            recovery = recovered_mapper_goals[name]
            addition = (
                " using the internal angle-bisector theorem"
                if recovery["external_lemma"]
                else " from the goal graph"
            )
            facts.append(f"[Restored the final goal{addition}](../{recovery['path']}).")
        if not facts:
            raise ValueError(f"Missing case evidence for {name}")
        rows[name] = dict(
            original_counts=dict(stops),
            native_input=reference,
            python_60s=case["outcomes"],
            followup=changes,
            frontier_rule=state["first"]["rule"] if state["first"] else None,
            direct_rule_check=checks.get(name),
            supplied_assignment=direct.get(name),
            paired_continuation=continuations.get(name),
            matcher_transfer=transfers.get(name),
            restored_after_matcher_change=recovered_mapper_goals.get(name),
            extraction=restored.get(name),
        )
        if matched:
            rows[name]["matched_mapper_repeats"] = matched
        if name == chord:
            rows[name]["additional_extraction_repeats"] = 2
            rows[name]["chord_certificate_sha256"] = inputs[f"{chord_dir}/certificate.json"]
            if chord_certificate["identity_remainder"] != "0":
                raise ValueError("Chord identity failed")
        lines.append(
            f"| [{case_label}](../native-rule-replay/records/{name}/) | {counts} | {reference} | {paired} | {budget} | {repair} | {' '.join(facts)} |"
        )
    lines.extend(
        [
            "",
            "Detailed factor-by-factor outcomes and per-record hashes are available in the [machine-readable index](attribution.json).",
        ]
    )
    (AUDIT / "attribution.md").write_text("\n".join(lines) + "\n")
    (AUDIT / "attribution.json").write_text(
        json.dumps(dict(source_sha256=inputs, cases=rows), indent=2, ensure_ascii=False)
        + "\n"
    )


if __name__ == "__main__":
    main()
