"""Audit the fixed IMO score baselines on a subset selected by problem type."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from bench.imo_score_prediction import KEYS, cells_from_report, predict

# Static plane figures. The expanded selection adds line covering and a triangle game.
FIGURES = {2020: [1], 2021: [3, 4], 2022: [4], 2023: [2, 6], 2024: [4], 2025: [2], 2026: [2]}
EXPANDED = {**FIGURES, 2025: [1, 2], 2026: [2, 4]}
PREDICTORS = ("position", "position_and_band")


def evaluate(identified, selection, *, earlier_only):
    folds = []
    for year, problems in sorted(selection.items()):
        if earlier_only and year < 2023:
            continue
        training = [cell for _, cell in identified if cell.year < year or (not earlier_only and cell.year > year)]
        targets = [cell for number, cell in identified if cell.year == year and number in problems]
        if len(targets) != 3 * len(problems):
            raise ValueError(f"{year}: missing evaluation cells")
        folds.append({
            "year": year, "target_problems": problems, "target_cells": len(targets),
            "training_editions": sorted({cell.year for cell in training}),
            "errors": {name: predict(training, targets, KEYS[name]) for name in PREDICTORS},
        })
    summary = {
        name: {metric: round(mean(row["errors"][name][metric] for row in folds), 6)
               for metric in ("contestant_weighted_mae", "equal_cell_mae")}
        for name in PREDICTORS
    }
    return {"folds": folds, "summary": summary}


def audit(raw):
    source = json.loads(raw)
    if {year["year"] for year in source["editions"]} != FIGURES.keys():
        raise ValueError("This audit requires all seven editions from 2020 through 2026")
    numbers = [item["problem"] for edition in source["editions"] for item in edition["items"]
               for _ in item["other_day_bands"]]
    identified = list(zip(numbers, cells_from_report(source), strict=True))
    return {
        "source_sha256": sha256(raw).hexdigest(),
        "selection": {"static_figures": FIGURES, "expanded": EXPANDED},
        "training_scope": "All topics in the other editions, or all earlier editions for the chronological check.",
        "target": "Mean mark out of seven conditional on the other-day score band.",
        "results": {
            name: {"leave_one_year_out": evaluate(identified, selected, earlier_only=False),
                   "earlier_years_only": evaluate(identified, selected, earlier_only=True)}
            for name, selected in (("static_figures", FIGURES), ("expanded", EXPANDED))
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(args.source.read_bytes()), indent=2) + "\n")


if __name__ == "__main__":
    main()
