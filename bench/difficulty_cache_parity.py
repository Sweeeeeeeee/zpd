"""Check full-split cached CPU decoding against archived uncached CUDA receipts."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from bench.difficulty_analysis import SPLIT, load, prediction_evidence, split_evidence, strata
from bench.latvia.scan import write_json


RUNS = {"gelu": "test-d16-activation-medium-m4-s32203", "swiglu": "test-d16-activation-medium-gated-m4-s32203"}


def load_predictions(receipt_path, rows_path, test, test_hash, *, cached, device):
    receipt, raw = load(receipt_path), rows_path.read_bytes()
    if not (receipt["kv_cache"] is cached and receipt["device"] == device and receipt["max_new_tokens"] == 64):
        raise ValueError(f"Decoding settings differ from the planned {device} comparison.")
    evidence = prediction_evidence(test, receipt, raw, test_hash)
    return receipt, prediction_rows(raw), evidence[:, 1].astype(bool)


def prediction_rows(raw):
    return [json.loads(line) for line in gzip.decompress(raw).splitlines()]


def ranked(row):
    return [(item["text"], item["finished"], item["translatable"]) for item in row["candidates"]]


def compare(name, evidence, replay, test, split):
    archived, = [folder for folder in evidence.glob(f"pc*/artifacts/{RUNS[name]}") if (folder / "test.json").is_file()]
    test_hash = split["sha256"]["test"]
    left, before, left_exact = load_predictions(archived / "test.json", archived / "test-predictions.jsonl.gz",
                                                test, test_hash, cached=False, device="cuda")
    right, after, right_exact = load_predictions(replay / f"{name}.json", replay / f"{name}.jsonl.gz",
                                                 test, test_hash, cached=True, device="cpu")
    if (left["checkpoint_sha256"], left["step"]) != (right["checkpoint_sha256"], right["step"]):
        raise ValueError(f"The cached {name} run used different weights.")
    changed = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if ranked(a) != ranked(b)]
    exact_changed = [int(i) for i in (left_exact != right_exact).nonzero()[0]]
    # Include every exact-match discrepancy, then a fixed sample of rank-only discrepancies.
    rank_only = sorted(set(changed) - set(exact_changed), key=lambda i: sha256(f"{test_hash}:{i}".encode()).digest())
    selected = sorted(set(exact_changed) | set(rank_only[:20]))
    file = replay / f"{name}-uncached-control.txt"
    control_input = "".join(test[i] + "\n" for i in selected)
    if selected:
        file.write_text(control_input, encoding="utf-8")
    _, _, partitions = strata(test)
    bands = {band: {"rows": int(partitions[band].sum()), "archived_uncached_exact": int(left_exact[partitions[band]].sum()),
                    "cpu_cached_exact": int(right_exact[partitions[band]].sum())}
             for band in ("all", "one", "two", "three_plus")}
    record = {"checkpoint_sha256": left["checkpoint_sha256"], "step": left["step"], "bands": bands,
              "archived_uncached_cuda": {field: left[field] for field in ("predictions_sha256", "seconds")},
              "cpu_cached": {field: right[field] for field in ("predictions_sha256", "seconds")},
              "rank_disagreement_rows": len(changed), "exact_disagreement_rows": exact_changed,
              "cpu_uncached_control_rows": selected}
    brief = replay / f"{name}-uncached-control.json"
    if selected and brief.is_file():
        receipt, uncached, _ = load_predictions(brief, replay / f"{name}-uncached-control.jsonl.gz",
                                                [test[i] for i in selected], sha256(control_input.encode()).hexdigest(),
                                                cached=False, device="cpu")
        if receipt["checkpoint_sha256"] != right["checkpoint_sha256"]:
            raise ValueError("The CPU control did not use the same checkpoint.")
        record["cpu_uncached_control"] = {"predictions_sha256": receipt["predictions_sha256"],
                                          "matches_cached_cpu_ranks": sum(ranked(row) == ranked(after[i]) for i, row in zip(selected, uncached, strict=True)),
                                          "matches_archived_cuda_ranks": sum(ranked(row) == ranked(before[i]) for i, row in zip(selected, uncached, strict=True)),
                                          "disagreements_with_cached_cpu": [i for i, row in zip(selected, uncached, strict=True)
                                                                             if ranked(row) != ranked(after[i])]}
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--arm", action="append", choices=tuple(RUNS))
    args = parser.parse_args()
    test, split = split_evidence(args.split)
    write_json(args.output, {"test_sha256": split["sha256"]["test"], "rows": len(test),
                             "models": {name: compare(name, args.evidence, args.replay, test, split)
                                        for name in (args.arm or RUNS)}})


if __name__ == "__main__":
    main()
