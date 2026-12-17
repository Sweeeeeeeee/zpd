"""Predict persistent Windows misses from archived Kaggle proposals."""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import PROFILES, SPLIT, archive_models, kaggle_models, sha256, split_evidence, strata
from bench.difficulty_equivalent_proposals import windows_runs
from bench.difficulty_predictability import FOLDS, VISIBLE, features, fit, scores
from bench.difficulty_proposal_predictability import ARCHIVE, PREDICTIONS, point_count, proposal_features, routed
from bench.latvia.scan import write_json


def one_beam(raw):
    rows = []
    for line in gzip.decompress(raw).splitlines():
        finished = [item for item in json.loads(line)["candidates"] if item["finished"]]
        sizes = [point_count(item["text"]) for item in finished]
        openings = {item["text"].partition(";")[0] for item in finished}
        rows.append((len(finished), sum(item["translatable"] for item in finished), len(openings),
                     np.mean(sizes) if sizes else 0, max(sizes, default=0)))
    return np.asarray(rows, dtype=float)


def evaluate(base, replicate, outcomes, folds):
    direct, transfer = np.zeros(len(outcomes)), np.zeros(len(outcomes))
    for fold in range(FOLDS):
        heldout = folds == fold
        train = ~heldout
        direct[heldout] = fit(base[train], outcomes[train], base[heldout])
        transfer[heldout] = fit(base[train], outcomes[train], replicate[heldout])
    return {"seed2_features": {**scores(outcomes, direct, folds), **routed(outcomes, direct, folds)},
            "seed11_features": {**scores(outcomes, transfer, folds), **routed(outcomes, transfer, folds)}}


def audit(evidence, kaggle_archive, split_path):
    test, split = split_evidence(split_path)
    checkpoint_hits = []
    windows = []
    for _, receipt, outcomes in windows_runs(evidence, test, split):
        checkpoint_hits.append(outcomes[:, 1])
        windows.append(receipt["checkpoint_sha256"])
    misses = ~np.stack(checkpoint_hits).any(axis=0)
    data_hash = split["sha256"]["test"]
    sources = {(seed, name): receipt["checkpoint_sha256"] for name, seed, receipt, _ in archive_models(test, data_hash)
               if name in PROFILES}
    sources.update({(seed, name): receipt["checkpoint_sha256"]
                    for name, seed, receipt, _ in kaggle_models(test, data_hash, kaggle_archive)})
    if set(sources) != {(seed, name) for seed in (2, 11) for name in PROFILES} or set(windows) & set(sources.values()):
        raise ValueError("Expected two Kaggle pairs independent of the Windows checkpoints.")
    values, folds, figures = features(test)
    early = proposal_features(lambda name: (ARCHIVE / name).read_bytes())
    early_single = one_beam((ARCHIVE / "medium" / PREDICTIONS).read_bytes())
    with ZipFile(kaggle_archive) as bundle:
        later = proposal_features(bundle.read)
        later_single = one_beam(bundle.read(f"medium/{PREDICTIONS}"))
    visible = values[:, :len(VISIBLE)]
    prevalence = values[:, :0]
    models = {"prevalence": (prevalence, prevalence), "input_only": (visible, visible),
              "input_and_one_beam": (np.column_stack((visible, early_single)), np.column_stack((visible, later_single))),
              "input_and_two_beams": (np.column_stack((visible, early)), np.column_stack((visible, later))),
              "known_reference_points": (values[:, -1:], values[:, -1:])}
    _, _, bands = strata(test)
    return {"test_sha256": data_hash, "kaggle_archive_sha256": sha256(kaggle_archive.read_bytes()),
            "windows_checkpoint_count": len(windows), "figures": int(np.unique(figures).size), "rows": len(test),
            "persistent_misses": {band: int((misses & mask).sum()) for band, mask in bands.items()},
            "predictor_checkpoints": {f"{profile}-s{seed}": value for (seed, profile), value in sources.items()},
            "models": {name: evaluate(*inputs, misses, folds) for name, inputs in models.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("kaggle_archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.kaggle_archive, args.split))


if __name__ == "__main__":
    main()
