"""Calculate exact expected coverage for random subsets of the completed Small pairs."""
import csv
import gzip
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = ((ROOT.parent / "dec25", "later-paired-results.json", "paired-outcomes.csv.gz"),
           (ROOT, "overnight-pairs.json", "overnight-outcomes.csv.gz"))


def small_rows():
    rows, seen = {}, set()
    for folder, report, outcomes in SOURCES:
        data = json.loads((folder / report).read_text())
        study = next(c for c in data["comparisons"] if c["arms"] == ["small-m8-k6", "small-m8-k10"])
        seeds = set(study["predictions"])
        if seen & seeds or len(seeds) != study["pairs"]:
            raise ValueError("Repeated or incomplete seed set")
        seen.update(seeds)
        with gzip.open(folder / outcomes, "rt", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader)
            columns = [header.index(seed) for seed in sorted(seeds)]
            for index, row in enumerate(reader):
                if int(row[0]) != index:
                    raise ValueError("Unexpected row order")
                key = tuple(row[:4])
                if row[2] != "1":
                    rows.setdefault(key, []).extend(int(row[col]) for col in columns)
    if len(rows) != 504 or any(len(row) != len(seen) or not set(row) <= {0, 1, 2, 3} for row in rows.values()):
        raise ValueError("Unmatched test rows or invalid outcome codes")
    return rows, len(seen)


def summarize(rows, n):
    hits = [(sum(v & 1 for v in row), sum(v >> 1 for v in row)) for row in rows]
    sizes = [k for k in (1, 2, 4, 8, 16, 32, 64, 128) if k < n] + [n]
    expected = {}
    for k in sizes:
        total = comb(n, k)
        expected[k] = [round(sum(total - comb(n - hit, k) for hit in counts) / total, 6)
                       for counts in zip(*hits)]
    return {
        "rows": len(rows),
        "neither": sum(not a and not b for a, b in hits),
        "short_only": sum(bool(a) and not b for a, b in hits),
        "long_only": sum(not a and bool(b) for a, b in hits),
        "both": sum(bool(a) and bool(b) for a, b in hits),
        "expected_distinct_matches": expected,
    }


def audit():
    rows, n = small_rows()
    return {
        "seed_pairs": n, "updates": [6000, 10000],
        "multi_point": summarize(list(rows.values()), n),
        "zero_band": summarize([row for key, row in rows.items() if key[3] == "0"], n),
        "other_bands": summarize([row for key, row in rows.items() if key[3] != "0"], n),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
