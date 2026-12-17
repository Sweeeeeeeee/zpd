"""Recheck the IMO position baseline by the contestant's score on the other day."""

import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from bench.imo_order_audit import fetch


DAYS = ((0, 1, 2), (3, 4, 5))
BANDS = ((0, 7), (8, 14), (15, 21))
MIN_GROUP = 20


def condition(people):
    results = []
    for day, problems in enumerate(DAYS):
        bands = {(lo, hi): [] for lo, hi in BANDS}
        for row in people:
            opposite_score = sum(row[i] for i in DAYS[1 - day])
            band = next((lo, hi) for lo, hi in BANDS if lo <= opposite_score <= hi)
            bands[band].append(row)
        for (lo, hi), group in bands.items():
            pairs = []
            for a, b in combinations(problems, 2):
                counts = Counter(row[a] - row[b] for row in group)
                gap = sum(difference * count for difference, count in counts.items())
                pairs.append({
                    "earlier": a + 1, "later": b + 1, "points_above_later": gap,
                    "mean_mark_gap": round(gap / len(group), 6) if group else None,
                    "paired_counts": {
                        "earlier_higher": sum(n for delta, n in counts.items() if delta > 0),
                        "tied": counts[0], "later_higher": sum(n for delta, n in counts.items() if delta < 0),
                    },
                })
            results.append({"day": day + 1, "other_day_marks": [lo, hi], "contestants": len(group), "pairs": pairs})
        if sum(item["contestants"] for item in results if item["day"] == day + 1) != len(people):
            raise ValueError(f"Day {day + 1} bands failed to partition the edition")
    return results


def audit(prior_reports):
    editions = [edition for report in prior_reports for edition in report["editions"]]
    if sorted(row["year"] for row in editions) != list(range(2020, 2027)):
        raise ValueError("Expected the reconciled IMO results for 2020 through 2026")
    outcomes = Counter()
    reversals = []
    reports = []
    for prior in editions:
        year = prior["year"]
        url, digest, (people, _) = fetch(year, "individual")
        observed = [[column.count(mark) for mark in range(8)] for column in zip(*people, strict=True)]
        if observed != prior["score_histograms"] or len(people) != prior["participants"]:
            raise ValueError(f"IMO {year}: histograms disagree with the reconciled archive")
        groups = condition(people)
        for group in groups:
            if group["contestants"] < MIN_GROUP:
                outcomes["below_minimum"] += len(group["pairs"])
                continue
            for pair in group["pairs"]:
                gap = pair["points_above_later"]
                outcomes["higher" if gap > 0 else "lower" if gap < 0 else "tied"] += 1
                if gap < 0:
                    reversals.append({"year": year, "other_day_marks": group["other_day_marks"],
                                      "contestants": group["contestants"], **pair})
        reports.append({"year": year, "individual_url": url, "individual_sha256": digest,
                        "participants": len(people), "groups": groups})
    return {"minimum_group_size": MIN_GROUP, "eligible_mean_orders": dict(outcomes),
            "reversals": reversals, "editions": reports}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("prior_reports", nargs=2, type=Path)
    args = parser.parse_args()
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in args.prior_reports]
    args.output.write_text(json.dumps(audit(reports), indent=2) + "\n", encoding="utf-8")
