"""Compare rank order and opening diversity using the same two saved beams."""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import (
    DIFFICULTY, PROFILES, ROOT, SPLIT, clustered_samples, interval, kaggle_models, load,
    prediction_evidence, split_evidence, strata,
)
from bench.difficulty_proposal_budget import backfill
from bench.difficulty_windows_batch import STUDIES, load_run, matched
from bench.latvia.scan import write_json


POINT_BANDS = ("all", "one", "two", "three_plus", "multiple")


def opening_order(items):
    distinct, repeats, seen = [], [], set()
    for candidate in items:
        opening = candidate["text"].partition(";")[0].strip()
        if opening in seen:
            repeats.append(candidate)
        else:
            distinct.append(candidate)
            seen.add(opening)
    return distinct + repeats


def pair_scores(raw_beams):
    beams = ([json.loads(line) for line in gzip.decompress(raw).splitlines()] for raw in raw_beams)
    outcomes = []
    for left, right in zip(*beams, strict=True):
        if left["target"] != right["target"] or left["i"] != right["i"]:
            raise ValueError("The paired beam rows disagree")
        target = left["target"]
        opening = target.partition(";")[0].strip()
        candidates = backfill(left["candidates"], right["candidates"], limit=8)
        policies = []
        for delivered in (candidates[:4], opening_order(candidates)[:4]):
            first = {item["text"].partition(";")[0].strip() for item in delivered}
            policies.append([target in {item["text"] for item in delivered}, opening in first,
                             any(item["translatable"] for item in delivered), len(first)])
        outcomes.append(policies)
    return np.asarray(outcomes, dtype=np.int64)


def report(pairs, groups, partitions):
    scores = np.stack([record[1] for record in pairs.values()])
    summary = {}
    for band in POINT_BANDS:
        mask = partitions[band]
        ranks, diversity = np.moveaxis(scores[:, mask], 2, 0)
        diff = (scores[:, :, 1, 0] - scores[:, :, 0, 0]).mean(axis=0)
        summary[band] = {
            "rows_per_seed": int(mask.sum()),
            "rank_order_exact": round(float(ranks[:, :, 0].mean()), 6),
            "opening_diversity_exact": round(float(diversity[:, :, 0].mean()), 6),
            "delta_exact": round(float(diff[mask].mean()), 6),
            "fixed_seeds_figure_bootstrap_95": interval(clustered_samples(diff, mask, groups)),
            "exact_gains": int(((diversity[:, :, 0] == 1) & (ranks[:, :, 0] == 0)).sum()),
            "exact_losses": int(((diversity[:, :, 0] == 0) & (ranks[:, :, 0] == 1)).sum()),
            "rank_order_opening": round(float(ranks[:, :, 1].mean()), 6),
            "opening_diversity_opening": round(float(diversity[:, :, 1].mean()), 6),
            "rank_order_translatable": round(float(ranks[:, :, 2].mean()), 6),
            "opening_diversity_translatable": round(float(diversity[:, :, 2].mean()), 6),
            "rank_order_distinct_openings": round(float(ranks[:, :, 3].mean()), 6),
            "opening_diversity_distinct_openings": round(float(diversity[:, :, 3].mean()), 6),
        }
    return {"seeds": {seed: {"checkpoints": provenance, "multi_point_exact_hits":
                            pair[partitions["multiple"], :, 0].sum(axis=0).tolist()}
                      for seed, (provenance, pair) in pairs.items()}, "strata": summary}


def windows_pairs(evidence, test, split):
    seeds, arms = STUDIES["activation"]
    pairs = {}
    for seed in seeds:
        runs, beams = [], []
        for arm in arms:
            job = f"test-d16-activation-{arm}-s{seed}"
            path, = evidence.glob(f"pc*/artifacts/{job}")
            runs.append(load_run(path, arm, seed, test, split))
            beams.append((path / "test-predictions.jsonl.gz").read_bytes())
        matched(*runs, "activation")
        pairs[seed] = ([run[1]["checkpoint_sha256"] for run in runs], pair_scores(beams))
    return pairs


def kaggle_pairs(archive, test, split):
    data_hash = split["sha256"]["test"]
    prior = {item["model"]: item for item in load(DIFFICULTY / "dec09-model-test/top-four-current.json")["models"]}
    names = ("Medium", "Medium SwiGLU")
    digests, beams = [], []
    for name in names:
        item = prior[name]
        path = ROOT / item["eval_source"]
        receipt = load(path.parent / "test.json")
        raw = path.read_bytes()
        prediction_evidence(test, receipt, raw, data_hash)
        if receipt["checkpoint_sha256"] != item["checkpoint_sha256"] or receipt["step"] != item["step"]:
            raise ValueError(f"{name}: saved Kaggle checkpoint differs")
        digests.append(receipt["checkpoint_sha256"])
        beams.append(raw)
    pairs = {2: (digests, pair_scores(beams))}
    replicas = {(seed, profile): receipt["checkpoint_sha256"] for profile, seed, receipt, _
                in kaggle_models(test, data_hash, archive)}
    with ZipFile(archive) as source:
        digests = [replicas[11, profile] for profile in PROFILES]
        beams = [source.read(f"{profile}/test-predictions.jsonl.gz") for profile in PROFILES]
    return {**pairs, 11: (digests, pair_scores(beams))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-archive", type=Path)
    args = parser.parse_args()
    test, split = split_evidence(args.split)
    groups, _, partitions = strata(test)
    results = {"test_sha256": split["sha256"]["test"], "delivery_limit": 4,
               "windows": report(windows_pairs(args.evidence, test, split), groups, partitions)}
    if args.kaggle_archive:
        results["archived_kaggle"] = report(kaggle_pairs(args.kaggle_archive, test, split), groups, partitions)
    write_json(args.output, results)


if __name__ == "__main__":
    main()
