"""Test whether visible figure structure predicts scanner outcomes across sources."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from bench.difficulty_predictability import FAMILIES, FOLDS, GOALS, RIDGE, fit, scores
from bench.latvia.scan import write_json
from bench.scanner_jgexdiv import EXPECTED_BLOB, load_cases


CIRCLES = {"circle", "circumcenter", "on_circle", "on_circum", "intersection_cc", "intersection_lc", "tangent", "lc_tangent", "on_dia"}
FEATURES = ("input_words", "points", "clauses", "operations", "operation_types", "maximum_depth",
            "goal_depth", "compound_clauses", "circle_operations", *GOALS)
MODELS = {"prevalence": (), "input_length": (0,), "structure": tuple(range(len(FEATURES)))}
BUDGET = {"time_s": 15, "load_s": 15, "cpu_s": 25, "memory_mb": 1024}


def visible(problem):
    setup, goal = problem.split(" ? ")
    names, depth, normalized, operations = {}, {}, [], []
    for clause in setup.split("; "):
        left, right = clause.split(" = ")
        outputs = left.split()
        calls = [call.split() for call in right.split(", ")]
        parents = {name for _, *args in calls for name in args if name in depth}
        level = 1 + max((depth[name] for name in parents), default=-1)
        for name in outputs:
            names[name] = len(names)
            depth[name] = level
        normalized.append((tuple(names[name] for name in outputs), tuple(sorted(
            (op, tuple(f"point {names[arg]}" if arg in names else arg for arg in args)) for op, *args in calls))))
        operations.extend(call[0] for call in calls)
    relation, *goal_points = goal.split()
    group = FAMILIES.get(relation, relation)
    values = (len(problem.split()), len(names), len(normalized), len(operations), len(set(operations)), max(depth.values()),
              max((depth[name] for name in goal_points if name in depth), default=0),
              sum(len(calls) > 1 for _, calls in normalized), sum(op in CIRCLES for op in operations),
              *(group == family for family in GOALS))
    return sha256(repr(normalized).encode()).hexdigest(), values


def grouped_folds(rows):
    groups = []
    for case in rows:
        keys = {f"problem:{case['problem_id']}", f"figure:{case['figure']}"}
        while shared := next((group for group in groups if group & keys), None):
            groups.remove(shared)
            keys.update(shared)
        groups.append(keys)
    assigned = {}
    for keys in groups:
        fold = int.from_bytes(sha256("\n".join(sorted(keys)).encode()).digest(), "big") % FOLDS
        assigned.update((key, fold) for key in keys)
    return np.asarray([assigned[f"figure:{case['figure']}"] for case in rows]), len(groups)


def case_outcomes(measurement):
    return {"resource_limit": measurement["status"] == "resource_limit", "verified": measurement["verified_in_budget"]}


def read_external(dataset, report_path):
    report = json.loads(report_path.read_bytes())
    if report["dataset_blob"] != EXPECTED_BLOB or any(report["budget"][key] != value for key, value in BUDGET.items()):
        raise ValueError("Expected the fixed external dataset and 15-second run.")
    source = {case["row"]: (case, input_text) for case, input_text in load_cases(dataset) if input_text is not None}
    rows = []
    for row in report["records"]:
        if "measurements" not in row:
            continue
        case, problem = source[row["row"]]
        if any(case[key] != row[key] for key in ("id", "input_sha256")):
            raise ValueError(f"External input row {row['row']} changed.")
        figure, values = visible(problem)
        rows.append({"row": row["row"], "problem_id": row["id"], "figure": figure, "visible": values,
                     **case_outcomes(row["measurements"]["deduction"])})
    if len(rows) != len(source):
        raise ValueError("The external report does not cover every accepted input.")
    return rows


def read_transfer(repeats, frozen):
    rows = []
    for repeat, primary in zip(repeats, frozen, strict=True):
        before = {row["id"]: row["result"]["original_figure"] for row in json.loads(primary.read_bytes())["results"]
                  if row["policy"] == "deduction"}
        report = json.loads(repeat.read_bytes())
        if report["seed"] != 0 or report["conditions"] != [["full", "all", "deduction"]]:
            raise ValueError("The transfer run differs from the frozen deduction protocol.")
        if set(before) != {row["id"] for row in report["results"]}:
            raise ValueError("The transfer run differs from the frozen goals.")
        for row in report["results"]:
            result = row["result"]
            if result["original_figure"] != before[row["id"]]:
                raise ValueError(f"The starting figure changed for {row['id']}.")
            if any(result["limits"][key] != value for key, value in BUDGET.items()):
                raise ValueError(f"The search budget changed for {row['id']}.")
            figure, values = visible(result["input"])
            rows.append({"id": row["id"], "figure": figure, "visible": values, "resource_limit": result["status"] == "resource_limit",
                         "verified": result["within_easy_limits"]})
    return rows


def evaluate(train, target):
    folds, groups = grouped_folds(train)
    train_x = np.asarray([row["visible"] for row in train], dtype=float)
    target_x = np.asarray([row["visible"] for row in target], dtype=float)
    outcomes = {}
    for label in ("resource_limit", "verified"):
        train_y = np.asarray([row[label] for row in train])
        target_y = np.asarray([row[label] for row in target])
        models = {}
        for name, columns in MODELS.items():
            x = train_x[:, columns]
            out = np.zeros(len(train))
            for fold in range(FOLDS):
                heldout = folds == fold
                if heldout.any():
                    available = ~heldout
                    out[heldout] = fit(x[available], train_y[available], x[heldout]) if columns else train_y[available].mean()
            transfer = fit(x, train_y, target_x[:, columns]) if columns else np.full(len(target), train_y.mean())
            models[name] = {"external_group_validation": scores(train_y, out, folds),
                            "reviewed_transfer": scores(target_y, transfer, np.zeros(len(target), dtype=int))}
        outcomes[label] = {"external_positives": int(train_y.sum()), "reviewed_positives": int(target_y.sum()), "models": models}
    return {"external_rows": len(train), "external_groups": groups, "reviewed_rows": len(target), "outcomes": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jgexdiv_csv", type=Path)
    parser.add_argument("external", type=Path)
    parser.add_argument("reviewed_directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    repeats = [args.reviewed_directory / f"{name}-final-deduction.json" for name in ("latvian", "usamo")]
    frozen = [args.reviewed_directory / f"{name}-runs.json" for name in ("latvian", "usamo")]
    train = read_external(args.jgexdiv_csv, args.external)
    reviewed = read_transfer(repeats, frozen)
    seen = {row["figure"] for row in train}
    target = [row for row in reviewed if row["figure"] not in seen]
    if not target:
        raise ValueError("Every transfer figure duplicates an external input.")
    write_json(args.output, {"source_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                                              for path in (args.external, *repeats, *frozen)},
                             "exact_normalized_figures_excluded_from_transfer": len(reviewed) - len(target),
                             "features": FEATURES, "folds": FOLDS, "regularization": RIDGE, "search_budget": BUDGET,
                             **evaluate(train, target)})


if __name__ == "__main__":
    main()
