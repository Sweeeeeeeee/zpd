"""Check both starting-figure branches of a directed line-angle bisector."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.problem import PredicateConstruction, nc_problem_is_valid

from bench.difficulty_analysis import SPLIT, split_evidence
from bench.difficulty_staged_solver import original_jgex
from bench.latvia.scan import ROOT, write_json
from bench.scanner_solver import validate_problem
from bench.scanner_source_drawing import select_source_drawing
from datagen.audit_genesisgeo_split import example_keys
from pipeline.translate import aux_to_clauses


SELECTION = "zpd-dec19-two-bisector-branches-v1"
CONTROL = "a :; b :; c :; d : eqangle b a b d b d b c ? eqangle b a b d b d b c"


def bisector(predicate, point):
    operation, *arguments = predicate.split()
    if operation != "eqangle" or len(arguments) != 8:
        return None
    lines = [set(arguments[i:i + 2]) for i in range(0, 8, 2)]
    unknown = [i for i, line in enumerate(lines) if point in line]
    if len(unknown) != 2 or any(len(line) != 2 for line in lines):
        return None
    left, right = unknown
    if lines[left] != lines[right] or (left in (1, 2)) != (right in (1, 2)):
        return None
    pivot, = lines[left] - {point}
    fixed = [line for i, line in enumerate(lines) if i not in (left, right)]
    if fixed[0].intersection(fixed[1]) != {pivot}:
        return None
    a, = fixed[0] - {pivot}
    b, = fixed[1] - {pivot}
    return a, pivot, b


def variants(line):
    setup, _, goal = line.partition("<aux>")[0].partition("?")
    declarations = [(clause.partition(":")[0].strip(), clause.partition(":")[2]) for clause in setup.split(";")]
    reserved = {name for name, _ in declarations}
    names, operations, constraints = {}, [], []
    choices = 0
    for point, expression in declarations:
        predicates = [item.strip() for item in expression.split(",") if item.strip()]
        if len(point.split()) != 1 or point in names or len(predicates) > 2:
            raise ValueError("Unsupported starting declaration.")
        if not predicates:
            operations.append(((f"free {point}",), (), point))
            names[point] = point
            continue
        normal, alternate = [], None
        for predicate in predicates:
            angle = bisector(predicate, point)
            if angle is None:
                clause, = aux_to_clauses(f"{point} : {predicate}", names)
                output, _, operation = clause.partition(" = ")
                if output != point:
                    raise ValueError("Starting names differ after translation.")
                normal.append(operation)
                continue
            if alternate is not None or any(name not in names for name in angle):
                raise ValueError("Unsupported bisector dependencies.")
            a, pivot, b = angle
            helper = next(f"bis{i}" for i in range(32) if f"bis{i}" not in reserved)
            reserved.add(helper)
            alternate = (len(normal), f"{helper} = mirror {helper} {a} {pivot}",
                         f"angle_bisector {point} {helper} {pivot} {b}")
            normal.append(f"angle_bisector {point} {a} {pivot} {b}")
            constraints.append(predicate)
        choices += alternate is not None
        if choices > 2:
            raise ValueError("More than two unresolved bisector branches.")
        operations.append((tuple(normal), alternate, point))
        names[point] = point

    for branches in product((False, True), repeat=choices):
        branch = iter(branches)
        clauses = []
        for normal, exterior, point in operations:
            steps = list(normal)
            if exterior and next(branch):
                index, helper_clause, exterior_step = exterior
                clauses.append(helper_clause)
                steps[index] = exterior_step
            clauses.append(f"{point} = {', '.join(steps)}")
        yield "".join("E" if external else "I" for external in branches), validate_problem("; ".join(clauses) + " ? " + goal), constraints


def branches(line, seeds, attempts):
    setup = line.partition("?")[0]
    free = {name.strip() for declaration in setup.split(";")
            for name, _, predicates in (declaration.partition(":"),) if not predicates.strip()}
    observations = []
    for branch, text, original_angles in variants(line):
        required = tuple(PredicateConstruction.from_str(angle) for angle in original_angles)
        review = {"placement_review": {"draft_sha256": sha256(text.encode()).hexdigest(), "checks": []}}
        outcomes = []
        for seed in seeds:
            selected = select_source_drawing(text, review, JGEXProblemBuilder(rng=seed), attempts)
            if selected.setup is None:
                status = "no_drawing"
            elif not nc_problem_is_valid(selected.setup.model_copy(update={"goals": required})):
                status = "original_angle_failed"
            else:
                status = "goal_passed" if nc_problem_is_valid(selected.setup) else "goal_failed"
            observation = {"seed": seed, "status": status, "attempt": selected.attempt}
            if selected.coordinates is not None:
                coordinates = [point for point in selected.coordinates if point[0] in free]
                observation["free_points_sha256"] = sha256(json.dumps(coordinates, separators=(",", ":")).encode()).hexdigest()
            outcomes.append(observation)
        observations.append({"branch": branch, "input_sha256": sha256(text.encode()).hexdigest(), "outcomes": outcomes})
    return observations


def summarize(records):
    counts = Counter()
    for row in records:
        inside, *others = row["branches"]
        internal = any(outcome["status"] == "goal_passed" for outcome in inside["outcomes"])
        external = any(outcome["status"] == "goal_passed" for branch in others for outcome in branch["outcomes"])
        counts["interior_passed_at_least_once"] += internal
        counts["some_orientation_passed_at_least_once"] += internal or external
        counts["passed_only_with_exterior"] += external and not internal
        for first, *alternatives in zip(*(branch["outcomes"] for branch in row["branches"]), strict=True):
            if any({first["status"], second["status"]} == {"goal_passed", "goal_failed"}
                   and first["free_points_sha256"] == second["free_points_sha256"] for second in alternatives):
                counts["matched_free_drawings_with_different_goals"] += 1
                row["different_outcome_on_matched_free_drawing"] = True
        counts.update(outcome["status"] for branch in row["branches"] for outcome in branch["outcomes"])
    counts["figures_with_different_goals_on_matched_free_drawings"] = sum(
        row.get("different_outcome_on_matched_free_drawing", False) for row in records)
    return dict(counts)


def audit(split_path, limit, seed_count, attempts):
    test, split = split_evidence(split_path)
    candidates, excluded = [], Counter()
    test_hash = split["sha256"]["test"]
    for row, line in enumerate(test):
        try:
            original_jgex(line)
        except ValueError:
            try:
                translated = list(variants(line))
            except ValueError:
                excluded["translation_failed"] += 1
                continue
            if translated and translated[0][0]:
                figure = sha256(repr(example_keys(line)[1]).encode()).hexdigest()
                rank = sha256(f"{SELECTION}:{test_hash}:{figure}:{row}".encode()).hexdigest()
                candidates.append((rank, row, figure, len(translated)))
        else:
            excluded["ordinary_translation_succeeded"] += 1
    seeds = list(range(seed_count))
    positive = branches(CONTROL, seeds, attempts)
    negative = branches(CONTROL.partition("?")[0] + " ? coll a b d", seeds, attempts)
    if len(positive) != 2 or len(negative) != 2 or any(
        sample["status"] != expected for report, expected in ((positive, "goal_passed"), (negative, "goal_failed"))
        for branch in report for sample in branch["outcomes"]
    ):
        raise ValueError("The numerical bisector controls did not pass.")
    records, used = [], set()
    for _, row, figure, variant_count in sorted(candidates):
        if figure in used:
            continue
        used.add(figure)
        measured = branches(test[row], seeds, attempts)
        if len(measured) != variant_count:
            raise ValueError(f"Changed branch count for row {row}.")
        records.append({"row": row, "figure_sha256": figure, "branches": measured})
        if len(records) == limit:
            break
    return {"selection": SELECTION, "test_sha256": test_hash, "rows": len(test), "candidate_rows": len(candidates),
            "candidate_figures": len({figure for _, _, figure, _ in candidates}), "exclusions": dict(excluded),
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in
                              ("bench/difficulty_bisector_branches.py", "pipeline/translate.py", "bench/scanner_source_drawing.py")},
            "seeds": seeds, "attempts_per_branch_seed": attempts, "positive_control": positive, "negative_control": negative,
            "summary": summarize(records), "records": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--limit", type=int, default=24)
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--attempts", type=int, default=16)
    args = parser.parse_args()
    if min(args.limit, args.seeds, args.attempts) < 1:
        parser.error("Require positive limits and seed count.")
    write_json(args.output, audit(args.split, args.limit, args.seeds, args.attempts))
