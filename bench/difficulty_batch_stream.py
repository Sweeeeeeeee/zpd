"""Measure how a matched microbatch comparison changes the training data stream."""

import argparse
from collections import Counter
from hashlib import file_digest
from itertools import chain, islice
import json
from pathlib import Path
from random import Random

from geo_lm.tokenizer import GeoTokenizer
from geo_lm.train import batches, encode_all, read_pairs

from bench.latvia.scan import write_json


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("geo-lm/geo_lm/train.py", "geo-lm/geo_lm/tokenizer.py")


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def summary(receipt_paths, train_path, windows):
    receipts = [json.loads(path.read_text(encoding="utf-8")) for path in receipt_paths]
    left, right = receipts
    train = [row["train"] for row in receipts]
    changes = {name for name in train[0].keys() | train[1].keys() if train[0].get(name) != train[1].get(name)}
    if (changes != {"batch_size", "grad_accum"} or left["model"] != right["model"]
            or left["split"] != right["split"] or left["sources"] != right["sources"]):
        raise ValueError("Training receipts must differ only in microbatch and accumulation size.")
    sizes = [row["batch_size"] for row in train]
    counts = [row["grad_accum"] for row in train]
    if len(set(size * count for size, count in zip(sizes, counts))) != 1:
        raise ValueError("Training receipts have different effective batch sizes.")
    source_hashes = {name: digest(ROOT / name) for name in SOURCES}
    train_hash = digest(train_path)
    if (train_hash != left["split"]["sha256"]["train"]
            or any(left["sources"].get(name) != value for name, value in source_hashes.items())):
        raise ValueError("Training rows or batching code differ from the recorded comparison.")
    if not windows or any(count < 1 or count > train[0]["max_steps"] for count in windows):
        raise ValueError("Each requested window must fit inside the training run.")

    pairs = read_pairs(train_path, train[0].get("max_examples", 0))
    tokenizer = GeoTokenizer.build(problem + " " + answer for problem, answer in pairs)
    examples, dropped = encode_all(tokenizer, pairs, left["model"]["context_length"])
    for path in receipt_paths:
        with path.with_name("log.jsonl").open(encoding="utf-8") as file:
            start = json.loads(file.readline())
        if not (start["event"] == "start" and start["step"] == 0 and start["train"] == len(examples)
                and start["vocab"] == len(tokenizer)):
            raise ValueError(f"{path.parent.name}: the data do not match a fresh training run.")
    inputs = [(range(len(seq)), i) for i, (seq, _) in enumerate(examples)]
    targets = [len(seq) - start for seq, start in examples]
    del pairs, examples
    seed = train[0]["seed"]
    streams = [batches(inputs, size, Random(seed)) for size in sizes]
    seen = [Counter(), Counter()]
    target_tokens, input_slots, input_nonpad, short = [0, 0], [0, 0], [0, 0], [0, 0]
    same_update, matched_rows, min_rows = 0, 0, 0
    checkpoints = []
    for step in range(1, max(windows) + 1):
        updates = []
        for i, (stream, count) in enumerate(zip(streams, counts)):
            parts = list(islice(stream, count))
            ids = [row_id for _, row_id in chain.from_iterable(parts)]
            update = Counter(ids)
            seen[i].update(update)
            updates.append(update)
            short[i] += len(ids) != sizes[i] * count
            target_tokens[i] += sum(targets[row_id] for row_id in ids)
            input_nonpad[i] += sum(len(length) - 1 for length, _ in chain.from_iterable(parts))
            input_slots[i] += sum(len(part) * (max(len(length) for length, _ in part) - 1) for part in parts)
        same_update += updates[0] == updates[1]
        matched_rows += sum((updates[0] & updates[1]).values())
        min_rows += min(map(sum, (updates[0].values(), updates[1].values())))
        if step in windows:
            checkpoints.append({"updates": step, "identical_update_row_multisets": same_update,
                                "matched_row_occurrences_in_same_update": matched_rows,
                                "comparable_row_occurrences_in_same_update": min_rows,
                                "row_occurrences": [sum(counter.values()) for counter in seen],
                                "unique_rows_seen": list(map(len, seen)),
                                "shared_unique_rows_seen": len(seen[0].keys() & seen[1].keys()),
                                "short_updates": short.copy(), "supervised_tokens": target_tokens.copy(),
                                "input_tokens_without_padding": input_nonpad.copy(),
                                "input_token_slots_with_padding": input_slots.copy()})
    return {"seed": seed, "microbatch_sizes": sizes, "accumulations": counts, "discarded_rows": dropped,
            "train_sha256": train_hash, "code_sha256": source_hashes,
            "receipt_sha256": [digest(path) for path in receipt_paths], "windows": checkpoints}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path, help="run.json for the first fresh training run")
    parser.add_argument("right", type=Path, help="run.json for the matched fresh training run")
    parser.add_argument("train", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--at", type=int, nargs="+", default=(100, 1000, 10000))
    args = parser.parse_args()
    write_json(args.output, summary((args.left, args.right), args.train, set(args.at)))


if __name__ == "__main__":
    main()
