"""Compare saved four-slot policies at different upstream training costs."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import DIFFICULTY, ROOT, SPLIT, kaggle_models, load, prediction_evidence, split_evidence, strata
from bench.difficulty_fleet_replication import BANDS, collect_studies, paired_intervals, rounded
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.latvia.scan import write_json


def load_rows(evidence, study, arm):
    receipt = arm[1]
    raw = (evidence / study["slot"] / "artifacts" / receipt["evaluation"] / "test-predictions.jsonl.gz").read_bytes()
    if sha256(raw).hexdigest() != receipt["predictions_sha256"]:
        raise ValueError("Beam receipt changed after the paired audit.")
    return [json.loads(line) for line in gzip.decompress(raw).splitlines()]


def mixed_rows(left, right):
    mix = []
    for a, b in zip(left, right, strict=True):
        if a["target"] != b["target"]:
            raise ValueError("The replayed beams have different test references.")
        first, second = first_hit(a), first_hit(b)
        hit = 0 < first <= 2 or 0 < second <= 2
        x, y = a["candidates"], b["candidates"]
        target = a["target"]
        order_ab = any(item["text"] == target for item in backfill(x, y))
        order_ba = any(item["text"] == target for item in backfill(y, x))
        mix.append((hit, (int(order_ab) + int(order_ba)) / 2))
    return np.asarray(mix)


def outcomes(baselines, proposals, groups, masks, bands=BANDS):
    output = {}
    for band in bands:
        mask = masks[band]
        baseline = baselines[:, mask]
        arms = proposals[:, mask, :]
        row = {"rows": int(mask.sum()), "baseline_rate": rounded(baseline.mean())}
        for i, method in enumerate(("two_ranks_each", "alternate_with_distinct_backfill")):
            delta = arms[:, :, i] - baseline
            row[method] = {"rate": rounded(arms[:, :, i].mean()), "delta": rounded(delta.mean()),
                           **paired_intervals(delta, groups[mask])}
        output[band] = row
    return output


def budget_comparison(evidence, study, groups, masks):
    pairs = study["pairs"]
    seeds = sorted(study["planned"] if study["phase"] == "dec19-small-5k-ensemble" else pairs)
    blocks, ratios, reference, alternatives = [], [], [], []
    for a, b in zip(seeds[::2], seeds[1::2]):
        if a not in pairs or b not in pairs:
            continue
        short_a, long_a = pairs[a]
        short_b, long_b = pairs[b]
        alternatives.append(mixed_rows(load_rows(evidence, study, short_a), load_rows(evidence, study, short_b)))
        reference.append((long_a[2][:, 1] + long_b[2][:, 1]) / 2)
        blocks.append([a, b])
        seconds = [arm[1]["training_seconds"] for arm in (short_a, short_b, long_a, long_b)]
        if all(value is not None for value in seconds):
            ratios.append((seconds[0] + seconds[1]) / ((seconds[2] + seconds[3]) / 2))
    return {"baseline": "one long checkpoint averaged across the two seeds in each block",
            "alternatives": "two short checkpoints trained independently with the same two seeds",
            "seed_blocks": blocks, "timed_blocks": len(ratios), "training_cost_ratio": rounded(median(ratios)) if ratios else None,
            "bands": outcomes(np.asarray(reference), np.asarray(alternatives), groups, masks)}


def activation_comparison(evidence, study, groups, masks):
    pairs = study["pairs"]
    heldout = sorted(pairs)
    middle = len(heldout) // 2
    reference = np.asarray([[arm[2][:, 1] for arm in pairs[seed]] for seed in heldout])
    chosen = int(reference[:middle, 1, :].mean() > reference[:middle, 0, :].mean())
    proposals = [mixed_rows(*(load_rows(evidence, study, arm) for arm in pairs[seed])) for seed in heldout[middle:]]
    return {"baseline": study["arms"][chosen], "selection_seeds": heldout[:middle], "evaluation_seeds": heldout[middle:],
            "selection": "Choose one single-checkpoint recipe by overall exact matching in the first seed half.",
            "bands": outcomes(reference[middle:, chosen, :], np.asarray(proposals), groups, masks)}


def archived_kaggle(path, test, test_hash, groups, masks, bands=BANDS):
    prior = {row["model"]: row for row in load(DIFFICULTY / "dec09-model-test/top-four-current.json")["models"]}
    original, replica = {}, {}
    for model, profile in (("Medium", "medium"), ("Medium SwiGLU", "medium-gated")):
        record = prior[model]
        prediction = ROOT / record["eval_source"]
        receipt, raw = load(prediction.parent / "test.json"), prediction.read_bytes()
        if any(record[key] != receipt[key] for key in ("checkpoint_sha256", "step")):
            raise ValueError(f"Archived checkpoint provenance differs for {model}.")
        values = prediction_evidence(test, receipt, raw, test_hash)
        original[profile] = (receipt, values, [json.loads(row) for row in gzip.decompress(raw).splitlines()])
    with ZipFile(path) as evidence:
        for profile, seed, receipt, values in kaggle_models(test, test_hash, path):
            rows = evidence.read(f"{profile}/test-predictions.jsonl.gz")
            replica[profile] = (receipt, values, [json.loads(row) for row in gzip.decompress(rows).splitlines()])
    variants = [original, replica]
    if any(set(records) != {"medium", "medium-gated"} for records in variants):
        raise ValueError("The archived Kaggle comparison requires a complete pair per seed.")
    reference = np.asarray([records["medium"][1][:, 1] for records in variants])
    proposals = np.asarray([mixed_rows(records["medium"][2], records["medium-gated"][2]) for records in variants])
    return {"scope": "Independent archived Kaggle training and predictions. Two matched seed pairs.",
            "archive_sha256": sha256(path.read_bytes()).hexdigest(), "seeds": [2, seed],
            "baseline": "one Medium GELU checkpoint per seed", "bands": outcomes(reference, proposals, groups, masks, bands),
            "multi_point_baseline_by_seed": list(map(rounded, reference[:, masks["multiple"]].mean(axis=1))),
            "multi_point_mixed_by_seed": list(map(rounded, proposals[:, masks["multiple"], 1].mean(axis=1))),
            "checkpoint_sha256": [[row[0]["checkpoint_sha256"] for row in records.values()] for records in variants]}


def audit(evidence, split_path, kaggle_archive=None, phases=()):
    test, split = split_evidence(split_path)
    groups, _, masks = strata(test)
    comparisons = []
    for study in collect_studies(evidence, test, split, phases=phases):
        n = len(study["pairs"])
        if n < 6:
            continue
        left, right = study["arms"]
        if left.rsplit("-k", 1)[0] == right.rsplit("-k", 1)[0]:
            report = budget_comparison(evidence, study, groups, masks)
        elif right == left.replace("medium-", "medium-gated-", 1):
            report = activation_comparison(evidence, study, groups, masks)
        else:
            continue
        comparisons.append({"phase": study["phase"], "arms": study["arms"], **report})
    result = {"test_sha256": split["sha256"]["test"], "proposal_slots": 4,
            "scope": "Replay of already decoded beams. Decoding cost is not held constant.",
            "comparisons": sorted(comparisons, key=lambda row: (row["phase"], row["arms"]))}
    if kaggle_archive:
        result["archived_kaggle"] = archived_kaggle(kaggle_archive, test, split["sha256"]["test"], groups, masks)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-archive", type=Path)
    parser.add_argument("--phase", action="append", default=[])
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, args.kaggle_archive, args.phase))
