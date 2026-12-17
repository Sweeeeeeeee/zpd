"""Compare a three-wide search with truncating a four-wide search."""

import argparse
from collections import Counter
from pathlib import Path

from bench.difficulty_analysis import SPLIT, load, prediction_evidence, reference_format, sha256, split_evidence, strata
from bench.difficulty_cache_parity import prediction_rows, ranked
from bench.difficulty_equivalent_proposals import notation_keys
from bench.difficulty_training_neighbors import matches, neighbors, retrieved_auxiliary
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys


def compare(replay, split_path):
    test, split = split_evidence(split_path)
    design = load(replay / "beam3-design.json")
    indices = [row["row"] for row in design["rows"]]
    sample = [test[i] for i in indices]
    sample_hash = sha256("".join(f"{line}\n" for line in sample).encode())
    targets = [example_keys(line) for line in sample]
    _, _, bands = strata(sample)
    groups = ("one", "two", "three_plus")
    assigned = [band for i in range(len(sample)) for band in groups if bands[band][i]]
    if not (design["test_sha256"] == split["sha256"]["test"] and sample_hash == design["selected_sha256"]
            and len({row[1] for row in targets}) == len(sample)
            and Counter(assigned) == {band: 48 for band in groups}
            and assigned == [row["band"] for row in design["rows"]]):
        raise ValueError("The stratified sample differs from the frozen design.")
    wide, narrow = (load(replay / f"{name}.json") for name in ("gelu", "beam3-gelu"))
    settings = ("checkpoint_sha256", "step", "device", "threads", "kv_cache")
    if any(wide[key] != narrow[key] for key in settings):
        raise ValueError("Both widths must run the same checkpoint and decoding setup.")
    raw_wide, raw_narrow = ((replay / f"{name}.jsonl.gz").read_bytes() for name in ("gelu", "beam3-gelu"))
    prediction_evidence(test, wide, raw_wide, split["sha256"]["test"])
    prediction_evidence(sample, narrow, raw_narrow, sample_hash, beam_width=3)
    four = prediction_rows(raw_wide)
    three = prediction_rows(raw_narrow)

    train_bytes = (split_path / "train.txt").read_bytes()
    if sha256(train_bytes) != split["sha256"]["train"]:
        raise ValueError("The training references differ from the frozen split.")
    train = [example_keys(line) for line in train_bytes.decode().splitlines()]
    nearest, _ = neighbors(train, targets)
    rows = []
    for i, line, short, neighbor, band in zip(indices, sample, three, nearest, assigned, strict=True):
        prompt, ref = line.split("<aux>", 1)
        text, target = reference_format(ref), notation_keys(prompt, ref)
        long = four[i]

        def hits(candidates):
            return any(row["finished"] and matches(prompt, row["text"], text, target) for row in candidates)

        index = neighbor["training_row"]
        candidate = retrieved_auxiliary(prompt, train[index][3][1]) if index is not None else ""
        truncated, actual = hits(long["candidates"][:3]), hits(short["candidates"])
        retrieved = matches(prompt, candidate, text, target)
        rows.append({"row": i, "band": band, "same_first_three": ranked(long)[:3] == ranked(short),
                     "same_reordered_training_figure": neighbor["same_figure_with_reordered_clauses"],
                     "beam_four": hits(long["candidates"]), "truncate_four_to_three": truncated, "beam_three": actual,
                     "truncate_plus_reference": truncated or retrieved, "beam_three_plus_reference": actual or retrieved})
    measures = ("same_first_three", "same_reordered_training_figure", "beam_four", "truncate_four_to_three",
                "beam_three", "truncate_plus_reference", "beam_three_plus_reference")
    blocks = {"all": rows, "multiple": [row for row in rows if row["band"] != "one"]}
    blocks.update((band, [row for row in rows if row["band"] == band]) for band in groups)
    return {"scope": "Fixed balanced sample with 48 unique figures per reference size band",
            "test_sha256": design["test_sha256"], "sample_sha256": sample_hash,
            "checkpoint_sha256": wide["checkpoint_sha256"], "prediction_sha256": {4: sha256(raw_wide), 3: sha256(raw_narrow)},
            "bands": {band: {"rows": len(block), **{key: sum(row[key] for row in block) for key in measures}}
                      for band, block in blocks.items()}, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, compare(args.replay, args.split))


if __name__ == "__main__":
    main()
