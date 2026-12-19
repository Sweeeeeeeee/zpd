"""Compare generated width-two beams with truncated width-four beams."""

import argparse
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import (
    SPLIT, clustered_samples, interval, load, prediction_evidence, sha256, split_evidence, strata,
)
from bench.difficulty_cache_parity import prediction_rows, ranked
from bench.difficulty_proposal_budget import backfill, first_hit
from bench.latvia.scan import ROOT, write_json


MODELS = ("gelu", "swiglu")
BANDS = ("one", "multiple")
SELECTION = "zpd-dec19-actual-beam-width-v1"


def select(test, test_hash, per_band):
    groups, _, masks = strata(test)
    selected, used = {}, set()
    order = sorted(range(len(test)), key=lambda row: sha256(f"{SELECTION}:{test_hash}:{row}".encode()))
    # Give the smaller pool first choice of figures that occur in both bands.
    for band in reversed(BANDS):
        rows = []
        for row in order:
            if masks[band][row] and groups[row] not in used:
                rows.append(row)
                used.add(groups[row])
                if len(rows) == per_band:
                    break
        if len(rows) != per_band:
            raise ValueError(f"Only {len(rows)} distinct figures are available in {band}.")
        selected[band] = rows
    rows = sorted(row for band in selected.values() for row in band)
    sample = "".join(test[row] + "\n" for row in rows).encode()
    return {"selection": SELECTION, "test_sha256": test_hash, "data_sha256": sha256(sample),
            "rows": rows, "bands": selected}, sample


def read_beam(folder, model, width, sample, manifest, expected_checkpoint, *, mode=None, opening_hash=None):
    suffix = mode or f"b{width}"
    name = f"{model}-{suffix}"
    receipt = load(folder / f"{name}.json")
    raw = (folder / f"{name}.jsonl.gz").read_bytes()
    if (receipt["checkpoint_sha256"] != expected_checkpoint or receipt["device"] != "cpu"
            or receipt["threads"] != 1 or receipt["kv_cache"] is not True
            or bool(receipt.get("given_first_clause")) != (mode == "oracle")
            or receipt.get("opening_source_sha256") != opening_hash):
        raise ValueError(f"{model} width {width}: checkpoint or runtime differs from the protocol.")
    prediction_evidence(sample, receipt, raw, manifest["data_sha256"], beam_width=width)
    fields = ("checkpoint_sha256", "step", "predictions_sha256", "seconds", "prompt_too_long", "hypotheses")
    verified = {field: receipt[field] for field in fields}
    if "decode_shards" in receipt:
        verified["decode_shards"] = receipt["decode_shards"]
    return prediction_rows(raw), verified


def compare(test, manifest, design, folder, *, continuations=False):
    rows = manifest["rows"]
    sample = [test[row] for row in rows]
    decoded, receipts = {}, {}
    for model, checkpoint in zip(MODELS, design["checkpoints"], strict=True):
        for width in (2, 4):
            decoded[model, width], receipts[f"{model}_beam{width}"] = read_beam(
                folder, model, width, sample, manifest, checkpoint)
    hits = {key: np.asarray([bool(first_hit(row)) for row in beam], dtype=np.int64)
            for key, beam in decoded.items()}
    mixed, rank_changes = {}, {}
    for model in MODELS:
        narrow, wide = decoded[model, 2], decoded[model, 4]
        rank_changes[model] = np.asarray([ranked(a) != ranked(b)[:2] for a, b in zip(narrow, wide, strict=True)])
    for label, width, truncate in (("generated_two_each", 2, 2), ("saved_first_two_each", 4, 2),
                                   ("saved_four_each_backfill", 4, 4)):
        rows_and_slots = [(a["target"], backfill(a["candidates"][:truncate], b["candidates"][:truncate]))
                          for a, b in zip(decoded["gelu", width], decoded["swiglu", width], strict=True)]
        mixed[label] = (np.asarray([bool(first_hit({"target": target, "candidates": beam}))
                                   for target, beam in rows_and_slots], dtype=np.int64),
                        np.asarray([len(beam) for _, beam in rows_and_slots]))
    groups = np.arange(len(rows))  # Frozen sample contains one reference per normalized figure.
    bands = {}
    for band, indices in manifest["bands"].items():
        included = np.isin(rows, indices)
        baseline = hits["gelu", 4]
        bands[band] = {"figures": len(indices),
                       "single_matches": {f"{m}_beam{w}": int(values[included].sum())
                                          for (m, w), values in hits.items()},
                       "width_two_rank_changes_vs_truncated_four": {m: int(values[included].sum())
                                                                    for m, values in rank_changes.items()},
                       "mixed": {label: {"matches": int(values[included].sum()),
                                         "mean_distinct_proposals": float(slots[included].mean()),
                                         "gain_vs_gelu_beam4": float((values - baseline)[included].mean()),
                                         "gain_95": interval(clustered_samples(values - baseline, included, groups))}
                                 for label, (values, slots) in mixed.items()}}
    sources = ("bench/difficulty_beam_width.py", "geo-lm/scripts/eval_aux.py", "geo-lm/geo_lm/model.py", "pipeline/translate.py")
    result = {"sample": manifest, "training_seed": design["seed"], "receipts": receipts, "bands": bands,
              "source_sha256": {name: sha256((ROOT / name).read_bytes()) for name in sources},
              "serial_decode_seconds": {"single_gelu_beam4": receipts["gelu_beam4"]["seconds"],
                                        "two_generated_width2": sum(receipts[f"{model}_beam2"]["seconds"] for model in MODELS),
                                        "two_saved_width4": sum(receipts[f"{model}_beam4"]["seconds"] for model in MODELS)}}
    if continuations:
        result["continuation"] = {}
        for model, checkpoint in zip(MODELS, design["checkpoints"], strict=True):
            baseline = decoded[model, 4]
            root_hash = receipts[f"{model}_beam4"]["predictions_sha256"]
            proposed, proposed_receipt = read_beam(folder, model, 4, sample, manifest, checkpoint,
                                                   mode="proposed", opening_hash=root_hash)
            oracle, oracle_receipt = read_beam(folder, model, 4, sample, manifest, checkpoint, mode="oracle")
            eligible = set(manifest["bands"]["multiple"])
            rows_by_policy = [(start, more, control) for number, start, more, control in
                              zip(rows, baseline, proposed, oracle, strict=True)
                              if number in eligible and control.get("reason") != "one_clause_target"]
            fixed_slots = [[bool(first_hit(start)), bool(first_hit(more)), bool(first_hit(control)),
                            bool(first_hit({"target": start["target"],
                                            "candidates": backfill(start["candidates"], more["candidates"])}))]
                           for start, more, control in rows_by_policy]
            values = np.asarray(fixed_slots, dtype=np.int64)
            groups = np.arange(len(values))
            difference = values[:, 3] - values[:, 0]
            correct_opening = np.asarray([more.get("opening") == start["target"].partition(";")[0].strip()
                                          for start, more, _ in rows_by_policy])
            same_opening = [(more, oracle) for (_, more, oracle), correct in zip(rows_by_policy, correct_opening, strict=True)
                            if correct]
            result["continuation"][model] = {
                "figures_with_multiple_reference_clauses": len(values),
                "baseline_matches": int(values[:, 0].sum()), "proposed_opening_matches": int(values[:, 1].sum()),
                "oracle_opening_matches": int(values[:, 2].sum()), "interleaved_four_matches": int(values[:, 3].sum()),
                "interleaved_gains_and_losses": [int((difference == sign).sum()) for sign in (1, -1)],
                "interleaved_gain_95": interval(clustered_samples(difference, groups >= 0, groups)),
                "rows_with_a_proposed_opening": sum(bool(more.get("opening")) for _, more, _ in rows_by_policy),
                "rows_with_correct_proposed_opening": int(correct_opening.sum()),
                "oracle_matches_on_incorrect_or_missing_model_openings": int(values[~correct_opening, 2].sum()),
                "rank_differences_with_same_opening": sum(ranked(more) != ranked(oracle) for more, oracle in same_opening),
                "ordinary_misses_with_unfinished_rank": sum(not hit and any(not item["finished"] for item in start["candidates"])
                                                           for (start, _, _), hit in zip(rows_by_policy, values[:, 0], strict=True)),
                "proposed": proposed_receipt, "oracle": oracle_receipt,
            }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--per-band", type=int, default=256)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--continuations", action="store_true", help="include separate oracle and predicted opening runs")
    args = parser.parse_args()
    if args.per_band < 1 or bool(args.design) != bool(args.out) or args.continuations and not args.out:
        parser.error("Require a positive sample size. Supply design and output together to compare beams.")
    test, split = split_evidence(args.split)
    manifest, sample = select(test, split["sha256"]["test"], args.per_band)
    if args.out:
        design = load(args.design)
        if design["test_sha256"] != manifest["test_sha256"]:
            raise ValueError("The checkpoint study and beam evaluation use different test splits.")
        write_json(args.out, compare(test, manifest, design, args.folder, continuations=args.continuations))
    else:
        args.folder.mkdir(parents=True, exist_ok=True)
        (args.folder / "sample.txt").write_bytes(sample)
        write_json(args.folder / "sample.json", manifest)


if __name__ == "__main__":
    main()
