"""Compare simple predictors of IMO group means on held-out editions."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean


@dataclass(frozen=True)
class ScoreCell:
    year: int
    position: int
    band: tuple[int, int]
    people: int
    marks: int


KEYS = {
    "pooled": lambda cell: (),
    "position": lambda cell: (cell.position,),
    "other_day_band": lambda cell: (cell.band,),
    "position_and_band": lambda cell: (cell.position, cell.band),
}
BANDS = {(0, 7), (8, 14), (15, 21)}


def cells_from_report(report):
    years = set()
    for edition in report["editions"]:
        year = edition["year"]
        if year in years or [item["problem"] for item in edition["items"]] != list(range(1, 7)):
            raise ValueError(f"{year}: expected one complete six-item edition")
        years.add(year)
        for item in edition["items"]:
            position = (item["problem"] - 1) % 3 + 1
            bands = item["other_day_bands"]
            if (item["position"] != position
                    or len(bands) != len(BANDS)
                    or {tuple(band["other_day_marks"]) for band in bands} != BANDS
                    or sum(band["contestants"] for band in bands) != edition["participants"]
                    or sum(band["points_awarded"] for band in bands) != item["moments"]["item_sum"]):
                raise ValueError(f"{year}: inconsistent held-out bands for problem {item['problem']}")
            for band in bands:
                people, marks = band["contestants"], band["points_awarded"]
                if people <= 0 or not 0 <= marks <= 7 * people:
                    raise ValueError(f"{year}: marks outside the 0–7 scale")
                yield ScoreCell(year, position, tuple(band["other_day_marks"]), people, marks)


def predict(training, held_out, key):
    mark_totals, people_totals = defaultdict(int), defaultdict(int)
    for cell in training:
        group = key(cell)
        mark_totals[group] += cell.marks
        people_totals[group] += cell.people
    errors = [abs(mark_totals[key(cell)] / people_totals[key(cell)] - cell.marks / cell.people) for cell in held_out]
    weighted = sum(error * cell.people for error, cell in zip(errors, held_out, strict=True))
    return {
        "contestant_weighted_mae": round(weighted / sum(cell.people for cell in held_out), 6),
        "equal_cell_mae": round(mean(errors), 6),
    }


def audit(data):
    cells = list(cells_from_report(json.loads(data)))
    years = sorted({cell.year for cell in cells})
    if len(years) < 2:
        raise ValueError("At least two editions are required for an edition holdout.")
    folds = []
    for year in years:
        training = [cell for cell in cells if cell.year != year]
        held_out = [cell for cell in cells if cell.year == year]
        folds.append({
            "year": year,
            "held_out_cells": len(held_out),
            "contestant_item_records": sum(cell.people for cell in held_out),
            "predictors": {name: predict(training, held_out, key) for name, key in KEYS.items()},
        })
    summary = {
        name: {metric: round(mean(row["predictors"][name][metric] for row in folds), 6)
               for metric in ("contestant_weighted_mae", "equal_cell_mae")}
        for name in KEYS
    }
    return {
        "source_sha256": sha256(data).hexdigest(),
        "target": "Mean mark out of seven for one problem and one other-day score band",
        "aggregation": "Equal weight for each held-out edition",
        "editions": len(years),
        "cells": len(cells),
        "summary": summary,
        "folds": folds,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.source.read_bytes())
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
