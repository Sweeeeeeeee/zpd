"""Freeze and audit a CPU beam-width diagnostic on Windows checkpoints."""

import argparse
import gzip
import json
from pathlib import Path
from random import Random

import numpy as np

from bench.difficulty_analysis import SPLIT, load, reference_format, sha256, split_evidence, strata
from bench.difficulty_proposal_budget import backfill, usable_one_point
from bench.difficulty_windows_batch import STUDIES, load_run
from bench.latvia.scan import write_json


MODELS = {
    "gelu": "test-d16-activation-medium-m4-s32203",
    "swiglu": "test-d16-activation-medium-gated-m4-s32203",
}
WIDTHS = (4, 8)
ARMS = {"beam4": (4, False), "beam8": (8, False), "given-opening": (4, True)}


def select(evidence, split, output):
    test, manifest = split_evidence(split)
    paths = {path.name: path for path in evidence.glob("pc*/artifacts/test-d16-*") if (path / "test.json").is_file()}
    scores = {}
    for study, (seeds, arms) in STUDIES.items():
        for seed in seeds:
            for arm in arms:
                path = paths.get(f"test-d16-{study}-{arm}-s{seed}")
                if path:
                    scores[path.name] = load_run(path, arm, seed, test, manifest)[2]
    if len(scores) != 63:
        raise ValueError(f"Expected 63 frozen study reports, found {len(scores)}")
    values = np.stack(list(scores.values()))
    models = {name: load(paths[job] / "test.json") for name, job in MODELS.items()}
    groups, _, masks = strata(test)
    persistent = ~values[:, :, 1].any(axis=0)
    opening = values[:, :, 6].any(axis=0)
    rare = (values[:, :, 1].sum(axis=0) <= 5) & ~persistent
    random = Random(20261217)
    seen = set()
    rows = []
    for cohort, eligible in (
        ("persistent_with_standalone_opening", persistent & opening),
        ("persistent_without_standalone_opening", persistent & ~opening),
        ("rare_match_control", rare),
    ):
        for kind in ("three_plus", "two"):
            choices = np.flatnonzero(eligible & masks[kind]).tolist()
            random.shuffle(choices)
            selected = []
            for index in choices:
                if groups[index] in seen:
                    continue
                seen.add(groups[index])
                selected.append({"test_row": index, "cohort": cohort, "point_band": kind})
                if len(selected) == 6:
                    break
            if len(selected) != 6:
                raise ValueError(f"Too few distinct figures for {cohort}/{kind}")
            rows.extend(selected)
    inputs = "".join(test[row["test_row"]] + "\n" for row in rows)
    output.mkdir(parents=True, exist_ok=True)
    (output / "beam-inputs.txt").write_text(inputs, encoding="utf-8")
    write_json(output / "beam-design.json", {
        "selection_seed": 20261217, "test_sha256": manifest["sha256"]["test"],
        "inputs_sha256": sha256(inputs.encode()), "widths": WIDTHS, "rows": rows,
        "checkpoints": {name: {"sha256": model["checkpoint_sha256"], "step": model["step"]}
                        for name, model in models.items()},
        "archived_windows_beam4_hits": {
            name: [bool(scores[job][row["test_row"], 1]) for row in rows] for name, job in MODELS.items()},
    })


def staged_counts(model_inputs, baseline_rows, baseline_hits, conditional_hits):
    from pipeline.translate import first_translatable_opening

    policies = {
        "first_standalone": {"proposed": 0, "matches_opening": 0, "exact": 0, "additional_exact": 0},
        "first_translatable_prefix": {"proposed": 0, "matches_opening": 0, "exact": 0, "additional_exact": 0},
    }
    for line, row, baseline, conditional in zip(model_inputs, baseline_rows, baseline_hits, conditional_hits,
                                                strict=True):
        if conditional is None:
            continue
        known = row["target"].partition(";")[0].strip()
        proposed, _ = line.split("<aux>", 1)
        names = {name: name for clause in proposed.split("?", 1)[0].split(";")
                 for name in clause.partition(":")[0].split()}
        standalone = next((candidate["text"] for candidate in row["candidates"] if usable_one_point([candidate])), None)
        prefix = first_translatable_opening(row["candidates"], names)
        for stats, start in zip(policies.values(), (standalone, prefix), strict=True):
            exact = start == known and conditional
            stats["proposed"] += start is not None
            stats["matches_opening"] += start == known
            stats["exact"] += exact
            stats["additional_exact"] += exact and not baseline
    return policies


def observed_staging(output, name, design, model_inputs, baseline, baseline_rows, conditional):
    receipt = load(output / f"{name}-staged.json")
    compressed = (output / f"{name}-staged.jsonl.gz").read_bytes()
    if not (receipt["predictions_sha256"] == sha256(compressed)
            and receipt["data_sha256"] == design["inputs_sha256"]
            and receipt["checkpoint_sha256"] == design["checkpoints"][name]["sha256"]
            and receipt["step"] == design["checkpoints"][name]["step"]
            and receipt["opening_source_sha256"] == baseline["predictions_sha256"]
            and receipt["beam"] == 4 and receipt["device"] == "cpu"
            and receipt["max_new_tokens"] == 64 and receipt["kv_cache"] is False):
        raise ValueError(f"{name}: staged receipt differs from the frozen baseline or decoding protocol")
    predictions = [json.loads(line) for line in gzip.decompress(compressed).splitlines()]
    measures = {"rows": 0, "rows_with_opening": 0, "rows_with_translatable": 0,
                "standalone_exact": 0, "additional_exact": 0, "interleaved_exact_in_four_slots": 0}
    cohorts = {}
    for i, (line, row, baseline_row, matched, applicable) in enumerate(zip(
            model_inputs, predictions, baseline_rows, baseline["hits"], conditional["hits"], strict=True)):
        target = reference_format(line.split("<aux>", 1)[1])
        if row["i"] != i or row["target"] != target or len(row["candidates"]) > 4:
            raise ValueError(f"{name}: staged predictions differ from input at row {i}")
        if applicable is None:
            continue
        measures["rows"] += 1
        candidates = [c for c in row["candidates"] if c["finished"]]
        exact = any(c["text"] == target for c in candidates)
        merged = backfill(baseline_row["candidates"], row["candidates"])
        merged_exact = any(c["text"] == target for c in merged)
        cohort = design["rows"][i]["cohort"]
        counts = cohorts.setdefault(cohort, {"eligible": 0, "additional_exact": 0})
        counts["eligible"] += 1
        counts["additional_exact"] += exact and not matched
        measures["rows_with_opening"] += "opening" in row
        measures["rows_with_translatable"] += any(c["translatable"] for c in candidates)
        measures["standalone_exact"] += exact
        measures["additional_exact"] += exact and not matched
        measures["interleaved_exact_in_four_slots"] += merged_exact
    result = {"predictions_sha256": receipt["predictions_sha256"], "seconds": receipt["seconds"],
              "by_cohort": cohorts, **measures}
    return result


def report(output):
    design = load(output / "beam-design.json")
    inputs = (output / "beam-inputs.txt").read_bytes()
    rows = design["rows"]
    model_inputs = inputs.decode().splitlines()
    if sha256(inputs) != design["inputs_sha256"]:
        raise ValueError("Beam inputs differ from the frozen design")
    result = {"design": design, "models": {}}
    for name in MODELS:
        arms = {}
        baseline_rows = None
        for arm, (width, with_opening) in ARMS.items():
            stem = output / f"{name}-{arm}"
            metrics = load(stem.with_suffix(".json"))
            compressed = stem.with_suffix(".jsonl.gz").read_bytes()
            if not (metrics["predictions_sha256"] == sha256(compressed)
                    and metrics["data_sha256"] == design["inputs_sha256"]
                    and metrics["checkpoint_sha256"] == design["checkpoints"][name]["sha256"]
                    and metrics["step"] == design["checkpoints"][name]["step"]
                    and metrics["beam"] == width and metrics["device"] == "cpu"
                    and metrics.get("given_first_clause", False) is with_opening
                    and metrics["max_new_tokens"] == 64 and metrics["kv_cache"] is False):
                raise ValueError(f"{stem}: unexpected evaluation receipts")
            predictions = [json.loads(line) for line in gzip.decompress(compressed).splitlines()]
            if arm == "beam4":
                baseline_rows = predictions
            hits = []
            for index, (line, row) in enumerate(zip(model_inputs, predictions, strict=True)):
                target = reference_format(line.split("<aux>", 1)[1])
                if row["target"] != target or row["i"] != index or len(row["candidates"]) > width:
                    raise ValueError(f"{stem}: predictions differ from input at row {index}")
                if with_opening and not target.partition(";")[2].strip():
                    if row["candidates"] or row.get("reason") != "one_clause_target":
                        raise ValueError(f"{stem}: one-clause targets cannot provide a continuation")
                    hits.append(None)
                else:
                    hits.append(any(c["finished"] and c["text"] == target for c in row["candidates"]))
            if (sum(hit is True for hit in hits) != metrics["beam_hits"]
                    or hits.count(None) != metrics.get("one_clause_targets_skipped", 0)):
                raise ValueError(f"{stem}: exact-match count disagrees with receipt")
            arms[arm] = {"hits": hits, "seconds": metrics["seconds"],
                           "predictions_sha256": metrics["predictions_sha256"]}
        comparisons = {}
        for cohort in sorted({row["cohort"] for row in rows}):
            comparisons[cohort] = {}
            for arm in ("beam8", "given-opening"):
                outcomes = [(a, b) for row, a, b in zip(rows, arms["beam4"]["hits"], arms[arm]["hits"], strict=True)
                            if row["cohort"] == cohort and b is not None]
                comparisons[cohort][arm] = {
                    "figures": len(outcomes), "beam4_hits": sum(a for a, _ in outcomes),
                    "hits": sum(b for _, b in outcomes), "recovered": sum(b and not a for a, b in outcomes),
                    "lost": sum(a and not b for a, b in outcomes),
                }
        archived = design["archived_windows_beam4_hits"][name]
        result["models"][name] = {
            "arms": arms, "cohorts": comparisons,
            "windows_cpu_beam4_disagreements": sum(a != b for a, b in zip(archived, arms["beam4"]["hits"], strict=True)),
            "staged_exact_results": staged_counts(model_inputs, baseline_rows, arms["beam4"]["hits"],
                                                  arms["given-opening"]["hits"]),
        }
        if (output / f"{name}-staged.json").is_file():
            observed = observed_staging(output, name, design, model_inputs, arms["beam4"], baseline_rows,
                                        arms["given-opening"])
            result["models"][name]["observed_staged"] = observed
    write_json(output / "beam-comparison.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--select-from", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    if args.select_from:
        select(args.select_from, args.split, args.output)
    else:
        report(args.output)
