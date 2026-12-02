"""Build the results page and paper insert from recorded per-problem evidence.

Run from the repository root with python -m bench.publish.
"""
import csv
import json
from collections import Counter
from html import escape
from pathlib import Path
from statistics import median
from string import Template

from bench.eval_proposers import problems
from bench import imo_student_scores
from bench.latvia.scanner_records import browser_records
from bench.latvia.case_table import problem_labels, render_cases
from bench.latvia import completed_policies, policy_comparison, proof_catalog, restricted_budget, restricted_deduction, restricted_seeds, student_scores
from bench.latvia.fresh_drawings import frozen_hashes, summarize as summarize_fresh_drawings
from bench.latvia.segment_study import NAME as SEGMENT_CASE, summarize as summarize_segment
from bench.latvia.sample_audit import summarize as summarize_drawings
from bench.latvia import original_replay_report, release_failures
from bench.latvia.paired_results import budget_followup
from bench.latvia.paired_results import analyze as analyze_paired_ar
from bench.latvia.domain_results import complete_coverage, full_domain_results
from pipeline.hf_tool import normalize_preds
from zpd_darbs.scripts.make_figures import BENCH_MODELS, SETS, bench_records

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
MODELS = {"mini": 200, "mini_long": 200, "mid": 200, "small-6300": 200, "small-final": 200, "GenesisGeo": 50, "SmolLM2-360M-Instruct": 50}
SUITES = {"jgex_ag_231": "JGEX-AG-231", "imo": "IMO-AG-30", "imo_102_requires_aux": "IMO auxiliary set"}


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def construction(text):
    """Keep the point name, predicate multiplicity and each argument position."""
    point, sep, body = text.partition(":")
    predicates = normalize_preds(body)
    if sep and point.strip() and predicates:
        return point.strip(), tuple(sorted(p.strip() for p in predicates.split(",")))
    return None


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
    for config, _ in BENCH_MODELS:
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
    for config, _ in BENCH_MODELS:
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


def native_intervention_rows():
    """Generate the appendix for precisely the 13 native deduction saturations."""
    cases = json.loads((RESULTS / "latvia-domains/yuclid-midpoint-sweep/summary.json").read_text())["cases"]
    metadata = json.loads((ROOT / "problems/latvia/geometry_translated/metadata/working-set.json").read_text())
    labels = {row["study_id"]: row["occurrences"][0] for row in metadata}
    alternatives = {
        "latvia/national/1984-85_35/extra/grade08-09/p4": "Atsevišķs orientēto laukumu pierādījums",
        "latvia/national/1992-93_43/extra/grade11/p1": "Trijstūra $ABI$ apvilktās riņķa līnijas centrs",
        "latvia/open/2008-09_36/grade11/p4": "Trīs avotā lietotie viduspunkti kopā",
        "latvia/school/2007-08_58/grade11/p3": "Taišņu $CE$ un $AD$ krustpunkts",
        "latvia/tst/2023_imo/day3/p3": "Divu riņķa līniju otrais krustpunkts un atsevišķs taišņu krustpunkts",
        "latvia/tst/2024_imo/day2/p1": "Taišņu $KF$ un $BC$ krustpunkts",
    }
    if set(alternatives) != {name for name, case in cases.items() if not case["wins"]}:
        raise ValueError("Review the supplemental evidence after changes to midpoint coverage")
    rows = []
    for name, case in cases.items():
        info = labels[name]
        if info["competition"] == "tst":
            competition = "BW" if "_bw/" in name else "IMO"
            label = f"{competition} atlase, {info['year']}."
            if info["day"]:
                label += f", {info['day']}.~diena"
        else:
            competition = {"national": "Valsts", "open": "Atklātā", "school": "Skolas"}[info["competition"]]
            label = f"{competition}, {info['season']}."
            if "/extra/" in name:
                label += ", papildu kārta"
            label += f", {info['difficulty_proxies']['grade'].replace('-', '--')}.~kl."
        label += f", {info['printed_label']}.~uzd."
        wins = case["wins"]
        rank, example = "---", alternatives.get(name)
        if wins:
            first = wins[0]
            rank = str(first["rank"])
            segment = "".join(first["clause"].split()[-2:]).upper()
            example = f"Nogriežņa ${segment}$ viduspunkts"
        rows.append(f"{label} & {case['tested']} & {len(wins)} & {rank} & {example}" + r" \\")
    return "\n".join(rows) + "\n"


def main():
    (ROOT / "zpd_darbs/tables/yuclid_interventions.tex").write_text(native_intervention_rows())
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
    benchmarks = {suite: proof_counts(suite) for suite, _ in SETS}
    jgex = benchmarks["jgex_ag_231"]
    gains = jgex["gains"]
    aux = benchmarks["imo_102_requires_aux"]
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
    acute_rows = json.loads(
        (RESULTS / "latvia-audit/acute-drawings/drawings.json").read_text())["records"]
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

    def model_rows(scores):
        return "\n".join(f'<tr><th scope="row">{escape(name)}</th><td>{s["n"]}</td>'
                         f'<td>{s["top1"]}</td><td><strong>{s["top4"]}</strong></td>'
                         f'<td>{s["relaxed"]}</td><td>{s["seconds"]:.2f}</td></tr>'
                         for name, s in scores.items())
    proof_rows = "\n".join(f'<tr><th scope="row">{SUITES[k]}</th><td>{b["n"]}</td>'
                           f'<td>{b["baseline"]}</td><td>{b["current"]}</td><td>{b["union"]}</td><td>{b.get("repeat_union", "—")}</td></tr>'
                           for k, b in benchmarks.items())
    page = ROOT / "docs/results"
    page.mkdir(exist_ok=True)
    data = dict(proofs=proof_rows, common=model_rows(common), **paired,
                full=model_rows({k:v for k, v in full.items() if v["n"] == 200}),
                empty50=common["mid"]["empty"], empty200=full["mid"]["empty"], overlaps=overlaps,
                mid=full["mid"]["top4"], ag1=ag1["top4"], agseconds=ag1["seconds"], union=jgex["repeat_union"],
                heuristic=gains["heuristics_only"], longgain=gains["mini_long_model"],
                midgain=gains["mid_model"], failures=jgex["followup_cases"], onepoint=jgex["one_aux_gain"],
                extra=jgex["repeat_union"] - jgex["current"],
                accepted=translations["accepted"], accepted_auto=accepted_automatically,
                accepted_by_decision=accepted_by_decision, rejected=translations["rejected"],
                review=translations["review"], candidates=sum(translations.values()))
    proof_table = []
    for key in ("jgex_ag_231", "imo"):
        for name, label in (("small_6300", "Interim (original)"), ("small_paired_interim", "Interim (fixed seed)"), ("small_final", "Final (fixed seed)")):
            proof = benchmarks[key][name]
            proof_table.append(
                f'<tr><th scope="row">{SUITES[key]}</th><td>{label}</td><td>{proof["tested"]}</td>'
                f'<td>{proof["proved"]}</td><td>{len(proof["new_problems"])}</td>'
                f'<td>{proof["combined_union"]}/{benchmarks[key]["n"]}</td></tr>'
            )
    data.update(final_only=paired_checkpoints["final_only"], interim_only=paired_checkpoints["interim_only"],
                validation_rows=f'{split_audit["validation_rows"]:,}', setup_overlaps=split_audit["setup_overlaps"])
    for suite, label in (("jgex_ag_231", "jgex"), ("imo", "imo")):
        pair = benchmarks[suite]["paired_checkpoint_proofs"]
        data[label + "_lost"] = len(pair["interim_only"])
        data[label + "_gained"] = len(pair["final_only"])
    data.update(latvia_cases=latvia["cases"], latvia_common=latvia["proved_by_all"],
                latvia_any=latvia["proved_by_any"],
                distinct_texts=len(set(frozen_hashes().values())), score_cases=len(score_comparisons),
                acute_cases=len(acute_rows), acute_built=sum(row["all_goals_hold"] for row in acute_rows),
                acute_obtuse=sum(len(row["violations"]) for row in acute_rows))
    data.update(long_budget=extra_budget["time_s"], timed_repeats=extra_budget["cases"],
                long_on=extra_budget["outcomes"]["full-deduction"].get("proved", 0),
                long_off=extra_budget["outcomes"]["full_no_ar-deduction"].get("proved", 0))
    data.update(drawings_ok=drawings["outcomes"]["all_goals_hold"], drawings_attempted=drawings["attempts"])
    data.update(fresh_attempts=f"{fresh_drawings['attempts']:,}", fresh_passed=f"{fresh_drawings['all_goals_hold']:,}",
                fresh_unbuilt=fresh_drawings["unbuilt"], fresh_failed=fresh_drawings["failed_goals"],
                fresh_degenerate=fresh_drawings["degenerate"], fresh_seeds=fresh_drawings["seeds_per_case"],
                segment_original=segment_blocks[1]["original"]["all_goals_hold"],
                segment_bounded=segment_blocks[1]["bounded"]["all_goals_hold"])
    passed_by_case = {row["name"]: row["all_goals_hold"] for row in fresh_evidence["records"]}
    data.update(imo_cohort_rows=imo_student_scores.render(imo_cohorts), imo_cohort_years=len(imo_cohorts["editions"]),
                imo_cohort_items=imo_cohorts["matched_items"], imo_proved_higher=imo_cohorts["comparisons"]["proved_higher"],
                imo_same_outcome=imo_cohorts["comparisons"]["same_solver_outcome"])
    data.update(reduced_rules=restricted["reduced_rules"], reduced_wins=restricted["reduced_wins"],
                same_transcripts=restricted["identical"], alternate_routes=restricted["regained_with_different_rules"])
    data.update(seed_cases=seed_study["problems"], seed_runs=seed_study["runs"], seed_proofs=seed_study["proved"],
                seed_matches=seed_study["same_deductions"], seed_redraws=seed_study["changed_drawings"])
    data["restricted_budget_s"] = retest_summary["time_s"]
    labels = problem_labels(ROOT)
    alternates = restricted_deduction.alternate_proofs(RESULTS / "latvia-domains", restricted)
    data["alternate_cards"] = "\n".join(proof_catalog.render(name, proof, *labels[name], restricted=True)
                                        for name, proof in alternates.items())
    hexagon = "latvia/open/2021-22_47/grade09/p3"
    data.update(hex_full=len(proofs[hexagon]["steps"]), hex_short=len(alternates[hexagon]["steps"]))
    data["case_rows"] = render_cases(ROOT, passed_by_case, labels=labels, proofs=proofs)
    data["proof_cards"] = "\n".join(proof_catalog.render(name, proof, *labels[name])
                                     for name, proof in proofs.items())
    data.update(proof_total=catalog_summary["proofs"], proof_goals=catalog_summary["goals"],
                printed_steps=catalog_summary["steps"], linked_steps=catalog_summary["steps_reaching_goals"],
                longest_chain=catalog_summary["longest_chain"])
    data["student_score_rows"] = student_scores.render(score_comparisons)
    data["latvia_rows"] = policy_comparison.table(policy_study)
    policy_off = policy_study["domains"]["full_no_ar"]
    off_counts = {k: v["outcomes"] for k, v in policy_off["policies"].items()}
    data.update(policy_runs=policy_study["runs"], off_wins=len(policy_off["any_wins"]),
                off_heur_timeouts=off_counts["heuristics"]["timeouts"], off_comb_timeouts=off_counts["combined"]["timeouts"],
                off_ded_timeouts=off_counts["deduction"]["timeouts"])
    on, off = "full-deduction", "full_no_ar-deduction"
    original = ar_study["outcomes"]["original"]
    revised = ar_study["outcomes"]["revised_wins"]
    step_counts = ar_study["original_appendix_steps"]
    total_steps = sum(sum(counts.values()) for counts in step_counts.values())
    self_contained = sum(counts["follows"] for counts in step_counts.values())
    recovered = sum(ar_study["restored_by_construction_equations"].values())
    data.update(ar_on=original[on].get("proved", 0), ar_off=original[off].get("proved", 0),
                paired_cases=ar_study["selected"], paired_on=revised[on].get("proved", 0),
                paired_off=revised[off].get("proved", 0), ar_total=total_steps, ar_follow=self_contained,
                ar_recovered=recovered, ar_remaining=total_steps-self_contained-recovered)
    finished_path = RESULTS / "latvia-domains/completed/summary.json"
    data.update(overview_runs=f"{policy_study['runs']:,}", overview_configs=6, overview_distinct=latvia["proved_by_any"],
                overview_scope="in the six full-rule configurations", policy_chart="",
                coverage_anchor="search-policies", coverage_explanation="The results below cover the recorded full-rule runs.")
    data.update(circle_finding="", retry_finding="")
    data["complete_domain_table"] = ""
    schedule_note = ""
    if finished_path.is_file():
        finished = json.loads(finished_path.read_text())
        data["complete_domain_table"], _ = complete_coverage(finished, latvia["cases"])
        frozen_problems = json.loads((finished_path.parent.parent / "inputs.json").read_text())["problems"]
        policy_overlaps = completed_policies.analyze(finished_path.parent, finished, frozen_problems)
        result["latvia_completed_policy_overlap"] = policy_overlaps
        data["complete_domain_table"] += completed_policies.render(policy_overlaps)
        coverage = completed_policies.retry_coverage(finished_path.parent, finished, policy_overlaps)
        result["latvia_retry_coverage"] = coverage
        data["retry_finding"] = f"A later solver fix brought overall coverage to {coverage['across_versions']}."
        extra = len(coverage["additional_problems"])
        added = "one more problem" if extra == 1 else f"{extra} additional problems"
        data.update(overview_runs=f"{finished['runs']:,}", overview_configs=len(finished["configurations"]),
                    overview_distinct=coverage["original_problems"], overview_scope="across all original runs",
                    policy_chart=completed_policies.render_policy_chart(finished), coverage_anchor="complete-search-overlap",
                    coverage_explanation=(f"After we fixed a line-merge error, {coverage['runs']} targeted reruns proved "
                                          f"{added}. Across both engine versions, we have proofs for "
                                          f"{coverage['across_versions']} of {finished['problems']} problems."))
        data["complete_domain_table"] += (
            f"<p>The original solver proved {coverage['original_problems']} distinct problems. "
            f"Of {coverage['runs']} targeted reruns, {coverage['proved_runs']} produced a proof, adding "
            f"{len(coverage['additional_problems'])} distinct problem to the original set. Across both solver "
            f"versions, {coverage['across_versions']} of {finished['problems']} problems have a recorded proof.</p>"
        )
        replay_path = finished_path.parent.parent / "circle-replays.json"
        if replay_path.is_file():
            from bench.latvia.replay_circle_gains import verify

            replays = verify(finished_path.parent, json.loads(replay_path.read_text()))
            result["latvia_circle_replays"] = replays
            circle = policy_overlaps["circles"]
            data["circle_finding"] = (
                f'<article><div class="measure">{len(circle["deduction"])} <span>→</span> '
                f'{len(circle["any_policy"])} <small>problems</small></div>'
                '<h3>Two useful auxiliary points</h3><p>With circle rules and algebra, '
                'a heuristic found a circumcenter and the model proposed a midpoint. '
                'Each point let deduction solve one more problem. Both proofs could be repeated '
                'by giving the solver the point at the start.</p>'
                '<a href="#circle-point-replays">Inspect the constructions</a></article>'
            )
            data["complete_domain_table"] += (
                '<h3 id="circle-point-replays">What did the two extra points do?</h3>'
                '<p>Under the circle rules, the heuristic constructed the circumcenter of triangle BCE '
                'on the 2002–03 grade 7 problem. On the 1999–2000 grade 10 problem, Geo-LM mid proposed '
                'the midpoint of AB. Both problems also have full-rule proofs using the original points.</p>'
                f'<p>We supplied each point to circle-rule deduction with both proposers disabled. '
                f'It proved both goals, reproducing all {replays["matching_transcripts"]} original winning transcripts '
                '(the circumcenter appeared under two policies). '
                '<a href="https://github.com/Sweeeeeeeee/zpd/blob/main/results/latvia-domains/circle-replays.json">'
                'Constructions and replayed proofs</a>.</p>'
            )
        schedule_path = RESULTS / "latvia-domains/execution/baseline.json"
        if schedule_path.is_file():
            schedule = json.loads(schedule_path.read_text())
            initial = sum(len(names) for names in schedule["completed_before_parallel"].values())
            workers = schedule["workers"]
            if initial + len(schedule["scheduled_cases"]) != finished["runs"]:
                raise ValueError("The execution schedule does not cover the completed study")
            data["complete_domain_table"] += (
                f"<p>The first {initial} cases ran one at a time. Later, up to {workers} independent cases ran "
                "on separate physical cores while the laptop had external power. Contention can affect elapsed times "
                "and outcomes near the 60-second limit. "
                '<a href="https://github.com/Sweeeeeeeee/zpd/tree/main/results/latvia-domains/execution">'
                "Execution intervals for each case</a>.</p>"
            )
            schedule_note = (
                f" Pirmie {initial} mēģinājumi notika secīgi, pārējie līdz {workers} procesora kodolos vienlaikus. "
                "Slodze var ietekmēt iznākumu pie laika robežas."
            )
    (RESULTS / "local-cpu/summary.json").write_text(json.dumps(result, indent=2) + "\n")
    data["checkpoint_proofs"] = "\n".join(proof_table)
    data.update(final_step=f'{run["step"]:,}', final_top1=run["top1"], final_top4=run["top4"],
                aux_local=aux["repeat_union"], aux_models=aux["local_two_model_union"],
                aux_unique=len(aux["unique_heuristic_gains"]), aux_arch=aux["union"], aux_heur=aux["gains"]["heuristics_only"],
                aux_long=aux["gains"]["mini_long_model"], aux_mid=aux["gains"]["mid_model"])
    data["small_matches"] = full["small-6300"]["top4"]
    data["small_first"] = full["small-6300"]["top1"]
    data["mid_first"] = full["mid"]["top1"]
    data["build_failures"] = sum(b["build_failures"] for b in benchmarks.values())
    data["engine_errors"] = sum(b["engine_errors"] for b in benchmarks.values())
    data["changed"] = sum(len(b["changed"]) for b in benchmarks.values())
    assets = ROOT / "bench/scanner"
    data["scanner_css"] = (assets / "scanner.css").read_text()
    data["affine_js"] = (assets / "affine.js").read_text()
    data["scanner_js"] = (assets / "scanner.js").read_text()
    data["scanner_records"] = json.dumps(browser_records(finished_path.parent, labels),
                                         ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    external_path = RESULTS / "compare-external/jgex-sixty/summary.json"
    data["external_progress"] = "The external study uses six proposers on the 60 fixed JGEX problems."
    if external_path.is_file():
        external = json.loads(external_path.read_text())
        data["external_progress"] = (
            f"The external CPU study recorded {external['controls_measured']} deduction controls and "
            f"{external['proposer_measured']} of {external['eligible_proposer_cells_known']} eligible model attempts."
        )
    combined_path = RESULTS / "compare-external/ss2-split/first-outcomes.json"
    if combined_path.is_file():
        combined = json.loads(combined_path.read_text())
        counts = combined["by_source"].values()
        initial = sum(c["depth_zero_proofs"] for c in counts)
        added = sum(c["proofs_with_added_construction"] for c in counts)
        data["external_progress"] += (
            f" Across the original local run, Kaggle, SS2 and a second local worker, all {combined['attempts']} conditions"
            f" were measured. In the first complete set, initial deduction returned a proof in {initial} attempts."
            f" A proof followed an added construction in {added} attempts."
        )
    for tag, label in (("cpu-sixty", "SmolLM2"), ("cpu-large-sixty", "GenesisGeo and Qwen")):
        receipt = RESULTS / "compare-cloud" / tag / "verification.json"
        if receipt.is_file():
            counts = json.loads(receipt.read_text())["measured"]
            attempts = sum(counts.values()) - counts["deduction"]
            data["external_progress"] += (
                f" The separate hosted {label} study recorded {counts['deduction']} "
                f"deduction controls and {attempts} model attempts."
            )
            if tag == "cpu-large-sixty" and attempts and counts["genesisgeo"] == attempts:
                data["external_progress"] += " GenesisGeo accounted for all of them. The two Qwen models had zero attempts in this hosted study."
    historical, latvian = original_replay_report.reports(RESULTS / "latvia-domains")
    original_replay_report.case_index(RESULTS / "latvia-domains")
    final_en, final_lv = release_failures.reports(RESULTS / "latvia-domains")
    data["guided_table"] = release_failures.guided_table(RESULTS / "latvia-domains")
    guided_rows = release_failures.guided_paper_rows(RESULTS / "latvia-domains")
    if guided_rows:
        (ROOT / "zpd_darbs/tables/guided_control_rows.tex").write_text(guided_rows + "\n")
    data["original_replays"] = " ".join(filter(None, [historical, final_en]))
    if final_lv:
        (ROOT / "zpd_darbs/tables/final_failure_evidence.tex").write_text(final_lv + "\n")
    (ROOT / "zpd_darbs/tables/original_replays.tex").write_text(latvian + "\n")
    template = Template((ROOT / "bench/results-template.html").read_text())
    (page / "index.html").write_text(template.substitute(data))
    full_deduction = latvia["policies"]["deduction"]
    full_heuristics = latvia["policies"]["heuristics"]
    full_combined = latvia["policies"]["combined"]
    paragraph = (
        f"Pilnajā jomā visas trīs stratēģijas ieguva izdrukas tiem pašiem {latvia['proved_by_all']} ierakstiem "
        f"ar sākotnējiem punktiem. Laiks beidzās attiecīgi {full_deduction['timeouts']}, "
        f"{full_heuristics['timeouts']} un {full_combined['timeouts']} mēģinājumos. "
        "Pēc taisņu apvienošanas kļūdas labojuma izdevās pierādīt uzdevumu par mediānas viduspunktu (1.~pielikums)."
    )
    drawing_paper = (
        f"Skaitliskajā pārbaudē ar {fresh_drawings['seeds_per_case']} jaunām sākumvērtībām katram ierakstam "
        f"konstruktors bez piekļuves mērķiem uzbūvēja {fresh_drawings['all_goals_hold']} no "
        f"{fresh_drawings['attempts']} figūrām. Tajās visās izpildījās formalizētie mērķi. "
        "Atbilstību olimpiādes nosacījumiem pārbaudīja atsevišķi."
    )
    national, open_contest = student_scores.compare(ROOT)
    if [(r["original"], r["revised"]) for r in (national, open_contest)] != [("proved", "proved"), ("errors", "timeouts")]:
        raise ValueError("The solver outcomes no longer match the text of the score comparison")
    national_mean = f"{national['mean']:.2f}".replace(".", ",")
    open_mean = f"{open_contest['mean']:.2f}".replace(".", ",")
    scores_paper = (
        "Divos 2015./16.~gada 9.~klases uzdevumos salīdzinājām skolēnu rezultātus ar dedukcijas iznākumu. "
        f"Valsts olimpiādes 2.~uzdevumā {national['participants']} dalībnieka vidējais vērtējums bija {national_mean} no 10 punktiem, "
        f"atklātās olimpiādes 3.~uzdevumā {open_contest['participants']} dalībnieku vidējais bija {open_mean}. Pirmo uzdevumu pierādīja "
        "abi dzinēja varianti. Otrajā sākotnējais dzinējs apstājās ar kļūdu, labotais dzinējs sasniedza laika limitu. "
        "Atšķirīgās dalībnieku grupas un mazā izlase neļauj novērtēt sakarību starp skolēnu un risinātāja rezultātiem. "
        r"\href{https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Gramatas/Uzd_krajumi/Mat_Sac_4-9_15-16_2016.pdf\#page=147}"
        r"{(Avotiņa un Šuste, 2016, 147.--148.~lpp.)}"
    )
    ar_paper = (
        f"Pēc labojuma visus {data['paired_cases']} sākotnējos pilnās jomas dedukcijas panākumus pārbaudīja vēlreiz. "
        f"Ar algebrisko spriešanu izdrukas ieguva {data['paired_on']} ierakstiem, bez tās -- {data['paired_off']}. "
        f"Pēdējam ierakstam ar AR pietika ar {extra_budget['time_s']}~s budžetu. "
        "Izdrukātā soļa pamatošanai dažkārt vajadzīgas papildu premisas. Piemēram, no $AE/BD=EF/BC$ "
        "seko $EF=BC$, ja izmanto arī konstrukcijā doto vienādību $AE=BD$ "
        r"\atsauce{LU NMS, 2022, 47. olimpiāde, 8.~lpp.}."
    )
    restricted_note = (
        f" No {restricted['reduced_wins']} pierādījumiem jomā bez līdzības {restricted['identical']} "
        "sakrita ar pilnās jomas izdrukām. Vienā no trim atšķirīgajiem pierādījumiem trijstūru līdzību "
        "aizstāja vienādība pēc malas un diviem pieleņķiem. "
        f"Visos {seed_study['same_deductions']} atkārtojumos ar jaunām sākumvērtībām saglabājās secinājumi. "
        f"No diviem laika limita gadījumiem {retest['time_s']}~s atkārtojumā vienam ieguva izdruku."
    )
    sections = [paragraph + restricted_note + schedule_note, drawing_paper, ar_paper, scores_paper]
    (ROOT / "zpd_darbs/tables/latvia_full.tex").write_text("\n\n".join(sections) + "\n")
    imo = benchmarks["imo"]
    s = full["mid"]
    report = (
        r"Atkārtotajā CPU eksperimentā (Intel Core i7-1355U) vērtēti pirmie 200 validācijas piemēri "
        r"ar palīgpunktu. Stingrajā salīdzinājumā saglabāts jaunā punkta vārds un predikātu argumentu "
        r"secība. Predikātu savstarpējā secība rezultātu neietekmē. "
        f"No 200 piemēriem {s['empty']} atsauces bija bez predikātiem. Tās ieskaitītas kā nesakritības. "
        rf"Modelim \texttt{{mid}} pirmais piedāvājums sakrita {s['top1']} gadījumos, vismaz viens "
        f"no četriem -- {s['top4']} gadījumos. Iepriekš lietotais brīvākais kritērijs tajās pašās "
        f"prognozēs deva {s['relaxed']} sakritības no 200. "
        f"Pirmajos 50 piemēros stingrais četru piedāvājumu rādītājs bija {common['mid']['top4']}/50 "
        rf"modelim \texttt{{mid}}, {common['GenesisGeo']['top4']}/50 modelim GenesisGeo un "
        f"{common['SmolLM2-360M-Instruct']['top4']}/50 modelim SmolLM2-360M. "
        f"Atkārtotajā JGEX pārbaudē DD-AR atrisināja {jgex['current']} uzdevumus, bet kopā ar "
        f"atsevišķo palīgpunktu meklējumu rezultātiem pierādīti {jgex['repeat_union']} no {jgex['n']}. "
        f"IMO-AG-30 pieejamajā daļā ar dedukciju pierādīti {imo['current']}, bet pēc papildu "
        f"meklējumiem -- {imo['repeat_union']} no {imo['n']} uzdevumiem."
        "\n\n"
        rf"Modeļa \texttt{{small}} 6300. un {run['step']}. solī pirmais piedāvājums sakrita ar etalonu "
        f"attiecīgi {full['small-6300']['top1']} un {run['top1']} no {run['n']} piemēriem. "
        f"Četros piedāvājumos bija {full['small-6300']['top4']} un {run['top4']} sakritības. "
        f"Abos kontrolpunktos pierādīja {jgex['small_6300']['proved']} no {jgex['small_6300']['tested']} "
        f"sākotnēji neatrisinātajiem JGEX uzdevumiem, bet no {imo['small_6300']['tested']} IMO uzdevumiem "
        f"attiecīgi {imo['small_6300']['proved']} un {imo['small_final']['proved']}. "
        f"Atsevišķajā 101 uzdevuma palīgkonstrukciju kopā dedukcija vien pierādīja "
        f"{aux['current']} uzdevumus, bet trīs papildu meklējumu rezultātu apvienojums -- "
        f"{aux['repeat_union']}. "
        f"AlphaGeometry lokāli pabeidza trīs pārbaudes piemērus (sakritība četros piedāvājumos "
        f"{ag1['top4']}/3). Šī izlase ir par mazu modeļu salīdzināšanai. "
        "Katrā palīgpunkta prognozes uzdevumā bija dota viena etalonkonstrukcija. Iespējami arī citi derīgi risinājumi.\n"
    )
    pair_counts = imo_cohorts["comparisons"]
    report += (
        "\n" r"\newcommand{\starptautiskiePunkti}{"
        f"Sešās IMO salīdzināja {imo_cohorts['matched_items']} uzdevumu formalizācijas ar visu dalībnieku vidējiem "
        f"punktiem, ieskaitot nulles. Katrā no {pair_counts['proved_higher']} pāriem, kuros dedukcija pierādīja "
        f"vienu no abiem uzdevumiem, tam bija augstāks vidējais vērtējums. Pārējos {pair_counts['same_solver_outcome']} "
        r"pāros dedukcijas iznākumi sakrita. Piemēram, 2015. gada 3. un 4.~uzdevuma vidējie bija 0,65 un 4,79 "
        r"no septiņiem punktiem. Dzinējs pierādīja 4.~uzdevumu "
        r"\href{https://www.imo-official.org/results/individual/year/2015/}{(IMO, 2015)}.}" "\n"
    )
    (ROOT / "zpd_darbs/tables/local_eval.tex").write_text(report)


if __name__ == "__main__":
    main()
