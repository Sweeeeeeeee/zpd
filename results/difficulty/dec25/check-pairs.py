"""Recount the released paired outcomes with the Python standard library."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_SHA256 = "a15fa73f4395c9a90fb33969fe4ad17ae0d76f93f9b2b5abb201b8d499943fa2"
OVERNIGHT_SHA256 = "28687cb2544955adfd0d601075427000952dbadea246fdc16c7570ec182f7003"
FINAL_SHA256 = "9fc6876c3b5d700845e518f9dcae1f3b06352829e346632a0dd8d82aa1f2e646"


def read_rows(path, seeds, expected_hash):
    if sha256(gzip.decompress(path.read_bytes())).hexdigest() != expected_hash:
        raise ValueError("The outcome table differs from the published version")
    with gzip.open(path, "rt", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        if header != ["test_row", "figure", "points", "medium_hits", *seeds]:
            raise ValueError("Unexpected columns or seed order")
        for index, row in enumerate(reader):
            number, figure, points, hits, *values = row
            if (int(number) != index or int(figure) < 0 or points not in {"1", "2", "3+"}
                    or not 0 <= int(hits) <= 16 or len(values) != len(seeds)
                    or any(value not in {"0", "1", "2", "3"} for value in values)):
                raise ValueError(f"Bad outcome row {index}")
            yield int(figure), points, int(hits), bytes(map(int, values))


def band_rows(rows):
    multiple = [row for row in rows if row[1] != "1"]
    yield "all", rows
    yield "one", [row for row in rows if row[1] == "1"]
    yield "multiple", multiple
    yield "three_plus", [row for row in rows if row[1] == "3+"]
    for name, low, high in (("zero", 0, 0), ("up_to_third", 1, 5),
                            ("up_to_two_thirds", 6, 10), ("over_two_thirds", 11, 16)):
        yield f"multiple/{name}", [row for row in multiple if low <= row[2] <= high]


def recount(rows, columns):
    gains = losses = both = better = worse = 0
    for column in columns:
        outcomes = bytes(row[3][column] for row in rows)
        new, lost = outcomes.count(2), outcomes.count(1)
        gains += new
        losses += lost
        both += outcomes.count(3)
        better += new > lost
        worse += new < lost
    total = len(columns) * len(rows)
    return {
        "rows": len(rows), "figures": len({row[0] for row in rows}),
        "gains": gains, "losses": losses, "seeds_better": better, "seeds_worse": worse,
        "seeds_tied": len(columns) - better - worse,
        "left": round((losses + both) / total, 6), "right": round((gains + both) / total, 6),
        "delta": round((gains - losses) / total, 6),
    }


def check(report, outcome_path, expected_hash=CSV_SHA256, *, final=False):
    studies = report["comparisons"]
    seeds = sorted((s for study in studies for s in study["predictions"]), key=int)
    if len(set(seeds)) != len(seeds) or len(seeds) != report["complete_pairs"]:
        raise ValueError("Incorrect number of paired seeds")
    rows = list(read_rows(outcome_path, seeds, expected_hash))
    if len(rows) != 1983 or len({row[0] for row in rows}) != 1241:
        raise ValueError("Incorrect test or figure count")
    for study in studies:
        columns = [seeds.index(seed) for seed in study["predictions"]]
        if len(columns) != study["pairs"]:
            raise ValueError("Incorrect study size")
        bands = dict(band_rows(rows))
        required = {"multiple", "multiple/zero"} if final else set(bands)
        if set(study["bands"]) != required:
            raise ValueError("Missing or unexpected difficulty bands")
        for name in study["bands"]:
            selected = bands[name]
            expected = study["bands"][name]
            for field, value in recount(selected, columns).items():
                if value != expected[field]:
                    raise ValueError(f"{study['arms']} {name} {field} differs from the report")
        change = study["bands"]["multiple"]["delta"] * 100
        print(" → ".join(study["arms"]), f"({len(columns)} pairs): {change:+.2f} percentage points")
    print(f"Verified {len(rows)} test rows across {len(seeds)} pairs.")
    return set(seeds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overnight", action="store_true", help="also check the December 26 follow-up")
    parser.add_argument("--all", action="store_true", help="include both December 26 follow-ups")
    args = parser.parse_args()
    earlier = json.loads((HERE / "later-paired-results.json").read_text())
    seen = check(earlier, HERE / "paired-outcomes.csv.gz")
    folder = HERE.parent / "dec26"
    followups = []
    if args.overnight or args.all:
        followups.append(("overnight", OVERNIGHT_SHA256))
    if args.all:
        followups.append(("final", FINAL_SHA256))
    for label, digest in followups:
        report = json.loads((folder / f"{label}-pairs.json").read_text())
        if any(earlier[k] != report[k] for k in ("test_sha256", "reference_plan_sha256")):
            raise ValueError("The follow-up used a different test or reference set")
        if any(seen.intersection(row["predictions"]) for row in report["comparisons"]):
            raise ValueError("Shared seeds between studies")
        seen.update(check(report, folder / f"{label}-outcomes.csv.gz", digest, final=label == "final"))
