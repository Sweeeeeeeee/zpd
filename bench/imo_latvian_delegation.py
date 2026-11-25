"""Match Latvia's official IMO scores to the six archived deduction pairs."""
import argparse
import json
from collections import Counter
from pathlib import Path

from bench.imo_student_scores import compare

FOLDER = Path(__file__).resolve().parents[1] / "results/local-cpu/imo"
ARCHIVE = FOLDER / "latvian-delegation/official-scores.json"
SIGNS = ("first_higher", "tied", "second_higher")


def paired_counts(rows, first, second):
    counts = Counter()
    for row in rows:
        difference = row[second] - row[first]
        label = "second_higher" if difference > 0 else "first_higher" if difference < 0 else "tied"
        counts[label] += 1
    return {label: counts[label] for label in SIGNS}


def compare_delegation(official, benchmark):
    editions = {edition["year"]: edition for edition in official["editions"]}
    if official["country_code"] != "LVA" or len(editions) != len(official["editions"]):
        raise ValueError("Expected distinct editions for Latvia")
    if editions.keys() != {edition["year"] for edition in benchmark["editions"]}:
        raise ValueError("Latvian results differ from the benchmark's paired editions")
    result = []
    discordant_means = Counter()
    discordant_rows = Counter()
    for benchmark_edition in benchmark["editions"]:
        year = benchmark_edition["year"]
        record = editions[year]
        n = record["contestants"]
        totals = record["item_totals"]
        items = benchmark_edition["items"]
        pair = record["pair"]
        if (type(n) is not int or n <= 0 or len(totals) != 6 or sum(totals) != record["team_score_sum"]
                or any(type(total) is not int or not 0 <= total <= 7 * n for total in totals)
                or len(items) != 2 or pair["problem_numbers"] != [item["number"] for item in items]):
            raise ValueError(f"Invalid cohort, item totals or problem IDs in {year}")
        first, second = pair["problem_numbers"]
        first_higher, tied, second_higher = (pair[label] for label in SIGNS)
        difference = totals[second - 1] - totals[first - 1]
        if (any(type(count) is not int or count < 0 for count in (first_higher, tied, second_higher))
                or first_higher + tied + second_higher != n
                or not -7 * first_higher + second_higher <= difference <= -first_higher + 7 * second_higher):
            raise ValueError(f"Invalid paired counts in {year}")
        info = []
        for item in items:
            number = item["number"]
            item_total = totals[number - 1]
            info.append({"number": number, "total": item_total, "mean": item_total / n,
                         "outcome": item["outcome"], "formalization_ids": item["ids"]})
        result.append({"year": year, "contestants": n, "items": info,
                       "second_minus_first_mean": difference / n,
                       **{label: pair[label] for label in SIGNS},
                       "individual_results": record["individual_results"],
                       "delegation_results": record["delegation_results"]})
        if {item["outcome"] for item in info} == {"proved", "exhausted"}:
            proved, exhausted = (info if info[0]["outcome"] == "proved" else reversed(info))
            advantage = proved["total"] - exhausted["total"]
            label = "proved_higher" if advantage > 0 else "proved_lower" if advantage < 0 else "tied"
            discordant_means[label] += 1
            discordant_rows["proved_higher"] += first_higher if proved["number"] == first else second_higher
            discordant_rows["proved_lower"] += second_higher if proved["number"] == first else first_higher
            discordant_rows["tied"] += tied
    return {"country_code": official["country_code"], "team_results": official["team_results"],
            "contestant_editions": sum(edition["contestants"] for edition in result),
            "discordant_edition_means": dict(discordant_means),
            "discordant_contestant_editions": dict(discordant_rows), "editions": result}


def verify_table(record, path):
    """Check whitespace-separated official numeric columns ordered total, P1 through P6."""
    rows = [list(map(int, line.split())) for line in path.read_text().splitlines() if line.strip()]
    if len(rows) != record["contestants"] or any(
            len(row) != 7 or row[0] != sum(row[1:]) or any(not 0 <= score <= 7 for score in row[1:])
            for row in rows):
        raise ValueError("The excerpt must contain each Latvian contestant row and valid per-item marks")
    if [sum(col) for col in zip(*rows)] != [record["team_score_sum"], *record["item_totals"]]:
        raise ValueError("The individual scores disagree with the official team totals")
    a, b = record["pair"]["problem_numbers"]
    if paired_counts(rows, a, b) != {label: record["pair"][label] for label in SIGNS}:
        raise ValueError("The individual scores disagree with the paired counts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-table", nargs=2, metavar=("YEAR", "SCORES_TSV"))
    args = parser.parse_args()
    official = json.loads(ARCHIVE.read_text())
    if args.check_table:
        year, filename = args.check_table
        edition = next((record for record in official["editions"] if str(record["year"]) == year), None)
        if edition is None:
            parser.error(f"year {year} is outside the six benchmark editions")
        verify_table(edition, Path(filename))
        print(f"Official Latvia aggregate and paired counts verified for IMO {year}.")
    else:
        print(json.dumps(compare_delegation(official, compare(FOLDER)), indent=2))


if __name__ == "__main__":
    main()
