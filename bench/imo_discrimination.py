"""Describe IMO item marks against the same contestant's other-day marks."""

import argparse
from collections import Counter
import json
from math import sqrt
from pathlib import Path
from statistics import median

from bench.imo_order_audit import fetch
from bench.imo_position_bands import BANDS, DAYS
from bench.latvia.scan import write_json


def correlation_moments(values):
    size = len(values)
    x = sum(mark for mark, _ in values)
    y = sum(other for _, other in values)
    xx = sum(mark * mark for mark, _ in values)
    yy = sum(other * other for _, other in values)
    xy = sum(mark * other for mark, other in values)
    denominator = sqrt((size * xx - x * x) * (size * yy - y * y))
    if denominator == 0:
        raise ValueError("An item or its comparison total has no variation.")
    return (size * xy - x * y) / denominator, {
        "contestants": size, "item_sum": x, "other_day_sum": y,
        "item_sum_of_squares": xx, "other_day_sum_of_squares": yy, "cross_product_sum": xy,
    }


def doubled_midranks(marks):
    """Use integer ranks even when a score group has a half-integral average rank."""
    counts = Counter(marks)
    ranks, below = {}, 0
    for mark, frequency in sorted(counts.items()):
        ranks[mark] = 2 * below + frequency + 1
        below += frequency
    return [ranks[mark] for mark in marks]


def item_marks(people, day, problem):
    values = [(row[problem], sum(row[i] for i in DAYS[1 - day])) for row in people]
    correlation, moments = correlation_moments(values)
    marks, comparison = zip(*values, strict=True)
    rank_correlation, rank_moments = correlation_moments(list(zip(
        doubled_midranks(marks), doubled_midranks(comparison), strict=True)))
    groups = []
    for lower, upper in BANDS:
        band_marks = [mark for mark, other in values if lower <= other <= upper]
        if band_marks:
            groups.append({"other_day_marks": [lower, upper], "contestants": len(band_marks),
                           "points_awarded": sum(band_marks), "any_credit": sum(mark > 0 for mark in band_marks),
                           "full_credit": sum(mark == 7 for mark in band_marks)})
    return {"problem": problem + 1, "day": day + 1, "position": DAYS[day].index(problem) + 1,
            "mean_mark": round(sum(marks) / len(marks), 6),
            "difficulty_percent": round(100 * (1 - sum(marks) / (7 * len(marks))), 6),
            "other_day_correlation": correlation, "moments": moments,
            "other_day_rank_correlation": rank_correlation, "doubled_midrank_moments": rank_moments,
            "other_day_bands": groups}


def summarize_positions(editions, field):
    correlations, strongest = {position: [] for position in range(1, 4)}, Counter()
    for edition in editions:
        for day in range(1, 3):
            batch = [row for row in edition["items"] if row["day"] == day]
            high = max(row[field] for row in batch)
            winners = [row["position"] for row in batch if row[field] == high]
            strongest[winners[0] if len(winners) == 1 else "tie"] += 1
            for row in batch:
                correlations[row["position"]].append(row[field])
    summary = {position: {"items": len(values), "median": round(median(values), 6),
                          "range": [round(min(values), 6), round(max(values), 6)],
                          "highest_in_day": strongest[position]}
               for position, values in correlations.items()}
    return summary, strongest["tie"]


def audit(priors):
    inputs = sorted((edition for report in priors for edition in report["editions"]), key=lambda row: row["year"])
    if [row["year"] for row in inputs] != list(range(2020, 2027)):
        raise ValueError("Expected the seven reconciled IMO results from 2020 through 2026.")
    editions = []
    for source in inputs:
        year = source["year"]
        url, digest, (people, _) = fetch(year, "individual")
        histograms = [[column.count(mark) for mark in range(8)] for column in zip(*people, strict=True)]
        if histograms != source["score_histograms"] or len(people) != source["participants"]:
            raise ValueError(f"IMO {year}: the scores differ from the reconciled archive.")
        items = [item_marks(people, day, problem) for day, problems in enumerate(DAYS) for problem in problems]
        editions.append({"year": year, "participants": len(people), "individual_url": url, "individual_sha256": digest,
                         "team_reconciliation_sha256": source["team_sha256"], "items": items})
        print(year, len(people), flush=True)
    primary, ties = summarize_positions(editions, "other_day_correlation")
    ranks, rank_ties = summarize_positions(editions, "other_day_rank_correlation")
    for edition in editions:
        for row in edition["items"]:
            for field in ("other_day_correlation", "other_day_rank_correlation"):
                row[field] = round(row[field], 6)
    return {"edition_count": len(editions), "contestant_rows": sum(row["participants"] for row in editions),
            "day_count": len(editions) * len(DAYS), "scope": "All scored items, across topics, in each edition.",
            "statistic": "Pearson correlation of awarded item marks with the three-item total on the other day.",
            "position_summary": primary, "tied_for_highest_in_day": ties,
            "rank_statistic": "Spearman correlation using average ranks within tied score groups.",
            "rank_position_summary": ranks, "rank_tied_for_highest_in_day": rank_ties, "editions": editions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("prior_reports", nargs=2, type=Path)
    args = parser.parse_args()
    write_json(args.output, audit([json.loads(path.read_bytes()) for path in args.prior_reports]))


if __name__ == "__main__":
    main()
