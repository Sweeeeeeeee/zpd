"""Compare exact proposals with conservative geometric notation normalization."""

import argparse
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.difficulty_analysis import DIFFICULTY, PROFILES, ROOT, SPLIT, kaggle_models, load, prediction_evidence, split_evidence, strata
from bench.difficulty_windows_batch import STUDIES, load_run
from bench.latvia.scan import write_json


BANDS = ("all", "one", "two", "three_plus", "multiple")
ARITY = {"coll": 3, "cyclic": 4, "para": 4, "perp": 4, "cong": 4, "eqangle": 8, "eqratio": 8}


def canonical_predicate(name, args):
    if name in ("coll", "cyclic"):
        return tuple(sorted(args))
    if name in ("para", "perp", "cong", "eqangle", "eqratio"):
        segments = tuple(tuple(sorted(args[i:i + 2])) for i in range(0, len(args), 2))
        if len(segments) == 2:
            return tuple(sorted(segments))
        a, b, c, d = segments
        return min((a, b, c, d), (c, d, a, b), (b, a, d, c), (d, c, b, a))
    return args


def notation_keys(prompt, candidate):
    original = [name for clause in prompt.partition("?")[0].split(";")
                for name in clause.partition(":")[0].split()]
    names = {name: i for i, name in enumerate(original)}
    ordered, symmetric = [], []
    for clause in candidate.split(";"):
        if not clause.strip():
            continue
        left, colon, right = clause.partition(":")
        declared = left.split()
        if (not colon or not declared or len(set(declared)) != len(declared)
                or any(name in names or not name.isidentifier() for name in declared)):
            return None
        first = len(names)
        new_ids = tuple(range(first, first + len(declared)))
        names.update(zip(declared, new_ids))
        facts, canonical = [], []
        for field in right.split(","):
            tokens = field.split()
            if not tokens:
                continue
            predicate, *args = tokens
            if len(args) != ARITY.get(predicate) or not any(name in declared for name in args):
                return None
            try:
                values = tuple(names[name] for name in args)
            except KeyError:
                return None
            facts.append((predicate, values))
            canonical.append((predicate, canonical_predicate(predicate, values)))
        if not facts and right.strip():
            return None
        ordered.append((new_ids, tuple(sorted(facts))))
        symmetric.append((new_ids, tuple(sorted(canonical))))
    return (tuple(ordered), tuple(symmetric)) if ordered else None


def score(test, raw, exact, references):
    rows = (json.loads(row) for row in gzip.decompress(raw).splitlines())
    results = []
    for line, row, hit, reference in zip(test, rows, exact, references, strict=True):
        name_order = argument_order = bool(hit)
        if not hit and reference is not None:
            prompt = line.partition("<aux>")[0]
            for candidate in row["candidates"]:
                if candidate["finished"] is True and (keys := notation_keys(prompt, candidate["text"])) is not None:
                    name_order |= keys[0] == reference[0]
                    argument_order |= keys[1] == reference[1]
        results.append((bool(hit), name_order, argument_order))
    return np.asarray(results, dtype=bool)


def report(values, masks):
    array = np.stack(values)
    totals = {}
    for band in BANDS:
        subset = array[:, masks[band], :]
        hit_counts = subset.sum(axis=(0, 1)).tolist()
        unique_counts = subset.any(axis=0).sum(axis=0).tolist()
        totals[band] = {"rows": int(masks[band].sum()), "checkpoint_row_combinations": subset.shape[0] * subset.shape[1],
                        "hits": hit_counts, "distinct_rows_hit_by_any_checkpoint": unique_counts,
                        "all_checkpoint_misses": [subset.shape[1] - count for count in unique_counts]}
    return totals


def windows_runs(evidence, test, split):
    published = load(DIFFICULTY / "dec17/windows-batch.json")
    completed = 0
    for study, (seeds, arms) in STUDIES.items():
        for seed in seeds:
            for arm in arms:
                job = f"test-d16-{study}-{arm}-s{seed}"
                locations = [path for path in evidence.glob(f"pc*/artifacts/{job}") if (path / "test.json").is_file()]
                if not locations:
                    if job in published["missing_evaluations"]:
                        continue
                    raise ValueError(f"Missing completed evaluation {job}")
                artifact, = locations
                _, receipt, hits = load_run(artifact, arm, seed, test, split)
                completed += 1
                yield artifact, receipt, hits
    if completed != published["completed_evaluations"]:
        raise ValueError("The Windows set differs from the published evaluation count.")


def audit(evidence, split_folder, kaggle_archive):
    test, split = split_evidence(split_folder)
    _, _, masks = strata(test)
    refs = [notation_keys(prompt, auxiliary) for prompt, auxiliary in (line.split("<aux>", 1) for line in test)]
    windows, provenance = [], []
    for artifact, receipt, hits in windows_runs(evidence, test, split):
        raw = (artifact / "test-predictions.jsonl.gz").read_bytes()
        windows.append(score(test, raw, hits[:, 1], refs))
        provenance.append({key: receipt[key] for key in ("checkpoint_sha256", "predictions_sha256")})
    result = {"test_sha256": split["sha256"]["test"], "checkpoints": len(windows), "windows_sources": provenance,
              "columns": ["exact", "point_names_and_predicate_order", "also_symmetric_predicate_arguments"],
              "reference_normalization_supported": sum(ref is not None for ref in refs), "windows": report(windows, masks)}
    if kaggle_archive is not None:
        sources = []
        archived = []
        prior = load(DIFFICULTY / "dec09-model-test/top-four-current.json")["models"]
        paths = {row["model"]: ROOT / row["eval_source"] for row in prior}
        for name in ("Medium", "Medium SwiGLU"):
            path = paths[name]
            raw, receipt = path.read_bytes(), load(path.parent / "test.json")
            exact = prediction_evidence(test, receipt, raw, split["sha256"]["test"])[:, 1]
            archived.append(score(test, raw, exact, refs))
            sources.append(receipt["checkpoint_sha256"])
        replicas = {profile: (receipt, values) for profile, _, receipt, values in
                    kaggle_models(test, split["sha256"]["test"], kaggle_archive)}
        with ZipFile(kaggle_archive) as bundle:
            for profile in PROFILES:
                receipt, hits = replicas[profile]
                raw = bundle.read(f"{profile}/test-predictions.jsonl.gz")
                archived.append(score(test, raw, hits[:, 1], refs))
                sources.append(receipt["checkpoint_sha256"])
        result.update(archived_kaggle=report(archived, masks), archived_kaggle_sources=sources)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--kaggle-archive", type=Path)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split, args.kaggle_archive))


if __name__ == "__main__":
    main()
