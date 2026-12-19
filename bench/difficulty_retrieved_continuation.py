"""Compare a training-neighbor opening with a model's own opening."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import SPLIT, clustered_samples, interval, load, reference_format, sha256, split_evidence
from bench.difficulty_beam_width import MODELS, read_beam, select
from bench.difficulty_cache_parity import prediction_rows
from bench.difficulty_equivalent_proposals import notation_keys
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.difficulty_training_neighbors import matches, neighbors, retrieved_auxiliary
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys


def freeze(sample, selection, split_folder, train_hash, folder, *, all_figures=False):
    train_bytes = (split_folder / "train.txt").read_bytes()
    if sha256(train_bytes) != train_hash:
        raise ValueError("Training data differs from the frozen split.")
    train = [example_keys(line) for line in train_bytes.decode().splitlines()]
    included = set(selection["bands"]["multiple"])
    positions = [position for position, row in enumerate(selection["rows"]) if all_figures or row in included]
    matched, _ = neighbors(train, [example_keys(sample[i]) for i in positions], symmetric_figure_audit=True)
    by_position = dict(zip(positions, matched, strict=True))
    records, input_rows = [], []
    for i, line in enumerate(sample):
        prompt, reference = line.split("<aux>", 1)
        target = reference_format(reference)
        record = {"i": i, "target": target, "candidates": []}
        if i in by_position:
            chosen = by_position[i]
            train_index = chosen["training_row"]
            if train_index is not None:
                candidate = retrieved_auxiliary(prompt, train[train_index][3][1])
                equivalent = chosen["same_figure_with_symmetric_arguments"]
                records.append({"i": i, "training_row": train_index, "same_figure": equivalent,
                                "normalized_reference_match": matches(prompt, candidate, target, notation_keys(prompt, reference))})
                if not all_figures or not equivalent:
                    record["candidates"] = [{"text": candidate, "finished": True}]
        input_rows.append(record)
    raw = gzip.compress("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in input_rows).encode(), mtime=0)
    (folder / "retrieved-prefix.jsonl.gz").write_bytes(raw)
    manifest = {"test_sha256": selection["test_sha256"], "data_sha256": selection["data_sha256"],
                "train_sha256": sha256(train_bytes), "prefix_sha256": sha256(raw), "neighbors": records}
    if all_figures:
        manifest["lookup_scope"] = "all prompts with equivalent figures excluded from proposals"
    write_json(folder / "retrieved-prefix.json", manifest)


def compare(sample, selection, train_hash, prefixes, folder, model):
    design = load(folder / "design.json")
    manifest = load(prefixes / "retrieved-prefix.json")
    raw = (prefixes / "retrieved-prefix.jsonl.gz").read_bytes()
    if (design["test_sha256"] != selection["test_sha256"] or manifest["data_sha256"] != selection["data_sha256"]
            or manifest["train_sha256"] != train_hash or manifest["prefix_sha256"] != sha256(raw)):
        raise ValueError("The checkpoint and retrieval results must use the frozen inputs.")
    checkpoint = design["checkpoints"][MODELS.index(model)]
    ordinary, before = read_beam(folder, model, 4, sample, selection, checkpoint)
    own, self_receipt = read_beam(folder, model, 4, sample, selection, checkpoint, mode="proposed",
                                 opening_hash=before["predictions_sha256"])
    retrieved, retrieved_receipt = read_beam(folder, model, 4, sample, selection, checkpoint, mode="retrieved",
                                            opening_hash=manifest["prefix_sha256"])
    original_rows = set(selection["bands"]["multiple"])
    equivalent = {row["i"] for row in manifest["neighbors"] if row["same_figure"]}
    outputs = []
    for i, (row, a, b, c, neighbor) in enumerate(zip(selection["rows"], ordinary, own, retrieved, prediction_rows(raw), strict=True)):
        if row not in original_rows or i in equivalent:
            continue
        def exact(beam):
            return bool(first_hit({"target": a["target"], "candidates": beam}))

        outputs.append((exact(a["candidates"]), exact(backfill(a["candidates"], b["candidates"])),
                        exact(backfill(a["candidates"], c["candidates"])), exact(c["candidates"]),
                        bool(c.get("opening")), bool(neighbor["candidates"])))
    counts = np.asarray(outputs, dtype=np.int64)
    rows = np.arange(len(counts))
    return {"seed": design["seed"], "model": model, "prefix_sha256": manifest["prefix_sha256"], "figures": len(rows),
            "counts": dict(zip(("ordinary", "mix_ordinary_and_own", "mix_ordinary_and_retrieved", "retrieved_continuation",
                               "retrieved_opening_available", "neighbor_available"), counts.sum(axis=0).tolist(), strict=True)),
            "gain_over_ordinary_95": {name: interval(clustered_samples(counts[:, column] - counts[:, 0], rows >= 0, rows))
                                     for name, column in (("own", 1), ("retrieved", 2))},
            "receipts": {"ordinary": before, "own": self_receipt, "retrieved": retrieved_receipt}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--model", choices=MODELS, default="gelu")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--all-figures", action="store_true", help="retrieve for every prompt without using reference-size strata")
    args = parser.parse_args()
    if bool(args.folder) != bool(args.out):
        parser.error("Supply both the evaluated checkpoint folder and output path to compare.")
    test, split = split_evidence(args.split)
    selection, _ = select(test, split["sha256"]["test"], 256)
    sample = [test[row] for row in selection["rows"]]
    if args.folder:
        write_json(args.out, compare(sample, selection, split["sha256"]["train"], args.prefixes, args.folder, args.model))
    else:
        args.prefixes.mkdir(parents=True, exist_ok=True)
        freeze(sample, selection, args.split, split["sha256"]["train"], args.prefixes, all_figures=args.all_figures)
