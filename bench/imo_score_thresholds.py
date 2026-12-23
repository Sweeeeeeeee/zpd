"""Summarize zero and full-score rates within other-day score bands."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


def summarize(edition_report):
    bands_by_position = defaultdict(list)
    for edition in edition_report["editions"]:
        for item in edition["items"]:
            score_bands = item["other_day_bands"]
            group_sizes = [band["contestants"] for band in score_bands]
            if sum(group_sizes) != edition["participants"]:
                raise ValueError(f"{edition['year']}: incomplete contestant bands")
            if sum(band["points_awarded"] for band in score_bands) != item["moments"]["item_sum"]:
                raise ValueError(f"{edition['year']}: item score sum does not reconcile")
            for band in score_bands:
                group = tuple(band["other_day_marks"])
                people = band["contestants"]
                if not 0 <= band["full_credit"] <= band["any_credit"] <= people:
                    raise ValueError("Invalid credit counts")
                bands_by_position[item["position"], group].append({
                    "year": edition["year"],
                    "day": item["day"],
                    "problem": item["problem"],
                    "people": people,
                    "zero": people - band["any_credit"],
                    "full": band["full_credit"],
                })
    rows = []
    for (position, group), cells in sorted(bands_by_position.items()):
        total = sum(row["people"] for row in cells)
        rates = {"zero": sum(row["zero"] for row in cells), "full": sum(row["full"] for row in cells)}
        rows.append({
            "position": position,
            "other_day_marks": list(group),
            "contest_day_cells": len(cells),
            "contestant_days": total,
            "pooled_share": {key: round(value / total, 6) for key, value in rates.items()},
            "median_contest_day_share": {
                key: round(median(row[key] / row["people"] for row in cells), 6) for key in rates
            },
            "cells": cells,
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.source.read_bytes()
    result = {
        "source_sha256": sha256(source).hexdigest(),
        "scope": "IMO 2020–2026 across mathematical topics. Bands use the other day's three-item total.",
        "summary": summarize(json.loads(source)),
    }
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
