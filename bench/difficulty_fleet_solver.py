"""Compare saved fleet proposals in a bounded symbolic search."""

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path

from bench.difficulty_analysis import SPLIT, split_evidence, strata
from bench.difficulty_beam_width import MODELS, read_beam, select
from bench.difficulty_fleet_ensemble import load_rows
from bench.difficulty_fleet_horizon import REFERENCE
from bench.difficulty_fleet_replication import collect_studies
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.difficulty_scanner_mix import attempt, check_proof, settings
from bench.difficulty_staged_solver import original_jgex
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread
from datagen.audit_genesisgeo_split import example_keys
from pipeline.solve import Budget, SolveResult
from pipeline.translate import UntranslatableAux, aux_to_clauses


CONTRAST = ("medium-m4-k10", "medium-gated-m4-k10")
ARMS = ("given", "gelu", "swiglu", "mixed")
CONTINUATION_ARMS = ("given", "ordinary", "continuation")
BUDGET = Budget(time_s=24, load_s=15, cpu_s=34, memory_mb=1024)
SELECTION = "zpd-dec19-saved-mixed-proof-v1"
CONTINUATION_SELECTION = "zpd-dec19-saved-continuation-proof-v1"


def translate(messages, names):
    output = []
    for candidate in messages:
        if not (candidate["finished"] and candidate["translatable"]):
            continue
        text = candidate["text"]
        if any(len(part.partition(":")[2].split(",")) > 2 for part in text.split(";")):
            continue
        try:
            clauses = aux_to_clauses(text, names)
        except UntranslatableAux:
            continue
        if clauses not in output:
            output.append(clauses)
    return output


def freeze(evidence, split_path, limit):
    test, split = split_evidence(split_path)
    _, _, masks = strata(test)
    studies = [study for study in collect_studies(evidence, test, split)
               if study["phase"] == "dec17" and study["arms"] == CONTRAST and study["pairs"]]
    study, = studies
    seeds = sorted(study["pairs"])
    seed = seeds[len(seeds) // 2]
    pair = study["pairs"][seed]
    left, right = (load_rows(evidence, study, arm) for arm in pair)
    eligible, exclusions = [], Counter()
    for i, (line, a, b) in enumerate(zip(test, left, right, strict=True)):
        mix = backfill(a["candidates"], b["candidates"])
        if not mix:
            exclusions["no_mixed_beam"] += 1
            continue
        try:
            problem, names = original_jgex(line)
        except ValueError:
            exclusions["original_translation"] += 1
            continue
        gelu, swiglu, mixed = (translate(candidates, names) for candidates in (a["candidates"], b["candidates"], mix))
        if not gelu or not mixed or gelu == mixed:
            exclusions["no_difference_between_usable_gelu_and_mixed"] += 1
            continue
        figure = sha256(repr(example_keys(line)[1]).encode()).hexdigest()
        rank = sha256(f"{SELECTION}:{split['sha256']['test']}:{figure}:{i}".encode()).hexdigest()
        mixed_hit = bool(first_hit({"candidates": mix, "target": a["target"]}))
        if masks["one"][i]:
            band = "one_point"
        elif mixed_hit and not first_hit(a):
            band = "multi_point_mixed_hit_gelu_miss"
        else:
            band = "other_multi_point"
        eligible.append((rank, {"row": i, "figure_sha256": figure, "band": band, "problem": problem,
                                 "proposals": {"given": [], "gelu": gelu, "swiglu": swiglu, "mixed": mixed}}))
    selected, used, counts = [], set(), Counter()
    for band in ("multi_point_mixed_hit_gelu_miss", "other_multi_point", "one_point"):
        for _, case in sorted(eligible):
            figure = case["figure_sha256"]
            if case["band"] != band or figure in used:
                continue
            used.add(figure)
            selected.append(case)
            counts[band] += 1
            if counts[band] == limit:
                break
    return {"selection": SELECTION, "test_sha256": split["sha256"]["test"], "seed": seed,
            "checkpoints": [arm[1]["checkpoint_sha256"] for arm in pair],
            "predictions": [arm[1]["predictions_sha256"] for arm in pair],
            "eligible": dict(Counter(case["band"] for _, case in eligible)), "excluded": dict(exclusions),
            "selected": dict(counts), "cases": selected}


def freeze_continuation(evidence, folder, model, split_path, limit):
    test, split = split_evidence(split_path)
    manifest, _ = select(test, split["sha256"]["test"], 256)
    sample = [test[row] for row in manifest["rows"]]
    design = json.loads((folder / "design.json").read_bytes())
    checkpoint = design["checkpoints"][MODELS.index(model)]
    baseline, before = read_beam(folder, model, 4, sample, manifest, checkpoint)
    continued, after = read_beam(folder, model, 4, sample, manifest, checkpoint, mode="proposed",
                                 opening_hash=before["predictions_sha256"])
    reference, = (study for study in collect_studies(evidence, test, split, phases=("dec17",))
                  if study["arms"] == REFERENCE and study["pairs"])
    independent = [left for left, _ in reference["pairs"].values() if left[1]["checkpoint_sha256"] != checkpoint]
    if not independent:
        raise ValueError("No independent reference checkpoints remain.")
    ranks, excluded = [], Counter()
    multi = set(manifest["bands"]["multiple"])
    for row, original, ordinary, staged in zip(manifest["rows"], sample, baseline, continued, strict=True):
        if row not in multi:
            continue
        mixed = backfill(ordinary["candidates"], staged["candidates"])
        if first_hit(ordinary) or not first_hit({"target": ordinary["target"], "candidates": mixed}):
            excluded["continuation_did_not_add_a_reference_hit"] += 1
            continue
        try:
            problem, names = original_jgex(original)
        except ValueError:
            excluded["original_translation"] += 1
            continue
        before_proposals, after_proposals = (translate(candidates, names) for candidates in (ordinary["candidates"], mixed))
        if not after_proposals or before_proposals == after_proposals:
            excluded["no_difference_between_translated_beams"] += 1
            continue
        seen = any(outcomes[row, 1] for _, _, outcomes in independent)
        band = "some_reference_matches" if seen else "zero_reference_matches"
        figure = sha256(repr(example_keys(original)[1]).encode()).hexdigest()
        order = sha256(f"{CONTINUATION_SELECTION}:{manifest['test_sha256']}:{figure}".encode()).hexdigest()
        ranks.append((order, {"row": row, "figure_sha256": figure, "band": band, "problem": problem,
                              "proposals": {"given": [], "ordinary": before_proposals, "continuation": after_proposals}}))
    selected, counts = [], Counter()
    for _, case in sorted(ranks):
        band = case["band"]
        if counts[band] < limit:
            selected.append(case)
            counts[band] += 1
    return {"selection": CONTINUATION_SELECTION, "test_sha256": manifest["test_sha256"], "seed": design["seed"],
            "checkpoints": [checkpoint], "model": model, "arms": list(CONTINUATION_ARMS), "sample_sha256": manifest["data_sha256"],
            "predictions": [receipt["predictions_sha256"] for receipt in (before, after)],
            "reference_predictions_sha256": [receipt["predictions_sha256"] for _, receipt, _ in independent],
            "eligible": dict(Counter(case["band"] for _, case in ranks)), "excluded": dict(excluded),
            "selected": dict(counts), "cases": selected}


def config_for(config, problem, proposals):
    options = deepcopy(config)
    engine = options["tools"]["ddar"]["options"]
    engine.update(initial_slice_s=6 if proposals else 20, candidate_slice_s=5,
                  source_review={"draft_sha256": sha256(problem.encode()).hexdigest(), "checks": []})
    if proposals:
        options["tools"]["cached"] = {"class": "bench.difficulty_staged_solver:CachedProposals",
                                     "options": {"proposals": proposals}}
        options["proposer_order"] = ["cached"]
    else:
        options["search"].update(max_depth=0, branching=0, max_ddar_calls=1)
    return options


def solve_study(design_path, output):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Pin this study to one logical CPU.")
    raw = design_path.read_bytes()
    design = json.loads(raw)
    arms = tuple(design.get("arms", ARMS))
    if arms not in (ARMS, CONTINUATION_ARMS):
        raise ValueError("Unknown symbolic comparison arms.")
    config, rules = settings({}, (0, 0))
    source_paths = ("bench/difficulty_fleet_solver.py", "bench/difficulty_scanner_mix.py", "bench/difficulty_staged_solver.py",
                    "bench/scanner_auxiliary.py", "bench/scanner_certificate.py", "bench/scanner_replay.py",
                    "pipeline/tools.py", "pipeline/solve.py")
    meta = {"design_sha256": sha256(raw).hexdigest(), "budget": vars(BUDGET), "seed": design["seed"],
            "checkpoints": design["checkpoints"], "prediction_sha256": design["predictions"],
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in source_paths}}
    if "arms" in design:
        meta["arms"] = list(arms)
    control = {"row": "control", "problem": "a b = segment a b; m = midpoint m a b ? cong a m b m",
               "band": "control", "proposals": {arm: [] for arm in arms}}
    records = []
    with measurements(output, meta) as get:
        for i, case in enumerate([control, *design["cases"]]):
            start = i % len(arms)
            measured, unique = {}, {}
            for arm in (*arms[start:], *arms[:start]):
                proposals = case["proposals"][arm]
                key = tuple(map(tuple, proposals))
                if key not in unique:
                    options = config_for(config, case["problem"], proposals)
                    unique[key] = get(case["row"], arm, lambda: attempt(case["problem"], options, rules, BUDGET))
                measured[arm] = unique[key]
            figures = {json.dumps(result["original_figure"], sort_keys=True) for result in measured.values() if result["original_figure"]}
            if len(figures) > 1:
                raise ValueError(f"The policies used different original drawings for row {case['row']}.")
            records.append({**case, "same_original_figure": len(figures) == 1 and all(r["original_figure"] for r in measured.values()),
                            "distinct_attempts": len(unique), "results": measured})
            print(case["row"], case["band"], [(arm, measured[arm]["transcript"], measured[arm]["verification"]["status"])
                                             for arm in arms], flush=True)
        counts = {arm: dict(Counter(outcome(row["results"][arm]) for row in records[1:])) for arm in arms}
        write_json(output, {**meta, "counts": counts, "records": records})


def outcome(result):
    if result["verification"]["status"] == "verified":
        return "verified"
    if result["transcript"]:
        return "unchecked_transcript"
    return (result["reason"] or "no transcript").split(" (")[0]


def recheck(raw_path):
    raw = raw_path.read_bytes()
    study = json.loads(raw)
    _, allowed = settings({}, (0, 0))
    records = []
    for row in study["records"]:
        arms = {}
        for arm, result in row["results"].items():
            transcript = result["transcript"]
            saved = SolveResult(solved=transcript, proof=result["proof"], aux=result["aux"],
                                wall_time=result["wall_time_s"], peak_memory_mb=result["peak_memory_mb"],
                                cpu_time=0, depth=len(result["aux"]))
            check = check_proof(row["problem"], saved, allowed, decoded=True)
            arms[arm] = {"outcome": outcome(result), "transcript": transcript,
                         "deduction_starts": result["deduction_starts"], "wall_time_s": result["wall_time_s"],
                         "auxiliary_branch": bool(result["aux"]) if transcript else None,
                         "recheck": check["status"], "reason": check.get("reason"),
                         "blocked_at": {field: check[field] for field in ("assumption", "predicate", "step", "rule")
                                        if field in check},
                         "checked_steps": len(check.get("steps", ())) if check["status"] == "verified" else None}
        records.append({"row": row["row"], "band": row["band"], "same_original_figure": row["same_original_figure"],
                        "distinct_attempts": row["distinct_attempts"], "arms": arms})
    control, *cases = records
    if control["band"] != "control" or any(arm["recheck"] != "verified" for arm in control["arms"].values()):
        raise ValueError("The saved positive control did not pass the revised checker.")
    summary = {}
    for arm in study.get("arms", ARMS):
        values = [row["arms"][arm] for row in cases]
        summary[arm] = {"outcomes": dict(Counter(item["outcome"] for item in values)),
                        "verified_after_recheck": sum(item["recheck"] == "verified" for item in values),
                        "transcripts_from_auxiliary_branches": sum(item["auxiliary_branch"] is True for item in values),
                        "cases_reaching_candidate_deduction": sum(item["deduction_starts"] > 1 for item in values)}
    return {"input_sha256": sha256(raw).hexdigest(), "design_sha256": study["design_sha256"],
            "checkpoints": study["checkpoints"], "seed": study["seed"], "budget": study["budget"],
            "source_sha256": study["source_sha256"],
            "recheck_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest()
                               for name in ("bench/difficulty_fleet_solver.py", "bench/difficulty_scanner_mix.py",
                                            "bench/scanner_certificate.py", "bench/scanner_auxiliary.py",
                                            "bench/scanner_replay.py")},
            "same_figure_cases": sum(row["same_original_figure"] for row in cases),
            "summary": summary, "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    lanes = subcommands.add_parser("freeze")
    lanes.add_argument("evidence", type=Path)
    lanes.add_argument("output", type=Path)
    lanes.add_argument("--split", type=Path, default=SPLIT)
    lanes.add_argument("--per-band", type=int, default=14)
    continuation = subcommands.add_parser("freeze-continuation")
    continuation.add_argument("evidence", type=Path)
    continuation.add_argument("folder", type=Path)
    continuation.add_argument("model", choices=MODELS)
    continuation.add_argument("output", type=Path)
    continuation.add_argument("--split", type=Path, default=SPLIT)
    continuation.add_argument("--per-band", type=int, default=10)
    run = subcommands.add_parser("run")
    run.add_argument("design", type=Path)
    run.add_argument("output", type=Path)
    replay_saved = subcommands.add_parser("recheck")
    replay_saved.add_argument("results", type=Path)
    replay_saved.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action in ("freeze", "freeze-continuation"):
        if args.per_band < 1:
            parser.error("--per-band must be positive")
        design = (freeze(args.evidence, args.split, args.per_band) if args.action == "freeze" else
                  freeze_continuation(args.evidence, args.folder, args.model, args.split, args.per_band))
        write_json(args.output, design)
    elif args.action == "run":
        solve_study(args.design, args.output)
    else:
        write_json(args.output, recheck(args.results))
