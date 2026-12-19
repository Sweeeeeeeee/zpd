"""Check whether Windows recipe effects survive conservative notation equivalence."""

import argparse
from functools import lru_cache
from pathlib import Path

import numpy as np

from bench.difficulty_analysis import SPLIT, reference_format, split_evidence, strata
from bench.difficulty_equivalent_proposals import notation_keys
from bench.difficulty_fleet_ensemble import load_rows
from bench.difficulty_fleet_replication import BANDS, collect_studies, paired_intervals, rounded
from bench.latvia.scan import write_json


def note_scores(rows, targets, exact, canonical):
    verified = np.copy(exact).astype(bool)
    for i, (row, want) in enumerate(zip(rows, targets, strict=True)):
        if verified[i] or want is None:
            continue
        for item in row["candidates"]:
            if item["finished"]:
                candidate = canonical(i, item["text"])
                if candidate is not None and candidate[1] == want[1]:
                    verified[i] = True
                    break
    return verified


def audit(evidence, split_path):
    test, split = split_evidence(split_path)
    group_ids, _, bands = strata(test)
    fields = [line.split("<aux>", 1) for line in test]
    targets = [notation_keys(prompt, reference_format(reference)) for prompt, reference in fields]

    @lru_cache(maxsize=24000)
    def canonical(row, candidate):
        return notation_keys(fields[row][0], candidate)

    output = []
    for study in collect_studies(evidence, test, split):
        pairs = study["pairs"]
        if not pairs:
            continue
        literal, normalized = [], []
        for left, right in pairs.values():
            exact = [arm[2][:, 1] for arm in (left, right)]
            scores = [note_scores(load_rows(evidence, study, arm), targets, plain, canonical)
                      for arm, plain in zip((left, right), exact, strict=True)]
            literal.append(exact)
            normalized.append(scores)
        plain, normalized = np.asarray(literal), np.asarray(normalized, dtype=np.int16)
        stats = {}
        for band in BANDS:
            mask = bands[band]
            before, after = plain[:, :, mask], normalized[:, :, mask]
            delta = after[:, 1, :] - after[:, 0, :]
            stats[band] = {"rows": int(mask.sum()), "literal_rates": [rounded(x) for x in before.mean(axis=(0, 2))],
                           "normalized_rates": [rounded(x) for x in after.mean(axis=(0, 2))],
                           "normalized_delta": rounded(delta.mean()),
                           "missed_by_all_normalized": [int((~side.astype(bool).any(axis=0)).sum())
                                                        for side in np.moveaxis(after, 1, 0)],
                           **paired_intervals(delta, group_ids[mask])}
        output.append({"phase": study["phase"], "arms": study["arms"], "complete_pairs": len(pairs), "bands": stats})
        print(study["phase"], study["arms"], len(pairs), stats["multiple"]["normalized_delta"], flush=True)
    return {"test_sha256": split["sha256"]["test"], "supported_reference_rows": sum(target is not None for target in targets),
            "scope": "Fixed original point names, auxiliary names normalized, and supported predicate argument symmetries.",
            "comparisons": sorted(output, key=lambda row: (row["phase"], row["arms"]))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    args = parser.parse_args()
    write_json(args.output, audit(args.evidence, args.split))
