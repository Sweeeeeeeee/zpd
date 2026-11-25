"""Match official Latvian item scores to the frozen scan and paired solver runs."""
import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from html import escape
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

from bench.latvia.metadata import OUTPUT as METADATA
from bench.latvia.paired_ar import records
from bench.latvia.paired_results import equivalent_inputs, outcome
from bench.latvia.retry_merges import affected
from bench.latvia.scan_plan import ROOT, sha256

LABELS = {"proved": "Proved", "errors": "Engine error", "timeouts": "Time limit", "saturated": "Exhausted"}
AUDIT = Path("results/latvia-audit")
SCAN = Path("results/latvia-domains/completed")
NATIONAL_2025 = AUDIT / "official-scores/national-2025-grade09.json"
NATIONAL_2025_PENDING = AUDIT / "official-scores/national-2025-grade12.json"


def compare(root):
    audit = root / "results/latvia-audit"
    results = root / "results/latvia-domains"
    book = json.loads((audit / "official-scores.json").read_text())
    config = "full-deduction"
    original = records(results / "full-deduction.jsonl", config)
    revised = records(results / "paired-ar/revised-full-deduction.jsonl", config)
    extra = json.loads((audit / "grade9-open-retest.json").read_text())
    if extra["config"] != config or extra["name"] in revised:
        raise ValueError("Unexpected revised run in the official score comparison")
    revised[extra["name"]] = extra
    comparisons = []
    for item in book["cases"]:
        name = item["name"]
        n = item["problem_number"]
        if not name.endswith(f"/grade09/p{n}") or len(item["item_means"]) != 5:
            raise ValueError(f"Score column or grade does not match {name}")
        mean = item["item_means"][n - 1]
        comparisons.append({
            "name": name, "label": item["label"], "participants": item["participants"],
            "mean": mean, "rank_by_mean": 1 + sum(m > mean for m in item["item_means"]),
            "full_marks_percent": item["full_marks_percent"], "unattempted_percent": item["unattempted_percent"],
            "original": outcome(original[name]), "revised": outcome(revised[name]),
            "source": f"{book['source']}#page={item['scores_page']}",
        })
    return comparisons


def render(rows):
    return "\n".join(
        f'<tr><th scope="row"><a href="{escape(r["source"])}">{escape(r["label"])}</a></th>'
        f'<td>{r["participants"]}</td><td>{r["mean"]:.2f}</td><td>{r["full_marks_percent"]}%</td>'
        f'<td>{LABELS[r["original"]]}</td><td>{LABELS[r["revised"]]}</td></tr>'
        for r in rows
    )


def workbook_item_scores(path, expected_sha256, target_grade):
    """Recompute one cohort's aggregate item scores from the 2025 workbook."""
    if sha256(path) != expected_sha256:
        raise ValueError("The official 2025 workbook differs from the archived source checksum")
    with ZipFile(path) as archive:
        strings = [
            "".join(node.text or "" for node in entry.findall(".//{*}t"))
            for entry in ET.fromstring(archive.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))

    def cells(row):
        values = {}
        for cell in row.findall("{*}c"):
            value = cell.findtext("{*}v")
            if value is None:
                continue
            column = cell.attrib["r"].removesuffix(row.attrib["r"])
            values[column] = strings[int(value)] if cell.get("t") == "s" else value
        return values

    rows = iter(sheet.findall(".//{*}sheetData/{*}row"))
    header = cells(next(rows))
    fields = dict(zip("BCEFGHIJ", ("Klase", "Kods", "1.u.", "2.u.", "3.u.", "4.u.", "5.u", "Kopā")))
    if any(header.get(column) != label for column, label in fields.items()):
        raise ValueError("Unexpected item or cohort columns in the official workbook")

    codes = set()
    grade_counts = Counter()
    bins = [Counter() for _ in range(5)]
    allowed = {str(score) for score in range(11)} | {"n"}
    target_grade = str(target_grade)
    for row in rows:
        values = cells(row)
        if not values:
            continue
        grade, code = values["B"], values["C"]
        if grade not in {"9", "10", "11", "12"} or code in codes:
            raise ValueError(f"Invalid or duplicate result in workbook row {row.attrib['r']}")
        codes.add(code)
        grade_counts[grade] += 1
        if grade == target_grade:
            marks = [values[column] for column in "EFGHI"]
            if any(mark not in allowed for mark in marks):
                raise ValueError(f"Unexpected item score in workbook row {row.attrib['r']}")
            total = sum(int(mark) for mark in marks if mark != "n")
            if total != int(values["J"]):
                raise ValueError(f"Item points disagree with workbook row {row.attrib['r']} total")
            for counter, mark in zip(bins, marks):
                counter[mark] += 1

    count = grade_counts[target_grade]
    if not count:
        raise ValueError(f"The official workbook contains no grade {target_grade} results")
    keys = [str(mark) for mark in range(11)] + ["n"]
    item_totals = [sum(int(mark) * counter[mark] for mark in keys[:-1]) for counter in bins]
    return {
        "published_rows_by_grade": dict(sorted(grade_counts.items())),
        "participants": count,
        "item_totals": item_totals,
        "item_means": [total / count for total in item_totals],
        "item_histograms": [{mark: counter[mark] for mark in keys} for counter in bins],
    }


def cohort_scope(root, study_ids):
    """Find possible within-cohort pairs by canonical contest edition and official grade."""
    metadata = json.loads((root / METADATA).read_text())
    accepted = [row for row in metadata if row["translation_stage"] == "accepted"]
    if len(accepted) != len(study_ids) or {row["study_id"] for row in accepted} != study_ids:
        raise ValueError("Metadata acceptances differ from the frozen scan")
    ordinary, selection = defaultdict(list), defaultdict(list)
    grade_cells = set()
    for row in accepted:
        for occurrence in row["occurrences"]:
            _, competition, edition, *_ = occurrence["catalog_id"].split("/")
            if competition == "tst":
                selection[edition].append({"study_id": row["study_id"], "day": occurrence["day"]})
                continue
            grade = occurrence["difficulty_proxies"]["grade"]
            grades = [int(value) for value in grade.split("-")]
            ordinary[competition, edition].append((row["study_id"], range(grades[0], grades[-1] + 1)))
            grade_cells.add((competition, edition, grade))
    # Treat overlapping grade ranges as potential pairs and collapse extra rounds
    # within an edition. This makes the ordinary-contest screen an upper bound.
    ordinary_pairs = {
        tuple(sorted((left, right)))
        for items in ordinary.values()
        for (left, left_grades), (right, right_grades) in combinations(items, 2)
        if left != right and set(left_grades).intersection(right_grades)
    }
    return {
        "ordinary_occurrences": sum(map(len, ordinary.values())),
        "ordinary_edition_grade_cells": len(grade_cells),
        "ordinary_possible_pairs": [list(pair) for pair in sorted(ordinary_pairs)],
        "selection_occurrences": sum(map(len, selection.values())),
        "selection_edition_candidates": {
            edition: sorted(entries, key=lambda row: row["study_id"])
            for edition, entries in sorted(selection.items())
            if len(entries) > 1
        },
    }


def score_audit(root, workbook=None):
    """Link item scores to all 18 original configurations and the archived merge retries."""
    book_rows = compare(root)
    latest = json.loads((root / NATIONAL_2025).read_text())
    pending = json.loads((root / NATIONAL_2025_PENDING).read_text())
    if workbook is not None:
        for item in (latest, pending):
            extracted = workbook_item_scores(workbook, item["workbook_sha256"], item["grade"])
            if any(item[key] != value for key, value in extracted.items()):
                raise ValueError(f"Stored 2025 aggregates differ for {item['name']}")
    index = latest["problem_number"] - 1
    expected_name = f"latvia/national/2024-25_75/grade{latest['grade']:02d}/p{index + 1}"
    if latest["name"] != expected_name or index not in range(5):
        raise ValueError("Score column or grade differs from the frozen 2025 item")
    mean = latest["item_means"][index]
    histogram = latest["item_histograms"][index]
    book_rows.append({
        "name": latest["name"],
        "label": latest["label"],
        "participants": latest["participants"],
        "mean": mean,
        "rank_by_mean": 1 + sum(m > mean for m in latest["item_means"]),
        "full_marks_percent": 100 * histogram["10"] / latest["participants"],
        "unattempted_percent": None,
        "n_code_rows": histogram["n"],
        "source": latest["source"],
        "statement": f"{latest['statement_source']}#page={latest['statement_page']}",
    })
    names = {row["name"] for row in book_rows}
    if len(names) != len(book_rows):
        raise ValueError("Multiple score sources provided for the same frozen item")

    folder = root / SCAN
    frozen = json.loads((folder / "original-inputs.json").read_text())
    revised = json.loads((folder / "revised-inputs.json").read_text())
    if not equivalent_inputs(frozen, revised) or frozen["solver_sources"] == revised["solver_sources"]:
        raise ValueError("The frozen and revised runs must share inputs and use distinct solver versions")
    summary = json.loads((folder / "summary.json").read_text())
    plan_path = root / "results/latvia-domain-plan.json"
    plan = json.loads(plan_path.read_text())
    configs = sorted(Path(name).stem for name in plan["configs"])
    corpus = set(frozen["problems"])
    if sha256(plan_path) != frozen["configuration_manifest_sha256"]:
        raise ValueError("The configuration manifest differs from the frozen scan")
    if (
        not names <= corpus
        or pending["name"] in corpus
        or summary["problems"] != len(corpus)
        or set(summary["configurations"]) != set(configs)
        or summary["runs"] != len(corpus) * len(configs)
    ):
        raise ValueError("Score items or run counts differ from the frozen scan")
    retries = {}
    for line in (folder / "retries.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["name"] not in names:
            continue
        key = row["name"], row["config"]
        if key in retries or row["config"] not in configs:
            raise ValueError(f"Invalid paired retry for {key}")
        retries[key] = row

    for item in book_rows:
        item["configurations"] = {}
    for config in configs:
        rows = records(folder / f"{config}.jsonl", config)
        if set(rows) != corpus:
            raise ValueError(f"Unexpected frozen problem IDs in {config}")
        for item in book_rows:
            original = rows[item["name"]]
            retest = retries.get((item["name"], config))
            if affected(original) != (retest is not None):
                raise ValueError(f"Unexpected retry coverage for {item['name']} in {config}")
            if retest is not None:
                baseline_json = json.dumps(original, indent=2, ensure_ascii=False) + "\n"
                if hashlib.sha256(baseline_json.encode()).hexdigest() != retest["baseline_record_sha256"]:
                    raise ValueError(f"Retry belongs to a different record for {item['name']} in {config}")
            item["configurations"][config] = {
                "original": "proved" if original["solved"] else original["failure_reason"],
                "merge_retry": None if retest is None else (
                    "proved" if retest["solved"] else retest["failure_reason"]
                ),
            }
            if config == "full-deduction" and "original" not in item:
                if retest is None:
                    raise ValueError(f"Missing revised full-rule deduction run for {item['name']}")
                item["original"] = outcome(original)
                item["revised"] = outcome(retest)
                item["revision_kind"] = "merge_retry"

    for item in book_rows:
        item["full_deduction"] = {
            "original": item.pop("original"),
            "revised": item.pop("revised"),
            "revision_kind": item.pop("revision_kind", "separate_retest"),
        }

    return {
        "archive": str(SCAN),
        "scan_problems": len(corpus),
        "score_matches": len(book_rows),
        "configurations_per_problem": len(configs),
        "score_source_records": [str(AUDIT / "official-scores.json"), str(NATIONAL_2025)],
        "metadata_only_source": str(NATIONAL_2025_PENDING),
        "cohort_scope": cohort_scope(root, corpus),
        "rows": book_rows,
    }


def publication_scores(root):
    """Return the verified full-rule deduction comparisons shown on the results page."""
    rows = []
    for item in score_audit(root)["rows"]:
        deduction = item["full_deduction"]
        row = {key: item[key] for key in (
            "name", "label", "participants", "mean", "rank_by_mean",
            "full_marks_percent", "unattempted_percent", "source",
        )}
        row["original"] = deduction["original"]
        row["revised"] = deduction["revised"]
        if deduction["revision_kind"] == "separate_retest":
            row["label"] = f"2015–16 · {row['label']}"
        else:
            row["full_marks_percent"] = round(row["full_marks_percent"], 1)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, help="Check the stored 2025 scores against this official workbook")
    args = parser.parse_args()
    print(json.dumps(score_audit(ROOT, args.workbook), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
