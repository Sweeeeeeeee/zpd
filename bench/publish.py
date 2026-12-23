"""Build the archived results page and its checked data summary.

Run from the repository root with python -m bench.publish.
"""
import csv
import json
from collections import Counter
from io import StringIO
from pathlib import Path
from statistics import median
from string import Template
from urllib.parse import quote

from bench.eval_proposers import construction, problems
from ddar.domains import catalog as domain_catalog
from bench import imo_student_scores
from bench.latvia.scanner_records import browser_records, refuted_angle_input, trace_level
from bench.latvia.case_table import problem_labels, render_cases
from bench.latvia import completed_policies, policy_comparison, proof_catalog, restricted_budget, restricted_deduction, restricted_seeds, student_scores
from bench.latvia.fresh_drawings import frozen_hashes, summarize as summarize_fresh_drawings
from bench.latvia.segment_study import NAME as SEGMENT_CASE, summarize as summarize_segment
from bench.latvia.sample_audit import summarize as summarize_drawings
from bench.latvia.paired_results import budget_followup
from bench.latvia.paired_results import analyze as analyze_paired_ar
from bench.latvia.domain_results import full_domain_results

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PROPOSERS = ("heuristics_only", "mini_long_model", "mid_model")
MODELS = {"mini": 200, "mini_long": 200, "mid": 200, "small-6300": 200, "small-final": 200, "GenesisGeo": 50, "SmolLM2-360M-Instruct": 50}
SUITES = {"jgex_ag_231": "JGEX-AG-231", "imo": "IMO-AG-30", "imo_102_requires_aux": "IMO auxiliary set"}


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def live_level_counts(cases, records):
    archive = {case["id"]: (case["input"], case["levels"]["circles"]) for case in cases}
    excluded = {case["id"] for case in cases if case.get("invalid_input")}
    observed = {}
    counts = Counter()
    for row in records:
        if len(row["ids"]) != len(row["archive_levels"]):
            raise ValueError("Katram skenera ierakstam vajag arhīva līmeni")
        result = row["result"]
        if result.get("input", row["input"]) != row["input"]:
            raise ValueError("Skenerim dotais pieraksts atšķiras no mērījuma ievades")
        level = trace_level(result.get("proof"), result.get("aux"))
        if level != result["trace_level"]:
            raise ValueError("Skenera līmenis neatbilst saglabātajam izvedumam")
        for name, old in zip(row["ids"], row["archive_levels"]):
            if name in observed:
                raise ValueError(f"Atkārtots skenera ieraksts: {name}")
            observed[name] = (row["input"], old)
            if name not in excluded:
                counts[level] += 1
    if observed != archive:
        raise ValueError("Skenera salīdzinājums neatbilst Latvijas arhīva izlasei")
    return counts


def bench_records(suite, config):
    path = RESULTS / suite / f"{config}.jsonl"
    # The original auxiliary-only suite has no heuristic run.
    if suite == "imo_102_requires_aux" and config == "heuristics_only" and not path.exists():
        return {}
    rows = read_rows(path)
    if suite == "imo":
        outside_benchmark = {"1975_p3", "1983_p2", "1995_p1", "2024_p4", "2025_p2"}
        rows = [row for row in rows if row["name"] not in outside_benchmark]
    return {row["name"]: row for row in rows}


def strict_hits(row):
    reference = construction(row["gold"])
    return [reference is not None and construction(beam) == reference for beam in row["beams"]]


def score(rows):
    strict = [strict_hits(row) for row in rows]
    relaxed = sum(any(row["exact"]) for row in rows)
    return dict(n=len(rows), top1=sum(bool(h) and h[0] for h in strict),
                top4=sum(any(h) for h in strict), relaxed=relaxed,
                empty=sum(construction(r["gold"]) is None for r in rows),
                seconds=round(median(r["seconds"] for r in rows), 2))


def checked_rows(path, expected_names):
    rows = read_rows(path)
    if len(rows) != len(expected_names) or {row["name"] for row in rows} != expected_names:
        raise ValueError(f"Problem IDs differ in {path}")
    if any("crash" in (row["reason"] or "").lower() for row in rows):
        raise ValueError(f"Solver crash in {path}")
    return rows


def check_replays(path, winners):
    proofs = read_rows(path)
    if (len(proofs) != len(winners) or {r["name"] for r in proofs} != winners
            or any(not r["proof"] for r in proofs)):
        raise ValueError(f"Missing or duplicate proof replay in {path}")


def proof_counts(suite):
    archived = bench_records(suite, "ddar_only")
    original = {name for name, row in archived.items() if row["solved"]}
    original_union = original.copy()
    for config in PROPOSERS:
        records = bench_records(suite, config)
        original_union.update(name for name, row in records.items() if name in archived and row["solved"])

    folder = RESULTS / "local-cpu" / suite
    rows = checked_rows(folder / "ddar_only.jsonl", set(archived))
    baseline = {row["name"] for row in rows if row["solved"]}
    # Historical logs used the same prefix for builder and Yuclid exceptions.
    errors = [row["reason"] or "" for row in rows]
    legacy_engine = "problem could not be built: YuclidError:"
    counts = {
        "n": len(rows),
        "baseline": len(original),
        "current": len(baseline),
        "build_failures": sum(r.startswith("problem could not be built") and not r.startswith(legacy_engine) for r in errors),
        "engine_errors": sum(r.startswith((legacy_engine, "deduction engine failed:")) for r in errors),
        "union": len(original_union),
        "changed": sorted(baseline ^ original),
    }
    failures = set(archived) - baseline
    if suite == "jgex_ag_231":
        failures = set((RESULTS / suite / "ddar_unsolved.txt").read_text().splitlines())
    union = baseline.copy()
    one_point = set()
    gains = {}
    model_winners = set()
    for config in PROPOSERS:
        followup = checked_rows(folder / f"{config}.jsonl", failures)
        winners = {row["name"] for row in followup if row["solved"]}
        if suite == "imo_102_requires_aux":
            check_replays(folder / f"{config}_proofs.jsonl", winners)
        if config in ("mini_long_model", "mid_model"):
            model_winners.update(winners)
        gains[config] = len(winners - baseline)
        one_point.update(row["name"] for row in followup if row["solved"] and row["depth"] == 1)
        union.update(winners)
    counts.update(repeat_union=len(union), gains=gains, followup_cases=len(failures),
                  one_aux_gain=len(one_point - baseline), additional_proofs=sorted(union - baseline))
    if suite == "imo_102_requires_aux":
        counts["local_two_model_union"] = len(baseline | model_winners)
        counts["unique_heuristic_gains"] = sorted(union - baseline - model_winners)
        counts["model_union_changed_ids"] = sorted((baseline | model_winners) ^ original_union)
    else:
        paired_interim_winners = set()
        for name in ("small_6300", "small_paired_interim", "small_final"):
            records = checked_rows(folder / f"{name}_model.jsonl", failures)
            winners = {row["name"] for row in records if row["solved"]}
            check_replays(folder / f"{name}_proofs.jsonl", winners)
            counts[name] = {
                "tested": len(records), "proved": len(winners),
                "new_problems": sorted(winners - union), "combined_union": len(union | winners),
            }
            if name == "small_paired_interim":
                paired_interim_winners = winners
            elif name == "small_final":
                counts["paired_checkpoint_proofs"] = {
                    "both": sorted(winners & paired_interim_winners),
                    "interim_only": sorted(paired_interim_winners - winners),
                    "final_only": sorted(winners - paired_interim_winners),
                }
            union.update(winners)
    return counts


def website_domains():
    from newclid.all_rules import ALL_RULES

    catalog = domain_catalog()
    catalog["statements"] = {
        rule.id: [", ".join(rule.premises_txt), ", ".join(rule.conclusions_txt)]
        for rule in ALL_RULES
    }
    return catalog


def main():
    source = problems(200)
    references = [f"{point} : {gold}" for _, point, gold in source]
    with (ROOT / "data/genesisgeo/train.txt").open() as stream:
        train = {line.partition("<aux>")[0].strip() for line in stream}
    overlaps = sum(problem in train for problem, _, _ in source)
    training_setups = {prompt.partition("?")[0].strip() for prompt in train}
    with (ROOT / "data/genesisgeo/val.txt").open() as stream:
        val_setups = [line.partition("<aux>")[0].partition("?")[0].strip() for line in stream if line.strip()]
    split_audit = {"validation_rows": len(val_setups),
                   "setup_overlaps": sum(setup in training_setups for setup in val_setups)}
    common, full, matched = {}, {}, {}
    for name, n in MODELS.items():
        rows = read_rows(RESULTS / "proposers/local-cpu" / f"{name}.jsonl")
        if ([r["i"] for r in rows] != list(range(n)) or
                [r["gold"] for r in rows] != references[:n]):
            raise ValueError(f"Incomplete or inconsistent sample for {name}")
        common[name], full[name] = score(rows[:50]), score(rows)
        matched[name] = {row["i"] for row in rows if any(strict_hits(row))}

    mid_hits, long_hits = matched["mid"], matched["mini_long"]
    paired = dict(both=len(mid_hits & long_hits), mid_only=len(mid_hits - long_hits),
                  mini_long_only=len(long_hits - mid_hits),
                  neither=len(source) - len(mid_hits | long_hits))

    early, final = matched["small-6300"], matched["small-final"]
    paired_checkpoints = dict(both=len(early & final), interim_only=len(early - final),
                              final_only=len(final - early), neither=len(source) - len(early | final))

    smoke_rows = read_rows(RESULTS / "proposers/local-cpu/ag1-smoke.jsonl")
    if [r["gold"] for r in smoke_rows] != references[:3] or [r["i"] for r in smoke_rows] != [0, 1, 2]:
        raise ValueError("Incomplete AlphaGeometry smoke sample")
    ag1 = score(smoke_rows)
    benchmarks = {suite: proof_counts(suite) for suite in SUITES}
    run = json.loads((RESULTS / "local-cpu/small-final.json").read_text())
    if any(run[key] != full["small-final"][key] for key in ("n", "top1", "top4")):
        raise ValueError("Final prediction counts disagree with the frozen evaluation")
    with (ROOT / "problems/latvia/geometry_translated/status.csv").open() as f:
        corpus = list(csv.DictReader(f))
    translations = Counter(row["stage"] for row in corpus)
    accepted_by_decision = sum(r["stage"] == "accepted" and bool(r["decision"].strip()) for r in corpus)
    accepted_automatically = translations["accepted"] - accepted_by_decision
    latvia = full_domain_results(RESULTS / "latvia-domains")
    pair_folder = RESULTS / "latvia-domains/paired-ar"
    ar_study, checked_steps = analyze_paired_ar(pair_folder)
    if ar_study != json.loads((pair_folder / "summary.json").read_text()) or checked_steps != [
        json.loads(line) for line in (pair_folder / "ar-steps.jsonl").read_text().splitlines()
    ]:
        raise ValueError("Published AR evidence differs from the independently recomputed step audit")
    extra_budget = budget_followup(pair_folder)
    drawings = summarize_drawings(json.loads((RESULTS / "latvia-audit/drawings.json").read_text()))
    fresh_evidence = json.loads((RESULTS / "latvia-audit/fresh-drawings.json").read_text())
    fresh_drawings = summarize_fresh_drawings(fresh_evidence, frozen_hashes())
    segment_evidence = json.loads((RESULTS / "latvia-audit/segment-study.json").read_text())
    segment_case = next(row for row in fresh_evidence["records"] if row["name"] == SEGMENT_CASE)
    segment_blocks = summarize_segment(segment_evidence, segment_case)
    score_comparisons = student_scores.publication_scores(ROOT)
    policy_study = policy_comparison.compare(RESULTS / "latvia-domains")
    restricted = restricted_deduction.compare(ROOT)
    restricted_folder = RESULTS / "latvia-domains"
    seed_study = restricted_seeds.verify(restricted_folder, json.loads((restricted_folder / "alternate-seeds.json").read_text()))
    retest = json.loads((restricted_folder / "restricted-budget-180.json").read_text())
    retest_rows = restricted_budget.check(restricted_folder, retest)
    old_full = restricted_budget.archive_rows(restricted_folder / "full-deduction.jsonl")
    retest_summary = dict(time_s=retest["time_s"], cases=len(retest_rows), proved=sum(r["solved"] for r in retest_rows),
                          outcomes=[dict(name=r["name"], reason=r["failure_reason"], wall_time=r["wall_time"],
                                         same_as_full=bool(r["proof"] and r["proof"] == old_full[r["name"]]["proof"]))
                                    for r in retest_rows])
    imo_cohorts = imo_student_scores.compare(RESULTS / "local-cpu/imo")
    proofs, catalog_summary = proof_catalog.catalog(pair_folder.parent / "full-deduction.jsonl", checked_steps)
    result = dict(latvia_alternate_seeds=seed_study, latvia_restricted_budget=retest_summary, latvia_restricted_deduction=restricted, imo_student_scores=imo_cohorts, latvia_proof_catalog=catalog_summary, latvia_policy_comparison=policy_study, latvia_official_scores=score_comparisons, latvia_segment_comparison=segment_blocks, latvia_fresh_drawings=fresh_drawings, latvia_translation_audit=drawings, latvia_budget_followup=extra_budget, latvia_paired_ar=ar_study, latvia_full_domain=latvia, common50=common, full=full, completed_training=run, paired_mid_mini_long=paired, proofs=benchmarks, ag1_smoke=ag1,
                  training_prompt_overlaps=overlaps, training_split_audit=split_audit,
                  paired_small_checkpoints=paired_checkpoints, translations=translations,
                  accepted_automatically=accepted_automatically, accepted_by_decision=accepted_by_decision)

    folder = RESULTS / "latvia-domains/completed"
    labels = problem_labels(ROOT)
    cases = browser_records(folder, labels)
    data = {"policy_chart": "", "scale_results": "", "live_scale_results": "", "live_levels_csv": ""}
    if cases:
        titles = json.loads((ROOT / "bench/latvia/collection_titles.json").read_text())
        if set(titles) != {case["id"] for case in cases}:
            raise ValueError("Check the collection titles against the measured problem IDs")
        for case in cases:
            case["title"] = titles[case["id"]]
        finished = json.loads((folder / "summary.json").read_text())
        frozen = json.loads((folder.parent / "inputs.json").read_text())["problems"]
        overlaps = completed_policies.analyze(folder, finished, frozen)
        result["latvia_completed_policy_overlap"] = overlaps
        result["latvia_retry_coverage"] = completed_policies.retry_coverage(folder, finished, overlaps)
        from bench.latvia.replay_circle_gains import verify
        result["latvia_circle_replays"] = verify(folder, json.loads((folder.parent / "circle-replays.json").read_text()))
        schedule = json.loads((folder.parent / "execution/baseline.json").read_text())
        initial = sum(len(names) for names in schedule["completed_before_parallel"].values())
        if initial + len(schedule["scheduled_cases"]) != finished["runs"]:
            raise ValueError("The execution schedule does not cover the completed study")
        # The frozen input also permits a 120-degree angle. Keep the historical
        # run visible, but do not assign a difficulty level to the source problem.
        refuted, refuted_hash = refuted_angle_input()
        if refuted_hash != frozen[refuted]:
            raise ValueError("Leņķa pretpiemērs neatbilst publicētajai ievadei")
        observed_scores = {
            row["name"]: {key: row[key] for key in ("participants", "mean", "full_marks_percent", "source")}
            for row in json.loads((RESULTS / "latvia-audit/official-scores/matched-runs.json").read_text())["rows"]
        }
        for case in cases:
            source_path = labels[case["id"]][1]
            _, metadata, body = (ROOT / source_path).read_text().split("---", 2)
            statement = body.strip()
            source_url = next(line.removeprefix("source: ").strip() for line in metadata.splitlines() if line.startswith("source: "))
            if not source_url.startswith("https://www.nms.lu.lv/"):
                raise ValueError(f"Unknown problem source for {case['id']}")
            case["source_url"] = source_url
            case["statement"] = statement
            case["source_path"] = source_path
            if case["id"] in observed_scores:
                # All three matched Latvian contest tasks used the 0–10 scale.
                case["observed_scores"] = observed_scores[case["id"]] | {"max_points": 10}
            if case["id"] == refuted:
                case["invalid_input"] = True
        levels = Counter(case["levels"]["circles"] for case in cases if not case.get("invalid_input"))
        data["scale_results"] = (f'Pēc kļūdainā leņķa pieraksta izslēgšanas no {sum(levels.values())} ierakstiem {levels[1]} ieguva I līmeni, '
                                 f'{levels[2]} ieguva II līmeni, bet {levels[None]} palika bez vērtējuma.')
        live = json.loads((RESULTS / "scanner-live/latvijas-limeni.json").read_text())
        live_counts = live_level_counts(cases, live["records"])
        table = StringIO()
        writer = csv.writer(table)
        writer.writerow(["uzdevums", "iekļauts salīdzinājumā", "arhīva līmenis", "īsās meklēšanas līmenis",
                         "īsās meklēšanas iznākums", "mērķa pārbaude", "soļu pārbaude"])
        labels_by_level = {1: "I", 2: "II", None: "nenoteikts"}
        for row in live["records"]:
            run = row["result"]
            for name, old in zip(row["ids"], row["archive_levels"], strict=True):
                writer.writerow([name, "nē" if name == refuted else "jā", labels_by_level[old],
                                 labels_by_level[run["trace_level"]], run["status"],
                                 run.get("goal_certificate", {}).get("status", ""),
                                 run.get("transcript_check", {}).get("status", "")])
        data["live_levels_csv"] = quote("\ufeff" + table.getvalue(), safe="")
        data["live_scale_results"] = (
            f'No tiem pašiem {sum(live_counts.values())} ierakstiem īsajā meklēšanā '
            f'I līmeni ieguva {live_counts[1]} un II līmeni — {live_counts[2]}. '
            f'{live_counts[None]} ierakstiem līmenis palika nenoteikts.'
        )
        data["policy_chart"] = completed_policies.render_policy_chart(cases)

    passed = {row["name"]: row["all_goals_hold"] for row in fresh_evidence["records"]}
    alternates = restricted_deduction.alternate_proofs(folder.parent, restricted)
    assets = ROOT / "bench/scanner"
    data.update(
        scanner_css=(assets / "scanner.css").read_text(),
        collection_css=(assets / "collection.css").read_text() + "\n" + (assets / "stage-view.css").read_text(),
        collection_html=(assets / "collection.html").read_text(),
        collection_js=(assets / "collection.js").read_text(),
        collection_view_js=(assets / "collection-view.js").read_text(),
        batch_js=(assets / "batch.js").read_text(),
        domain_catalog=json.dumps(website_domains(), ensure_ascii=False).replace("<", "\\u003c"),
        affine_js=(assets / "affine.js").read_text(),
        scanner_js=(assets / "scanner.js").read_text(),
        scanner_records=json.dumps(cases, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        latvia_cases=latvia["cases"],
        fresh_seeds=fresh_drawings["seeds_per_case"],
        case_rows=render_cases(ROOT, passed, labels=labels, proofs=proofs),
        proof_cards="\n".join(proof_catalog.render(name, proof, *labels[name]) for name, proof in proofs.items()),
        alternate_cards="\n".join(proof_catalog.render(name, proof, *labels[name], restricted=True)
                                   for name, proof in alternates.items()),
        imo_cohort_rows=imo_student_scores.render(imo_cohorts),
        imo_correct=imo_cohorts["predictions"]["deduction"]["correct"],
        imo_unranked=imo_cohorts["predictions"]["deduction"]["undistinguished"],
        point_correct=imo_cohorts["predictions"]["given_points"]["correct"],
        day_correct=imo_cohorts["predictions"]["day_position"]["correct"],
    )
    template = Template((ROOT / "bench/results-template.html").read_text())
    html = template.substitute(data)
    page = ROOT / "docs/results"
    page.mkdir(exist_ok=True)
    (page / "index.html").write_text(html)
    (RESULTS / "local-cpu/summary.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
