"""Compare cached and uncached decoding on the same held-out figures and checkpoint."""

import argparse
from hashlib import file_digest, sha256
import os
from pathlib import Path
from statistics import median
from time import perf_counter

import torch

from bench.difficulty_analysis import ROOT, SPLIT, reference_format, split_evidence, strata
from bench.latvia.scan import write_json
from bench.measurement_cache import measurements, require_single_thread
from geo_lm import load_checkpoint


BEAM = 4
TOKEN_CAP = 64
ROWS_PER_BAND = 12
SALT = "zpd-dec17-cache-evaluation-v1"


def freeze(test, test_hash):
    groups, _, masks = strata(test)
    chosen, used = [], set()
    for band in ("three_plus", "two", "one"):
        eligible = sorted((sha256(f"{SALT}:{test_hash}:{index}".encode()).digest(), index)
                          for index, included in enumerate(masks[band]) if included)
        selected = []
        for _, row in eligible:
            if groups[row] not in used:
                used.add(groups[row])
                selected.append((band, row))
            if len(selected) == ROWS_PER_BAND:
                break
        if len(selected) != ROWS_PER_BAND:
            raise ValueError(f"Too few distinct figures for {band}.")
        chosen.extend(selected)
    return chosen


def decode(model, tokenizer, prompt, cached):
    room = min(TOKEN_CAP, model.cfg.context_length - len(prompt))
    if room < 1:
        return {"seconds": None, "ranked": []}
    start = perf_counter()
    hypotheses = model.beam_search(prompt, BEAM, room, tokenizer.eos_id, use_cache=cached)
    seconds = perf_counter() - start
    return {"seconds": seconds, "ranked": [{"tokens": item.tokens, "finished": item.finished,
                                         "text": reference_format(tokenizer.decode(item.tokens))}
                                        for item in hypotheses]}


def summarize(rows):
    comparable = [row for row in rows if row["uncached"]["seconds"] is not None and row["cached"]["seconds"] is not None]
    if not comparable:
        raise ValueError("No comparison has enough room for generation.")
    return {"rows": len(rows), "comparable": len(comparable),
            "identical_ranked_lists": sum(row["uncached"]["ranked"] == row["cached"]["ranked"] for row in comparable),
            "same_exact_decision": sum(exact(row, "uncached") == exact(row, "cached") for row in comparable),
            "exact_at_four": {arm: sum(exact(row, arm) for row in comparable) for arm in ("uncached", "cached")},
            "wall_decode_seconds": {arm: round(sum(row[arm]["seconds"] for row in comparable), 6)
                                    for arm in ("uncached", "cached")},
            "median_paired_cached_over_uncached": round(median(row["cached"]["seconds"] / row["uncached"]["seconds"]
                                                                for row in comparable), 6)}


def exact(row, arm):
    return any(item["finished"] and item["text"] == row["target"] for item in row[arm]["ranked"])


def run(checkpoint, output, split):
    require_single_thread()
    affinity = sorted(os.sched_getaffinity(0))
    if len(affinity) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    torch.manual_seed(0)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    with checkpoint.open("rb") as file:
        digest = file_digest(file, "sha256").hexdigest()
    model, tokenizer, receipt = load_checkpoint(checkpoint, map_location="cpu")
    step = receipt["step"]
    del receipt
    model.eval()
    test, manifest = split_evidence(split)
    test_hash = manifest["sha256"]["test"]
    selection = freeze(test, test_hash)
    config = {"test_sha256": test_hash, "rows": [list(item) for item in selection], "selection_salt": SALT,
              "beam": BEAM, "token_cap": TOKEN_CAP, "checkpoint_sha256": digest, "checkpoint_step": step,
              "logical_cpu": affinity[0], "torch": torch.__version__, "parameters": sum(p.numel() for p in model.parameters()),
              "dtype": str(next(model.parameters()).dtype), "context_length": model.cfg.context_length,
              "source_sha256": {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest()
                                for path in (Path(__file__), ROOT / "geo-lm/geo_lm/model.py")}}
    warmup = tokenizer.encode_prompt(test[selection[0][1]].split("<aux>", 1)[0].strip())
    for mode in (False, True):
        model.beam_search(warmup, BEAM, min(4, model.cfg.context_length - len(warmup)), tokenizer.eos_id, use_cache=mode)
    rows = []
    with measurements(output, config) as get:
        for index, (band, row) in enumerate(selection):
            problem, reference = test[row].split("<aux>", 1)
            prompt = tokenizer.encode_prompt(problem.strip())
            modes = (False, True) if index % 2 == 0 else (True, False)
            results = {("cached" if mode else "uncached"): get(row, mode, lambda: decode(model, tokenizer, prompt, mode))
                       for mode in modes}
            rows.append({"row": row, "band": band, "prompt_tokens": len(prompt),
                         "target": reference_format(reference), **results})
            if index % 6 == 5:
                print(f"Decoded {index + 1}/{len(selection)} figures in both modes", flush=True)
        write_json(output, {**config, "summary": summarize(rows), "comparisons": rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    run(args.checkpoint, args.output, args.split)


if __name__ == "__main__":
    main()
