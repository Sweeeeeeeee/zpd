"""Reconcile official IMO team and individual scores for the position baseline."""

import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess

YEARS = range(2020, 2026)
HOST = "https://www.imo-official.org"


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.active = None
        self.row = None
        self.cell = None

    def handle_starttag(self, name, attrs):
        if name == "table":
            self.active = []
        elif self.active is not None and name == "tr":
            self.row = []
        elif self.row is not None and name in ("td", "th"):
            self.cell = []

    def handle_endtag(self, name):
        if name in ("td", "th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif name == "tr" and self.row is not None:
            if self.row:
                self.active.append(self.row)
            self.row = None
        elif name == "table" and self.active is not None:
            self.tables.append(self.active)
            self.active = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data.strip())


def parse(html, scope):
    parser = Table()
    parser.feed(html)
    prefixes = [f"P{i}" for i in range(1, 7)]
    tables = [table for table in parser.tables if table and set(prefixes) <= set(table[0])]
    if len(tables) != 1:
        raise ValueError(f"{scope}: expected one six-problem score table")
    headers, *rows = tables[0]
    columns = [headers.index(prefix) for prefix in prefixes]
    total_column = columns[0] - 1
    country = next(i for i, header in enumerate(headers) if "Country" in header)
    expected = re.search(rf"\b(\d+)\s+{('contestants' if scope == 'individual' else 'teams')}\b", html)
    if not expected or int(expected[1]) != len(rows):
        raise ValueError(f"{scope}: the announced row count disagrees with the table")
    limit = 7 if scope == "individual" else 42
    values = []
    without_country = []
    for row in rows:
        try:
            points = [int(row[i]) for i in columns]
            total = int(row[total_column])
        except (IndexError, ValueError):
            raise ValueError(f"{scope}: an official score cell was missing or malformed") from None
        if sum(points) != total or any(not 0 <= points_i <= limit for points_i in points):
            raise ValueError(f"{scope}: invalid problem points or row total")
        values.append(points)
        if not row[country]:
            without_country.append(points)
    return values, without_country


def fetch(year, scope):
    url = f"{HOST}/results/{scope}/year/{year}/"
    raw = subprocess.check_output(["curl", "--fail", "--silent", "--show-error", "--compressed",
                                   "--retry", "2", "--retry-max-time", "180", "--max-time", "60", url])
    return url, hashlib.sha256(raw).hexdigest(), parse(raw.decode(), scope)


def threshold_order(editions):
    """Check whether position agrees with every minimum-score endpoint."""
    thresholds = range(1, 8)
    orders = {threshold: Counter() for threshold in thresholds}
    reversals = []
    for edition in editions:
        for pair in edition["within_day"]:
            earlier, later = pair["earlier"], pair["later"]
            left = edition["score_histograms"][earlier - 1]
            right = edition["score_histograms"][later - 1]
            counts = {k: (sum(left[k:]), sum(right[k:])) for k in thresholds}
            for k, (a, b) in counts.items():
                orders[k]["higher" if a > b else "lower" if a < b else "tied"] += 1
            if any(a < b for a, b in counts.values()):
                reversals.append({"year": edition["year"], "earlier": earlier, "later": later,
                                  "participants": edition["participants"],
                                  "threshold_counts_earlier_later": counts})
    return {"earlier_item_order_by_minimum_score": {k: dict(v) for k, v in orders.items()},
            "pairs_with_an_earlier_item_reversal": reversals}


def gap_summary(editions):
    pairs = [(pair["points_above_later"], year["participants"])
             for year in editions for pair in year["within_day"]]
    means = [points / people for points, people in pairs]
    return {"pairs": len(pairs), "earlier_leads_by_at_least_one_mean_mark": sum(points >= people for points, people in pairs),
            "minimum_mean_mark_difference": min(means), "maximum_mean_mark_difference": max(means)}


def audit(years=YEARS):
    years = tuple(dict.fromkeys(years))
    report = []
    for year in years:
        team_url, team_hash, (teams, blank_teams) = fetch(year, "team")
        individual_url, individual_hash, (people, blank_people) = fetch(year, "individual")
        team_totals = [sum(column) for column in zip(*teams, strict=True)]
        individual_totals = [sum(column) for column in zip(*people, strict=True)]
        blank_totals = [sum(row[i] for row in blank_people) for i in range(6)]
        if blank_teams or [a + b for a, b in zip(team_totals, blank_totals, strict=True)] != individual_totals:
            raise ValueError(f"IMO {year}: team totals plus individual entries without a country do not reconcile")
        histograms = [[column.count(value) for value in range(8)] for column in zip(*people, strict=True)]
        comparisons = [{"earlier": a + 1, "later": b + 1,
                        "points_above_later": individual_totals[a] - individual_totals[b],
                        "full_marks_above_later": histograms[a][7] - histograms[b][7]}
                       for day in ((0, 1, 2), (3, 4, 5)) for a, b in combinations(day, 2)]
        report.append({"year": year, "participants": len(people), "teams": len(teams),
                       "individual_url": individual_url, "team_url": team_url, "individual_sha256": individual_hash,
                       "team_sha256": team_hash, "score_totals": individual_totals,
                       "team_score_totals": team_totals, "individual_rows_without_country": len(blank_people),
                       "score_totals_without_country": blank_totals,
                       "score_histograms": histograms, "within_day": comparisons})
    def counts(key):
        return dict(Counter("correct" if pair[key] > 0 else "reversed" if pair[key] < 0 else "equal"
                            for year in report for pair in year["within_day"]))
    selection = ("Every scored problem of each IMO edition from 2020 through 2025." if years == tuple(YEARS)
                 else "Every scored problem of the selected IMO editions: " + ", ".join(map(str, years)) + ".")
    result = {"selection": selection,
            "scope": "All math subjects; no scanner results or geometry-only claim.",
            "data_unit": "Edition-level histograms, no names or personal records retained.",
            "mean_position_order": counts("points_above_later"),
            "full_mark_position_order": counts("full_marks_above_later"),
            **threshold_order(report),
            "editions": report}
    if years != tuple(YEARS):
        result["mean_score_gaps"] = gap_summary(report)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--year", type=int, action="append", help="Audit this edition instead of the default 2020–2025 set")
    args = parser.parse_args()
    content = json.dumps(audit(args.year or YEARS), ensure_ascii=False, indent=2) + "\n"
    if args.output is None:
        print(content, end="")
    else:
        args.output.write_text(content, encoding="utf-8")
