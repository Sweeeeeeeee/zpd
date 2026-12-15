"""Build a CPU notebook that reuses the already-hosted Kaggle seed-11 output."""

import argparse
import gzip
from hashlib import sha256
import inspect
import json
from pathlib import Path
from zipfile import ZipFile

from bench.difficulty_proposal_budget import agree_at_one, counts, first_hit, outcomes


ARCHIVE = "zpd-training-evidence.zip"
PROFILES = ("medium", "medium-gated")


def replay_archive(path):
    with ZipFile(path) as evidence:
        manifest = json.loads(evidence.read("manifest.json"))
        if manifest["seed"] != 11 or sorted((item["profile"], item["run"], item["test"])
                                           for item in manifest["states"]) != [
                                                   (profile, "complete", "complete") for profile in PROFILES]:
            raise ValueError("Expected the two completed seed-11 Kaggle runs")
        rows, hashes, test_hashes = [], [], []
        for profile in PROFILES:
            data = evidence.read(f"{profile}/test-predictions.jsonl.gz")
            receipt = json.loads(evidence.read(f"{profile}/test.json"))
            digest = sha256(data).hexdigest()
            records = [json.loads(line) for line in gzip.decompress(data).splitlines()]
            if (digest != receipt["predictions_sha256"] or receipt["problems"] != 1983 or len(records) != 1983
                    or receipt["beam"] != 4 or receipt["max_new_tokens"] != 64):
                raise ValueError(f"{profile}: prediction digest or fixed test budget differs")
            rows.append(records)
            hashes.append(digest)
            test_hashes.append(receipt["data_sha256"])
    if test_hashes[0] != test_hashes[1]:
        raise ValueError("The two archived checkpoints used different test splits")

    compact = []
    for index, (left, right) in enumerate(zip(*rows, strict=True)):
        if (left["i"] != index or right["i"] != index or left["target"] != right["target"]
                or len(left["candidates"]) > 4 or len(right["candidates"]) > 4):
            raise ValueError(f"Prediction row {index} is out of alignment")
        points = sum(len(clause.partition(":")[0].split()) for clause in left["target"].split(";") if clause.strip())
        if points == 0:
            raise ValueError(f"Prediction row {index} has no reference point")
        compact.append((points > 1, first_hit(left), first_hit(right), agree_at_one(left, right)))
    return {"archive_sha256": sha256(path.read_bytes()).hexdigest(), "test_sha256": test_hashes[0],
            "prediction_sha256": dict(zip(PROFILES, hashes, strict=True)),
            "candidate_policies": {"kaggle-seed-11": counts(compact)}}


def notebook():
    functions = "\n\n".join(inspect.getsource(function) for function in
                            (first_hit, agree_at_one, outcomes, counts, replay_archive))
    source = f"""import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
import time

PROFILES = {PROFILES!r}
{functions}

started = time.perf_counter()
paths = list(Path("/kaggle/input").rglob({ARCHIVE!r}))
if len(paths) != 1:
    raise ValueError("Attach exactly the previous seed-11 Kaggle output")
result = replay_archive(paths[0])
result["seconds"] = time.perf_counter() - started
Path("/kaggle/working/proposal-budget-replay.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\\n")
print("Verified and evaluated", result["candidate_policies"]["kaggle-seed-11"]["all"]["n"], "held-out rows.")
"""
    return {
        "cells": [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                   "source": source.splitlines(keepends=True)}],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4,
        "nbformat_minor": 4,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(notebook(), indent=1) + "\n")
