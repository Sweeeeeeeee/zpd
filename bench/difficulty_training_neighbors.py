"""Measure held-out construction difficulty against visible training-set similarity."""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import networkx as nx
import numpy as np
from scipy.sparse import csr_matrix

from bench.difficulty_analysis import (
    DIFFICULTY, ROOT, SPLIT, clustered_samples, interval, kaggle_models, load,
    prediction_evidence, reference_format, sha256, split_evidence, strata,
)
from bench.difficulty_equivalent_proposals import ARITY, notation_keys, windows_runs
from bench.difficulty_predictability import FOLDS, VISIBLE, features, fit, scores
from bench.difficulty_staged_solver import original_jgex
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys
from pipeline.tools import fresh_point_name
from pipeline.translate import aux_to_clauses


NEAR = 0.75
BATCH = 24


def fragments(figure, goal):
    signatures = [(len(points), tuple(name for name, _ in facts)) for points, facts in figure]
    terms = {("goal", goal), ("goal_kind", goal[0])}
    terms.update(("clause", points, facts) for points, facts in figure)
    terms.update(("predicate", name, args) for _, facts in figure for name, args in facts)
    terms.update(("adjacent", first, second) for first, second in zip(signatures, signatures[1:]))
    return terms


def binary_matrix(rows, vocabulary):
    col, ptr = [], [0]
    for _, figure, (_, goal), _ in rows:
        terms = sorted(fragments(figure, goal), key=repr)
        col.extend(sorted(vocabulary.setdefault(term, len(vocabulary)) for term in terms))
        ptr.append(len(col))
    return col, ptr


def weighted_matrices(train, test):
    vocab = {}
    train_col, train_ptr = binary_matrix(train, vocab)
    test_col, test_ptr = binary_matrix(test, vocab)
    frequency = np.bincount(train_col, minlength=len(vocab))
    idf = np.log((len(train) + 1) / (frequency + 1)) + 1

    def normalized(columns, pointers):
        table = csr_matrix((idf[columns].astype(np.float32), columns, pointers), shape=(len(pointers) - 1, len(vocab)))
        norms = np.sqrt(np.asarray(table.power(2).sum(axis=1)).ravel())
        return table.multiply((1 / norms)[:, None]).tocsr()

    return normalized(train_col, train_ptr), normalized(test_col, test_ptr)


def figure_graph(figure, *, symmetric_arguments=False):
    graph = nx.Graph()
    for index, (points, facts) in enumerate(figure):
        clause = ("clause", index)
        graph.add_node(clause, kind="clause")
        for name in points:
            node = ("point", name)
            graph.add_node(node, kind="point")
            graph.add_edge(clause, node)
        for i, (operation, args) in enumerate(facts):
            fact = ("fact", index, i)
            graph.add_node(fact, kind=("predicate", operation))
            graph.add_edge(clause, fact)
            add_predicate_arguments(graph, fact, operation, args, symmetric_arguments)
    return graph


def add_predicate_arguments(graph, fact, operation, args, symmetric_arguments):
    parents = [fact] * len(args)
    argument_roles = range(len(args))
    if symmetric_arguments and ARITY.get(operation) == len(args):
        argument_roles = [0] * len(args)
        if operation not in ("coll", "cyclic"):
            segments = [(fact, "segment", i) for i in range(len(args) // 2)]
            for segment in segments:
                graph.add_node(segment, kind="segment")
                graph.add_edge(fact, segment)
            parents = [segment for segment in segments for _ in range(2)]
            if len(segments) == 4:
                # The two sides can swap, and their two segment positions can swap together.
                for position, segment in enumerate(segments):
                    for kind, group in (("side", position // 2), ("position", position % 2)):
                        joint = (fact, kind, group)
                        graph.add_node(joint, kind=kind)
                        graph.add_edge(segment, joint)
    for index, (name, parent, role) in enumerate(zip(args, parents, argument_roles, strict=True)):
        argument = (fact, "argument", index)
        point = ("point", name)
        graph.add_node(argument, kind=("argument", role))
        graph.add_node(point, kind="point" if isinstance(name, int) else ("constant", name))
        graph.add_edges_from(((parent, argument), (argument, point)))


def same_figure_with_reordered_clauses(left, right, *, symmetric_arguments=False):
    def structure(figure):
        return sorted((len(points), sorted((name, len(args)) for name, args in facts)) for points, facts in figure)

    return structure(left) == structure(right) and nx.is_isomorphic(
        figure_graph(left, symmetric_arguments=symmetric_arguments),
        figure_graph(right, symmetric_arguments=symmetric_arguments), node_match=lambda a, b: a["kind"] == b["kind"])


def neighbors(train, test, *, symmetric_figure_audit=False):
    train_matrix, test_matrix = weighted_matrices(train, test)
    train_figures, train_sizes = {}, []
    for _, figure, _, _ in train:
        train_figures.setdefault(figure, len(train_figures))
        train_sizes.append(sum(len(points) for points, _ in figure))
    figure_ids = np.asarray([train_figures[row[1]] for row in train])
    sizes = np.asarray(train_sizes)
    transpose = train_matrix.T.tocsr()
    result = []
    for start in range(0, len(test), BATCH):
        similarities = (test_matrix[start:start + BATCH] @ transpose).tocsr()
        for offset in range(similarities.shape[0]):
            row = similarities[offset]
            _, figure, _, (_, target) = test[start + offset]
            count = sum(len(points) for points, _ in figure)
            same_count = sizes[row.indices] == count
            choices, cosines = row.indices[same_count], row.data[same_count]
            best = None
            if choices.size:
                # Break ties by the archive row order, which was fixed before measuring misses.
                best = int(choices[cosines == cosines.max()].min())
            result.append({"max_train_cosine": float(row.data.max()) if row.data.size else 0.0,
                           "near_train_figures": len(set(figure_ids[row.indices[row.data >= NEAR]])),
                           "retrieved_cosine": float(cosines.max()) if best is not None else 0.0,
                           "training_row": best,
                           "same_figure_with_reordered_clauses": best is not None and same_figure_with_reordered_clauses(figure, train[best][1]),
                           "retrieved_same_point_count": best is not None,
                           "retrieved_reference_matches": best is not None and train[best][3][1] == target})
            if symmetric_figure_audit:
                result[-1]["same_figure_with_symmetric_arguments"] = best is not None and same_figure_with_reordered_clauses(
                    figure, train[best][1], symmetric_arguments=True)
    return result, len(train_figures)


def predict(test, rows, misses):
    visible, folds, _ = features(test)
    inputs = visible[:, :len(VISIBLE)]
    similarity = np.asarray([(row["max_train_cosine"], np.log1p(row["near_train_figures"])) for row in rows])
    models = {"input_only": inputs, "training_neighbors_only": similarity,
              "input_and_training_neighbors": np.column_stack((inputs, similarity))}
    output = {}
    for model, x in models.items():
        prediction = np.zeros(len(rows))
        for fold in range(FOLDS):
            heldout = folds == fold
            train = ~heldout
            prediction[heldout] = fit(x[train], misses[train], x[heldout])
        output[model] = scores(misses, prediction, folds)
    return output


def retrieved_auxiliary(prompt, normalized):
    setup = prompt.partition("?")[0]
    points = [name for clause in setup.split(";") for name in clause.partition(":")[0].split()]
    names = dict(enumerate(points))
    for declarations, _ in normalized:
        for index in declarations:
            names[index] = fresh_point_name(set(names.values()))
    clauses = []
    for declarations, facts in normalized:
        subjects = " ".join(names[index] for index in declarations)
        body = ", ".join(" ".join((operation, *(str(names.get(arg, arg)) for arg in args))) for operation, args in facts)
        clauses.append(f"{subjects} : {body}")
    return "; ".join(clauses)


def matches(prompt, candidate, text, target):
    if candidate == text:
        return True
    parsed = notation_keys(prompt, candidate) if target is not None else None
    return parsed is not None and parsed[1] == target[1]


def proposal_comparison(evidence, train, test, split, neighbors, figures, bands, kaggle_archive):
    prompts, references = zip(*(line.split("<aux>", 1) for line in test), strict=True)
    targets = [notation_keys(prompt, ref) for prompt, ref in zip(prompts, references, strict=True)]
    expected = [reference_format(reference) for reference in references]

    retrieved = []
    for prompt, text, target, result in zip(prompts, expected, targets, neighbors, strict=True):
        index = result["training_row"]
        candidate = retrieved_auxiliary(prompt, train[index][3][1]) if index is not None else ""
        retrieved.append(matches(prompt, candidate, text, target))
    confident = np.asarray([row["retrieved_cosine"] >= NEAR for row in neighbors])

    def score(raw):
        rows = (json.loads(line) for line in gzip.decompress(raw).splitlines())
        arm = []
        for prompt, text, target, row, matched, use_retrieval in zip(prompts, expected, targets, rows, retrieved, confident, strict=True):
            hits = [item["finished"] and matches(prompt, item["text"], text, target) for item in row["candidates"]]
            baseline, three = any(hits), any(hits[:3])
            arm.append((baseline, three or matched, (three or matched) if use_retrieval else baseline))
        return arm

    values, official_hits = [], []
    for folder, _, exact in windows_runs(evidence, test, split):
        official_hits.append(exact[:, 1])
        values.append(score((folder / "test-predictions.jsonl.gz").read_bytes()))
    misses = ~np.stack(official_hits).astype(bool).any(axis=0)
    reordered = np.asarray([row["same_figure_with_reordered_clauses"] for row in neighbors])
    symmetric = None
    if neighbors and "same_figure_with_symmetric_arguments" in neighbors[0]:
        symmetric = np.asarray([row["same_figure_with_symmetric_arguments"] for row in neighbors])
    compared = summarize_proposals(values, figures, bands, misses, confident, retrieved, reordered, symmetric)
    if kaggle_archive is not None:
        test_hash = split["sha256"]["test"]
        cloud, checkpoints, receipts = [], [], []
        prior = load(DIFFICULTY / "dec09-model-test/top-four-current.json")["models"]
        models = {row["model"]: row for row in prior}
        for name in ("Medium", "Medium SwiGLU"):
            record = models[name]
            path = ROOT / record["eval_source"]
            raw, receipt = path.read_bytes(), load(path.parent / "test.json")
            if any(record[key] != receipt[key] for key in ("checkpoint_sha256", "step")):
                raise ValueError(f"Archived checkpoint provenance differs for {name}.")
            prediction_evidence(test, receipt, raw, test_hash)
            cloud.append(score(raw))
            checkpoints.append(receipt["checkpoint_sha256"])
            receipts.append(receipt["predictions_sha256"])
        with ZipFile(kaggle_archive) as bundle:
            for profile, _, receipt, _ in kaggle_models(test, test_hash, kaggle_archive):
                cloud.append(score(bundle.read(f"{profile}/test-predictions.jsonl.gz")))
                checkpoints.append(receipt["checkpoint_sha256"])
                receipts.append(receipt["predictions_sha256"])
        if len(cloud) != 4:
            raise ValueError("Expected two complete archived Kaggle pairs.")
        compared["archived_kaggle"] = {**summarize_proposals(cloud, figures, bands, misses, confident, retrieved, reordered, symmetric),
                                       "checkpoint_sha256": checkpoints, "predictions_sha256": receipts,
                                       "kaggle_archive_sha256": sha256(kaggle_archive.read_bytes())}
    return compared, misses, np.asarray(retrieved), len(official_hits)


def summarize_proposals(values, figures, bands, misses, confident, retrieved, reordered, symmetric=None):
    observed = np.asarray(values, dtype=float)
    pair_differences = (observed[:, :, 1:] - observed[:, :, 0, None]).mean(axis=0)
    retrieved = np.asarray(retrieved)
    comparisons = {}
    masks = {band: bands[band] for band in ("all", "one", "two", "three_plus", "multiple")}
    masks["distinct_retrieved_figures"] = ~reordered
    masks["multiple_distinct_retrieved_figures"] = bands["multiple"] & ~reordered
    if symmetric is not None:
        masks["distinct_up_to_predicate_symmetries"] = ~symmetric
        masks["multiple_distinct_up_to_predicate_symmetries"] = bands["multiple"] & ~symmetric
    for band, mask in masks.items():
        effects = {policy: {"delta": round(float(pair_differences[mask, i].mean()), 6),
                            "fixed_checkpoint_figure_bootstrap_95": interval(clustered_samples(pair_differences[:, i], mask, figures))}
                   for i, policy in enumerate(("replace_fourth", "replace_when_near"))}
        comparisons[band] = {"rows": int(mask.sum()), "near_rows": int((mask & confident).sum()),
                             "same_figure_with_reordered_clauses": int((mask & reordered).sum()),
                             "retrieval_matches_after_normalization": int(retrieved[mask].sum()),
                             "retrieval_matches_on_persistent_exact_misses": int(retrieved[mask & misses].sum()),
                             "rates": [round(float(rate), 6) for rate in observed[:, mask, :].mean(axis=(0, 1))], "effects": effects}
        if symmetric is not None:
            comparisons[band]["same_figure_with_symmetric_arguments"] = int((mask & symmetric).sum())
    return {"columns": ["normalized_beam_four", "replace_fourth", "replace_fourth_when_near"], "bands": comparisons}


def solver_examples(test, train, neighbors, misses, retrieved):
    examples = []
    for index, (line, result, missed, matched) in enumerate(zip(test, neighbors, misses, retrieved, strict=True)):
        if not (missed and matched):
            continue
        row = {"test_row": index, "training_row": result["training_row"],
               "same_figure_with_reordered_clauses": result["same_figure_with_reordered_clauses"]}
        _, _, _, (_, normalized) = train[result["training_row"]]
        candidate = retrieved_auxiliary(line.split("<aux>", 1)[0], normalized)
        try:
            problem, names = original_jgex(line)
            clauses = aux_to_clauses(candidate, names)
        except ValueError as error:
            examples.append(row | {"excluded": str(error)})
        else:
            examples.append(row | {"input": problem, "proposal": list(clauses)})
    return examples


def audit(evidence, split_path, retrieved_output=None, kaggle_archive=None, *, symmetric_figure_audit=False):
    test, split = split_evidence(split_path)
    train_bytes = (split_path / "train.txt").read_bytes()
    if sha256(train_bytes) != split["sha256"]["train"]:
        raise ValueError("Training input differs from the frozen split.")
    train = [example_keys(line) for line in train_bytes.decode().splitlines() if line.strip()]
    targets = [example_keys(line) for line in test]
    if len(train) != split["rows"]["train"] or {row[1] for row in train} & {row[1] for row in targets}:
        raise ValueError("The train and test figure separation no longer holds.")
    rows, figures = neighbors(train, targets, symmetric_figure_audit=symmetric_figure_audit)
    clusters, _, bands = strata(test)
    comparisons, misses, retrieved, checkpoints = proposal_comparison(evidence, train, test, split, rows, clusters, bands, kaggle_archive)
    if retrieved_output is not None:
        write_json(retrieved_output, {"test_sha256": split["sha256"]["test"], "train_sha256": split["sha256"]["train"],
                                     "cases": solver_examples(test, train, rows, misses, retrieved)})
    describe = {}
    for band in ("all", "one", "two", "three_plus"):
        mask = bands[band]
        block = [row for row, include in zip(rows, mask, strict=True) if include]
        describe[band] = {"rows": len(block), "persistent_misses": int((misses & mask).sum()),
                          "median_max_training_cosine": round(float(np.median([row["max_train_cosine"] for row in block])), 6),
                          "median_near_training_figures": float(np.median([row["near_train_figures"] for row in block])),
                          "retrieved_same_point_count": sum(row["retrieved_same_point_count"] for row in block),
                          "retrieved_reference_matches": sum(row["retrieved_reference_matches"] for row in block)}
    return {"sha256": {kind: split["sha256"][kind] for kind in ("train", "test")}, "training_rows": len(train),
            "training_figures": figures, "checkpoints": checkpoints, "neighbor_cosine_threshold": NEAR,
            "bands": describe, "group_heldout_models": predict(test, rows, misses), "proposal_comparison": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--retrieved-output", type=Path, help="freeze the retrieved matches on persistent exact misses")
    parser.add_argument("--kaggle-archive", type=Path, help="also replay the two archived Kaggle pairs")
    parser.add_argument("--symmetric-figure-audit", action="store_true", help="also exclude retrieved figures equivalent up to predicate symmetries")
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, args.retrieved_output, args.kaggle_archive,
                                  symmetric_figure_audit=args.symmetric_figure_audit))


if __name__ == "__main__":
    main()
