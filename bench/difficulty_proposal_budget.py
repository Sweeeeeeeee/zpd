"""Compare matched checkpoint proposal budgets from frozen held-out predictions."""

import argparse
import gzip
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path


PAIR_PLANS = (
    ("reserve-size", "pc3", (64, 65),
     ("reserve-small-s{seed}", "small", 4), ("reserve-large-s{seed}", "large", 4)),
    ("replicate-size", "pc4", (440, 441),
     ("size-sl-small-m4-s{seed}", "small", 4), ("size-sl-large-m4-s{seed}", "large", 4)),
    ("small-swiglu", "pc5", (540, 541),
     ("size-sg-small-m4-s{seed}", "small", 4), ("size-sg-medium-gated-m4-s{seed}", "medium-gated", 4)),
    ("medium-swiglu", "pc6", (640, 641),
     ("paired-medium-medium-m4-s{seed}", "medium", 4), ("paired-medium-medium-gated-m4-s{seed}", "medium-gated", 4)),
    ("swiglu-microbatch", "pc8", (840, 841),
     ("gated-batch-medium-gated-m2-s{seed}", "medium-gated", 2),
     ("gated-batch-medium-gated-m8-s{seed}", "medium-gated", 8)),
)


def first_hit(row):
    """Return the first finished exact-reference rank, or zero for a miss."""
    for rank, candidate in enumerate(row["candidates"], 1):
        if candidate["finished"] is True and candidate["text"] == row["target"]:
            return rank
    return 0


def agree_at_one(left, right):
    if not left["candidates"] or not right["candidates"]:
        return False
    a, b = left["candidates"][0], right["candidates"][0]
    return a["finished"] is True and b["finished"] is True and a["text"] == b["text"]


def outcomes(left_rank, right_rank):
    return (bool(left_rank), bool(right_rank), 0 < left_rank <= 2 or 0 < right_rank <= 2,
            bool(left_rank or right_rank))


def backfill(first, second, limit=4):
    """Interleave the saved ranks and retain up to four distinct finished strings."""
    if limit <= 0:
        return []
    seen = set()
    result = []
    for pair in zip_longest(first, second):
        for item in pair:
            if item is not None and item["finished"] is True and item["text"] not in seen:
                seen.add(item["text"])
                result.append(item)
                if len(result) == limit:
                    return result
    return result


def usable_one_point(candidates):
    """Keep distinct finished one-point proposals accepted by the translator."""
    return {item["text"] for item in candidates if item["finished"] is True and item["translatable"] is True
            and ";" not in item["text"] and len(item["text"].partition(":")[0].split()) == 1}


def scanner_candidates(beams):
    result = {name: {"total_distinct": 0, "rows_with_any": 0}
              for name in ("left_four", "right_four", "split_two_plus_two")}
    for left, right in zip(*beams, strict=True):
        a, b = left["candidates"], right["candidates"]
        sets = (usable_one_point(a), usable_one_point(b), usable_one_point(a[:2]) | usable_one_point(b[:2]))
        for policy, candidates in zip(result.values(), sets, strict=True):
            policy["total_distinct"] += len(candidates)
            policy["rows_with_any"] += bool(candidates)
    return result


def counts(rows):
    """Aggregate only rank and stratum records, with no ML runtime required."""
    result = {}
    for stratum, include_multi in (("all", None), ("one", False), ("multiple", True)):
        selected = [(left, agree, outcomes(left, right))
                    for multi, left, right, agree in rows if include_multi is None or multi == include_multi]
        result[stratum] = {
            "n": len(selected),
            **dict(zip(("left_four", "right_four", "split_two_plus_two", "union_eight"),
                       (sum(item[i] for _, _, item in selected) for i in range(4)), strict=True)),
            "agreement_at_one": sum(agree for _, agree, _ in selected),
            "agreement_and_joint_miss": sum(agree and not item[-1] for _, agree, item in selected),
            "agreement_stop_hits": sum(left == 1 if agree else item[2] for left, agree, item in selected),
            "agreement_stop_slots": sum(2 if agree else 4 for _, agree, _ in selected),
        }
    return result


def paired_results(payload):
    """Recompute all public counts from the compact input copied to Kaggle."""
    return {pair["id"]: counts(pair["rows"]) for pair in payload["pairs"]}


def load_pair(snapshot, slot, arms, seed, test, digest):
    from bench.difficulty_analysis import load
    from bench.difficulty_windows_audit import load_run

    folder = snapshot / slot
    history = load(folder / "control.json")["history"]
    names = ["test-" + arm[0].format(seed=seed) for arm in arms]
    missing = [name for name in names if history.get(name, {}).get("status", {}).get("state") != "done"]
    if missing:
        return None, missing

    configs, receipts, provenance, beams = [], [], [], []
    for name, (_, profile, microbatch) in zip(names, arms, strict=True):
        config, receipt, detail, _ = load_run(folder, name, test, digest)
        if (detail["profile"], detail["microbatch"], detail["training_steps"], detail["precision"]) != (
                profile, microbatch, 10000, "bf16"):
            raise ValueError(f"{name}: checkpoint training conditions differ from the protocol")
        path = folder / "artifacts" / name / "test-predictions.jsonl.gz"
        configs.append(config)
        receipts.append(receipt)
        provenance.append(detail)
        beams.append([json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()])

    a, b = (config["train"] for config in configs)
    batch_fields = {"batch_size", "grad_accum"}
    differs = {key for key in a.keys() | b.keys() if a.get(key) != b.get(key)}
    if (a["seed"] != seed or b["seed"] != seed or differs - batch_fields
            or a["batch_size"] * a["grad_accum"] != b["batch_size"] * b["grad_accum"]
            or configs[0]["sources"] != configs[1]["sources"] or configs[0]["split"] != configs[1]["split"]
            or receipts[0]["kv_cache"] != receipts[1]["kv_cache"]):
        raise ValueError(f"{slot} seed {seed}: training or decoding controls differ")
    return (provenance, beams), []


def study(snapshot, split):
    import numpy as np

    from bench.difficulty_analysis import clustered_samples, interval, split_evidence, strata

    test, manifest = split_evidence(split)
    groups, _, strata_masks = strata(test)
    masks = {key: strata_masks[key] for key in ("all", "one", "multiple")}
    digest = manifest["sha256"]["test"]
    payload = {"test_sha256": digest, "pairs": []}
    details, missing, scanner = {}, {}, {}
    for name, slot, seeds, left, right in PAIR_PLANS:
        for seed in seeds:
            pair_id = f"{name}-{seed}"
            paired, incomplete = load_pair(snapshot, slot, (left, right), seed, test, digest)
            if incomplete:
                missing[pair_id] = incomplete
                continue
            provenance, beams = paired
            rows = [(bool(multi), first_hit(a), first_hit(b), agree_at_one(a, b))
                    for multi, a, b in zip(masks["multiple"], *beams, strict=True)]
            scanner[pair_id] = scanner_candidates(beams)
            payload["pairs"].append({"id": pair_id, "rows": rows})
            flags = np.asarray([outcomes(a, b) for _, a, b, _ in rows], dtype=int)
            intervals = {}
            for stratum, mask in masks.items():
                intervals[stratum] = {
                    base: interval(clustered_samples(flags[:, 2] - flags[:, idx], mask, groups))
                    for idx, base in enumerate(("left_four", "right_four"))
                }
            details[pair_id] = {"left": provenance[0], "right": provenance[1],
                                "split_minus_baseline_figure_bootstrap_95": intervals}
    if not payload["pairs"]:
        raise ValueError("No complete held-out pairs matched the protocol")
    encoded = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    report = {"test_sha256": digest, "rank_input_sha256": sha256(encoded).hexdigest(),
              "candidate_policies": paired_results(payload), "provenance": details, "pending_pairs": missing,
              "scanner_candidates": scanner}
    return report, encoded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report, encoded = study(args.snapshot, args.split)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "proposal-budget.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    (args.output / "proposal-ranks.json.gz").write_bytes(gzip.compress(encoded, mtime=0))


if __name__ == "__main__":
    main()
