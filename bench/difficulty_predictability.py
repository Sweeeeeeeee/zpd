"""Group-held-out predictability of exact-construction misses."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import rankdata

from bench.difficulty_analysis import (
    PROFILES, SPLIT, archive_models, kaggle_models, reference_format, split_evidence,
)
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys

FOLDS = 5
RIDGE = 0.02
GOALS = ("angle", "ratio", "similarity", "congruence", "perp", "para", "circle", "coll")
FAMILIES = {"eqangle": "angle", "eqratio": "ratio", "eqratio3": "ratio", "simtri": "similarity",
            "simtrir": "similarity", "cong": "congruence", "contri": "congruence", "contrir": "congruence",
            "circle": "circle", "cyclic": "circle"}
VISIBLE = ("prompt_fields", "starting_points", "setup_clauses", "predicate_families", "goal_arguments", *GOALS)


def features(test):
    rows = []
    folds = []
    figures = []
    for line in test:
        prompt, _, aux = line.partition("<aux>")
        setup, _, goal = prompt.partition("?")
        clauses = [clause.split(":", 1) for clause in setup.split(";") if clause.strip()]
        goal_type, *goal_arguments = goal.split()
        predicates = {statement.split()[0] for _, rhs in clauses for statement in rhs.split(",") if statement.strip()}
        goal_family = FAMILIES.get(goal_type, goal_type)
        reference_points = sum(len(clause.partition(":")[0].split())
                               for clause in aux.split(";") if clause.strip())
        rows.append([len(reference_format(prompt).split()), sum(len(names.split()) for names, _ in clauses),
                     len(clauses), len(predicates), len(goal_arguments), *(goal_family == name for name in GOALS),
                     reference_points])
        key = repr(example_keys(line)[1]).encode()
        digest = hashlib.sha256(key).digest()
        figures.append(digest.hex())
        folds.append(int.from_bytes(digest, "big") % FOLDS)
    return np.asarray(rows, dtype=float), np.asarray(folds), np.asarray(figures)


def fit(train_x, train_y, heldout_x, *, sample_weight=None):
    center = train_x.mean(axis=0)
    scale = train_x.std(axis=0)
    scale[scale == 0] = 1
    train = np.column_stack((np.ones(len(train_x)), (train_x - center) / scale))
    heldout = np.column_stack((np.ones(len(heldout_x)), (heldout_x - center) / scale))
    weight = np.ones(len(train_y)) if sample_weight is None else sample_weight
    total_weight = weight.sum()

    def objective(weights):
        linear = train @ weights
        losses = np.logaddexp(0, linear) - train_y * linear
        risk = np.dot(weight, losses) / total_weight + RIDGE / 2 * np.sum(weights[1:]**2)
        gradient = train.T @ (weight * (expit(linear) - train_y)) / total_weight
        gradient[1:] += RIDGE * weights[1:]
        return risk, gradient

    result = minimize(objective, np.zeros(train.shape[1]), method="L-BFGS-B", jac=True)
    if not result.success:
        raise ValueError(f"Fixed logistic fit failed: {result.message}")
    return expit(heldout @ result.x)


def scores(outcomes, predictions, folds):
    """Pool proper scores by example and AUC by within-fold comparable pairs."""
    probability = np.clip(predictions, 1e-12, 1 - 1e-12)
    concordance = 0.0
    comparisons = 0
    for fold in range(FOLDS):
        mask = folds == fold
        y = outcomes[mask]
        positive = int(y.sum())
        negative = len(y) - positive
        concordance += rankdata(probability[mask])[y].sum() - positive * (positive + 1) / 2
        comparisons += positive * negative
    return {
        "auc_within_fold_pooled": round(float(concordance / comparisons), 6) if comparisons else None,
        "brier": round(float(np.square(probability - outcomes).mean()), 6),
        "log_loss": round(float(-np.mean(np.where(outcomes, np.log(probability),
                                                  np.log1p(-probability)))), 6),
    }


def miss(models, seed):
    paired = {name: values[:, 1].astype(bool) for name, run_seed, _, values in models if run_seed == seed}
    if not all(name in paired for name in PROFILES):
        return None
    return ~(paired["medium"] | paired["medium-gated"])


def evaluate(test, primary, replicate):
    values, folds, figures = features(test)
    features_by_model = {
        "prevalence": [], "prompt_length": [0], "visible": list(range(len(VISIBLE))),
        "reference_only": [-1], "visible_and_reference": list(range(values.shape[1])),
    }
    results = {}
    for name, columns in features_by_model.items():
        out = np.zeros(len(test))
        for fold in range(FOLDS):
            heldout = folds == fold
            train = ~heldout
            x = values[:, columns]
            out[heldout] = fit(x[train], primary[train], x[heldout]) if columns else primary[train].mean()
        results[name] = {"seed2_out_of_fold": scores(primary, out, folds)}
        if replicate is not None:
            results[name]["seed11_same_figures"] = scores(replicate, out, folds)
    return {
        "folds": [{"fold": fold, "rows": int((folds == fold).sum()),
                   "figures": int(np.unique(figures[folds == fold]).size),
                   "seed2_misses": int(primary[folds == fold].sum())} for fold in range(FOLDS)],
        "regularization": RIDGE, "visible_features": list(VISIBLE),
        "joint_misses_seed2": int(primary.sum()),
        "joint_misses_seed11": int(replicate.sum()) if replicate is not None else None,
        "models": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-evidence", type=Path)
    args = parser.parse_args()
    test, split = split_evidence(args.split)
    data_hash = split["sha256"]["test"]
    archived = list(archive_models(test, data_hash))
    primary = miss(archived, 2)
    replicate = None
    if args.kaggle_evidence:
        replicate = miss(list(kaggle_models(test, data_hash, args.kaggle_evidence)), 11)
    if primary is None:
        raise ValueError("Both seed-2 Medium predictions are required")
    write_json(args.output, {"test_sha256": data_hash, **evaluate(test, primary, replicate)})


if __name__ == "__main__":
    main()
