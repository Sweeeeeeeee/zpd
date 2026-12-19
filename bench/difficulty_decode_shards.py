"""Resume a deterministic CPU decoding study from validated groups of rows."""

import argparse
from collections import Counter
import fcntl
import gzip
import json
from pathlib import Path
import subprocess
import sys

from bench.difficulty_analysis import ROOT, load, prediction_evidence, sha256
from bench.difficulty_cache_parity import prediction_rows
from bench.latvia.scan import write_json


def encoded_rows(rows):
    return gzip.compress("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode(), mtime=0)


def shard_windows(lines, size, oracle):
    windows = []
    pending = []
    offset = 0
    for start in range(0, len(lines), size):
        pending.extend(lines[start:start + size])
        if oracle and not any(line.partition(b"<aux>")[2].partition(b";")[2].strip() for line in pending):
            continue
        windows.append((offset, pending))
        offset += len(pending)
        pending = []
    if not windows:
        raise ValueError("An oracle decode requires at least one multi-clause reference.")
    windows[-1][1].extend(pending)
    return windows


def run(args, work, lock):
    data = args.val.read_bytes()
    lines = data.splitlines(keepends=True)
    if not lines or any(b"<aux>" not in line for line in lines):
        raise ValueError("Every row must contain a reference delimiter.")
    windows = shard_windows(lines, args.shard_size, args.given_first_clause)
    previous_raw = args.continue_from.read_bytes() if args.continue_from else None
    previous = prediction_rows(previous_raw) if previous_raw is not None else None
    if previous is not None and len(previous) != len(lines):
        raise ValueError("The continuation input must cover the same rows.")
    plan = {"data_sha256": sha256(data), "checkpoint_sha256": args.checkpoint_sha256, "beam": args.beam,
            "shard_size": args.shard_size, "given_first_clause": args.given_first_clause,
            "opening_source_sha256": sha256(previous_raw) if previous_raw is not None else None,
            "source_sha256": {name: sha256((ROOT / name).read_bytes()) for name in
                              ("geo-lm/scripts/eval_aux.py", "geo-lm/geo_lm/model.py", "pipeline/translate.py")}}
    plan_path = work / "plan.json"
    if plan_path.exists() and load(plan_path) != plan:
        raise ValueError("The saved decode shards use different inputs or settings.")
    if not plan_path.exists():
        write_json(plan_path, plan)

    receipts, merged = [], []
    for offset, subset in windows:
        window = b"".join(subset)
        tag = work / f"rows-{offset:05d}"
        data_path, receipt_path, rows_path = (tag.with_suffix(ext) for ext in (".txt", ".json", ".jsonl.gz"))
        opening = (encoded_rows([{**row, "i": i} for i, row in enumerate(previous[offset:offset + len(subset)])])
                   if previous is not None else None)
        if not (receipt_path.is_file() and rows_path.is_file()):
            data_path.write_bytes(window)
            options = []
            if opening is not None:
                previous_path = tag.with_suffix(".opening.jsonl.gz")
                previous_path.write_bytes(opening)
                options = ["--continue-from", str(previous_path)]
            elif args.given_first_clause:
                options = ["--given-first-clause"]
            command = [sys.executable, str(ROOT / "geo-lm/scripts/eval_aux.py"), str(args.checkpoint),
                       "--val", str(data_path), "--n", "0", "--beam", str(args.beam), "--device", "cpu",
                       "--threads", "1", "--kv-cache", "--out", str(receipt_path), "--rows", str(rows_path), *options]
            with tag.with_suffix(".log").open("w", encoding="utf-8") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, pass_fds=(lock.fileno(),), check=True)
        receipt, raw = load(receipt_path), rows_path.read_bytes()
        expected_opening = sha256(opening) if opening is not None else None
        if (receipt["checkpoint_sha256"] != plan["checkpoint_sha256"] or receipt["device"] != "cpu"
                or receipt["threads"] != 1 or receipt["kv_cache"] is not True
                or bool(receipt.get("given_first_clause")) != args.given_first_clause
                or receipt.get("opening_source_sha256") != expected_opening):
            raise ValueError(f"Decoded rows from {offset} use different mode or checkpoint settings.")
        prediction_evidence(window.decode().splitlines(), receipt, raw, sha256(window), beam_width=args.beam)
        receipts.append(receipt)
        merged.extend({**row, "i": row["i"] + offset} for row in prediction_rows(raw))
        print(f"Validated {len(merged)}/{len(lines)} rows", flush=True)

    raw = encoded_rows(merged)
    counts = {key: sum(receipt[key] for receipt in receipts)
              for key in ("problems", "hypotheses", "prompt_too_long", "top1_hits", "beam_hits", "with_translatable", "seconds")}
    skipped = sum(receipt.get("one_clause_targets_skipped", 0) for receipt in receipts)
    applicable = counts["problems"] - skipped
    candidates = [candidate for row in merged for candidate in row["candidates"]]
    rejected = Counter()
    for receipt in receipts:
        rejected.update(receipt["rejected"])
    result = {**receipts[0], **counts, "data": str(args.val), "data_sha256": plan["data_sha256"],
              "predictions_sha256": sha256(raw), "seconds": round(counts["seconds"], 1), "rejected": dict(rejected),
              "exact_at_1": round(counts["top1_hits"] / applicable, 3),
              f"exact_at_{args.beam}": round(counts["beam_hits"] / applicable, 3),
              "problems_with_translatable": round(counts["with_translatable"] / applicable, 3),
              "finished_rate": round(sum(c["finished"] for c in candidates) / max(len(candidates), 1), 3),
              "translatable_rate": round(sum(c["translatable"] for c in candidates) / max(len(candidates), 1), 3),
              "decode_shards": [{"rows": receipt["problems"], "seconds": receipt["seconds"],
                                 "prediction_sha256": receipt["predictions_sha256"]} for receipt in receipts]}
    if previous is not None:
        result.update(opening_source_sha256=plan["opening_source_sha256"],
                      rows_with_opening=sum(receipt["rows_with_opening"] for receipt in receipts))
    if args.given_first_clause:
        result["one_clause_targets_skipped"] = skipped
    prediction_evidence(data.decode().splitlines(), result, raw, plan["data_sha256"], beam_width=args.beam)
    temporary = args.rows.with_suffix(".tmp")
    temporary.write_bytes(raw)
    temporary.replace(args.rows)
    write_json(args.out, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--checkpoint-sha256", required=True)
    parser.add_argument("--val", type=Path, required=True)
    parser.add_argument("--beam", type=int, required=True)
    parser.add_argument("--shard-size", type=int, default=64)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rows", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--continue-from", type=Path)
    mode.add_argument("--given-first-clause", action="store_true")
    args = parser.parse_args()
    if args.beam < 1 or args.shard_size < 1:
        parser.error("Require a positive beam width and shard size.")
    work = args.out.with_suffix(".shards")
    work.mkdir(parents=True, exist_ok=True)
    with (work / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args, work, lock)
