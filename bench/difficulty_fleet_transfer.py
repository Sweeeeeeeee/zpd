"""Test whether empirical construction difficulty transfers to another worker's recipes."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from scipy.stats import rankdata

from bench.difficulty_analysis import SPLIT, split_evidence, strata
from bench.difficulty_fleet_replication import collect_studies, rounded
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys


FOLDS = 5
RIDGE = 1.0


def empirical_offsets(observed):
    return logit((observed.sum(axis=0) + .5) / (len(observed) + 1))


def item_response_offsets(observed):
    """Fit the additive log-odds of checkpoint ability and reference matchability."""
    checkpoints, rows = observed.shape

    def objective(parameters):
        ability, items = parameters[:checkpoints], parameters[checkpoints:]
        logits = ability[:, None] + items
        error = expit(logits) - observed
        loss = np.sum(np.logaddexp(0, logits) - observed * logits) + .5 * RIDGE * (parameters @ parameters)
        gradient = np.concatenate((error.sum(axis=1), error.sum(axis=0))) + RIDGE * parameters
        return loss, gradient

    initial = np.concatenate((np.zeros(checkpoints), empirical_offsets(observed)))
    fit = minimize(objective, initial, jac=True, method="L-BFGS-B", options={"maxiter": 200, "ftol": 1e-10})
    if not fit.success:
        raise ValueError(f"Item-response optimization did not converge: {fit.message}")
    return fit.x[checkpoints:], int(fit.nit)


def calibrate(offset, observed):
    """Choose one checkpoint intercept from the assigned calibration figures."""
    target = (observed.sum(axis=1) + .5) / (observed.shape[1] + 1)
    lower = np.full(len(target), -20.0)
    upper = np.full(len(target), 20.0)
    for _ in range(28):
        middle = (lower + upper) / 2
        expected = expit(middle[:, None] + offset).mean(axis=1)
        lower = np.where(expected < target, middle, lower)
        upper = np.where(expected >= target, middle, upper)
    return (lower + upper) / 2


def predict(offset, observed, folds):
    scores = np.empty(observed.shape)
    for fold in range(FOLDS):
        test = folds == fold
        calibration = ~test
        intercept = calibrate(offset[calibration], observed[:, calibration])
        scores[:, test] = expit(intercept[:, None] + offset[test])
    return scores


def metrics(observed, probability, folds):
    probability = np.clip(probability, 1e-8, 1 - 1e-8)
    aucs = []
    for row, scores in zip(observed, probability, strict=True):
        concordance, comparisons = 0, 0
        for fold in range(FOLDS):
            heldout = folds == fold
            hit = row[heldout].astype(bool)
            positives = int(hit.sum())
            negatives = len(hit) - positives
            if positives and negatives:
                ranks = rankdata(scores[heldout])
                concordance += ranks[hit].sum() - positives * (positives + 1) / 2
                comparisons += positives * negatives
        if comparisons:
            aucs.append(concordance / comparisons)
    return {"brier": rounded(np.square(probability - observed).mean()),
            "log_loss": rounded(-np.where(observed, np.log(probability), np.log1p(-probability)).mean()),
            "mean_within_checkpoint_auc": rounded(np.mean(aucs)) if aucs else None}


def audit(evidence, split_path):
    test, split = split_evidence(split_path)
    _, _, masks = strata(test)
    folds = np.asarray([int.from_bytes(sha256(repr(example_keys(line)[1]).encode()).digest()[:8], "big") % FOLDS
                        for line in test])
    cohorts = []
    for study in collect_studies(evidence, test, split):
        if study["phase"] == "dec17" and len(study["pairs"]) >= 8:
            observed = np.asarray([arm[2][:, 1] for pair in study["pairs"].values() for arm in pair], dtype=np.float64)
            cohorts.append((study["arms"], observed))
    if len(cohorts) < 3:
        raise ValueError("At least three completed worker cohorts are required.")
    results = []
    for i, (arms, observed) in enumerate(cohorts):
        reference = np.concatenate([matrix for j, (_, matrix) in enumerate(cohorts) if j != i])
        size = np.zeros(len(test))
        for band in ("one", "two", "three_plus"):
            mask = masks[band]
            size[mask] = logit((reference[:, mask].sum() + .5) / (reference[:, mask].size + 1))
        item_offsets, iterations = item_response_offsets(reference)
        methods = {"checkpoint_calibration_only": np.zeros(len(test)), "reference_size": size,
                   "empirical_reference_frequency": empirical_offsets(reference), "item_response": item_offsets}
        assessment = {}
        for method, offset in methods.items():
            probabilities = predict(offset, observed, folds)
            assessment[method] = {band: metrics(observed[:, masks[band]], probabilities[:, masks[band]], folds[masks[band]])
                                  for band in ("all", "one", "multiple")}
        results.append({"arms": arms, "test_checkpoints": len(observed), "other_worker_checkpoints": len(reference),
                        "item_fit_iterations": iterations, "methods": assessment})
        print(arms, len(observed), assessment["empirical_reference_frequency"]["multiple"], flush=True)
    return {"scope": "Transfer across worker and training recipe cohorts on the same held-out figures.",
            "test_sha256": split["sha256"]["test"], "calibration_folds": FOLDS,
            "calibration_fold_counts": np.bincount(folds, minlength=FOLDS).tolist(), "ridge": RIDGE,
            "comparisons": sorted(results, key=lambda row: row["arms"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split))
