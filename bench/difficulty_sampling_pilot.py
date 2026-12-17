"""Prepare and audit a matched CPU pilot with more multi-point training examples."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import median

from bench.difficulty_analysis import SPLIT, load, reference_format, sha256, split_evidence, strata
from bench.latvia.scan import ROOT, write_json


MODEL = ROOT / "geo-lm/configs/model_mini.json"
ARMS = ("natural", "multi-weighted")
SEEDS = (20261217, 20261218)
STEPS = 600


def point_count(reference):
    clauses = [clause.partition(":") for clause in reference.split(";") if clause.strip()]
    if any(not names.strip() or not separator or not predicates.strip() for names, separator, predicates in clauses):
        return 0
    return sum(len(names.split()) for names, _, _ in clauses)


def prepare(directory, split, steps, full_test):
    import torch
    from geo_lm.checkpoint import save_checkpoint
    from geo_lm.config import ModelConfig
    from geo_lm.model import create_model
    from geo_lm.tokenizer import GeoTokenizer

    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    test, manifest = split_evidence(split)
    train_file = (split / "train.txt").resolve()
    train = train_file.read_text(encoding="utf-8").splitlines()
    sizes = [point_count(line.split("<aux>", 1)[1]) for line in train]
    counts = Counter(min(3, size) for size in sizes)
    extra = [line for line, size in zip(train, sizes, strict=True) if size > 1]
    tokenizer = GeoTokenizer.build(train)
    config = ModelConfig.from_json(MODEL)
    weighted = directory / "multi-weighted.txt"
    weighted.write_text("\n".join(train + extra + extra) + "\n", encoding="utf-8")
    groups, _, masks = strata(test)
    sample = make_sample(test, groups, masks, full_test)
    sample_file = directory / "test-sample.txt"
    sample_file.write_text("".join(test[row["test_row"]] + "\n" for row in sample), encoding="utf-8")
    inputs = {"natural": train_file, "multi-weighted": weighted}
    starts = {}
    for seed in SEEDS:
        torch.manual_seed(seed)
        model = create_model(config, tokenizer)
        initial = directory / f"s{seed}-initial.pt"
        save_checkpoint(initial, model, tokenizer, step=0)
        starts[seed] = sha256(initial.read_bytes())
        for arm, source in inputs.items():
            folder = directory / f"{arm}-s{seed}"
            folder.mkdir(exist_ok=False)
            copyfile(initial, folder / "last.pt")
            write_json(folder / "plan.json", {
                "model_config": str(MODEL), "train_data": str(source), "val_data": str((split / "val.txt").resolve()),
                "out_dir": str(folder), "device": "cpu", "num_threads": 2, "seed": seed,
                "lr": 0.002, "min_lr": 0.0002, "warmup_steps": 50, "batch_size": 16, "max_steps": steps,
                "eval_every": min(400, steps // 3), "ckpt_every": 100, "log_every": 25, "eval_generate": 0,
                "inference_only_best": True,
            })
        initial.unlink()
    write_json(directory / "sampling-design.json", {
        "split_sha256": manifest["sha256"], "sample_sha256": sha256(sample_file.read_bytes()),
        "train_sha256": {arm: sha256(source.read_bytes()) for arm, source in inputs.items()},
        "model_config_sha256": sha256(MODEL.read_bytes()), "initial_weights_sha256": starts,
        "original_training_point_counts": counts, "multi_weighted_repeats": 3,
        "sample": sample, "full_test": full_test, "steps": steps, "batch_size": 16,
    })


def make_sample(test, groups, masks, full_test):
    sample = []
    rng = Random(SEEDS[0])
    seen = set()
    for band, limit in (("three_plus", 36), ("two", 36), ("one", 72)):
        candidates = [i for i in range(len(test)) if masks[band][i]]
        if full_test:
            sample.extend({"test_row": i, "point_band": band} for i in candidates)
            continue
        rng.shuffle(candidates)
        used = 0
        for i in candidates:
            if groups[i] in seen:
                continue
            seen.add(groups[i])
            sample.append({"test_row": i, "point_band": band})
            used += 1
            if used == limit:
                break
        if used != limit:
            raise ValueError(f"Too few distinct figures for {band}")
    return sorted(sample, key=lambda row: row["test_row"]) if full_test else sample


def report(directory):
    design = load(directory / "sampling-design.json")
    sample = (directory / "test-sample.txt").read_bytes()
    if sha256(sample) != design["sample_sha256"]:
        raise ValueError("Held-out sampling pilot inputs changed")
    bands = [item["point_band"] for item in design["sample"]]
    results = {}
    for seed in SEEDS:
        pair = {}
        for arm in ARMS:
            folder = directory / f"{arm}-s{seed}"
            predictions = (folder / "test-predictions.jsonl.gz").read_bytes()
            receipt = load(folder / "test.json")
            log = [json.loads(line) for line in (folder / "log.jsonl").read_text().splitlines()]
            config = load(folder / "config.json")
            best = min((entry for entry in log if entry["event"] == "eval"), key=lambda entry: entry["val_loss"])
            if not (receipt["predictions_sha256"] == sha256(predictions)
                    and receipt["checkpoint_sha256"] == sha256((folder / "best.pt").read_bytes())
                    and receipt["data_sha256"] == design["sample_sha256"] and receipt["beam"] == 4
                    and receipt["max_new_tokens"] == 64 and receipt["kv_cache"] is True
                    and receipt["step"] == best["step"] and log[0]["step"] == 0
                    and config["seed"] == seed and config["batch_size"] == design["batch_size"]
                    and config["max_steps"] == log[-1]["step"] == design["steps"] and log[-1]["event"] == "finish"
                    and sha256(Path(config["train_data"]).read_bytes()) == design["train_sha256"][arm]
                    and sha256(Path(config["val_data"]).read_bytes()) == design["split_sha256"]["val"]):
                raise ValueError(f"{folder.name}: incomplete or mismatched sampling pilot evidence")
            hits = Counter()
            proposal_composition = {}
            rows = [json.loads(line) for line in gzip.decompress(predictions).splitlines()]
            for i, (line, row, band) in enumerate(zip(sample.decode().splitlines(), rows, bands, strict=True)):
                target = reference_format(line.split("<aux>", 1)[1])
                if row["i"] != i or row["target"] != target:
                    raise ValueError(f"{folder.name}: held-out row {i} does not match the fixed sample")
                finished = [c["text"] for c in row["candidates"] if c["finished"]]
                hits[band] += target in finished
                stats = proposal_composition.setdefault(band, Counter())
                opening = target.partition(";")[0].strip()
                stats["any_finished_multi_point"] += any(point_count(candidate) > 1 for candidate in finished)
                stats["any_matching_opening"] += any(candidate.partition(";")[0].strip() == opening
                                                     for candidate in finished)
                stats["without_finished_candidate"] += not finished
            if sum(hits.values()) != receipt["beam_hits"]:
                raise ValueError(f"{folder.name}: score disagrees with evaluation receipt")
            pair[arm] = {
                "hits": dict(hits), "training_s": log[-1]["session_seconds"],
                "proposal_composition": proposal_composition,
                "best_step": best["step"], "val_loss": best["val_loss"],
                "checkpoint_sha256": receipt["checkpoint_sha256"],
                "predictions_sha256": receipt["predictions_sha256"], "decode_s": receipt["seconds"],
            }
        results[seed] = pair
    write_json(directory / "sampling-pilot.json", {
        "design": design, "rows_by_band": Counter(bands), "pairs": results,
        "median_paired_training_time_ratio": median(pair[ARMS[1]]["training_s"] / pair[ARMS[0]]["training_s"]
                                                       for pair in results.values()),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--steps", type=int, default=STEPS, choices=(600, 1600))
    parser.add_argument("--full-test", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        prepare(args.directory, args.split, args.steps, args.full_test)
    else:
        report(args.directory)
