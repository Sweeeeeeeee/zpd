"""Build working-set source and difficulty metadata from the archived evidence."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from bench.latvia.translation_status import problem_line

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = Path("problems/latvia")
TRANSLATED = ARCHIVE / "geometry_translated"
METADATA = TRANSLATED / "metadata"
OUTPUT = METADATA / "working-set.json"
ORIGINAL_SCORES = Path("results/latvia-audit/official-scores.json")
SCORE_COHORTS = ORIGINAL_SCORES.with_suffix("")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def index_rows(rows: list[dict[str, str]], key: str) -> dict[str, dict[str, str]]:
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows) or "" in indexed:
        raise ValueError(f"Duplicate or empty {key} in metadata source")
    return indexed


def statement_header(path: Path) -> dict[str, str]:
    """Read the flat front matter emitted by bench.latvia.build."""
    start, header, _ = path.read_text(encoding="utf-8").split("---", 2)
    if start:
        raise ValueError(f"Expected archive front matter in {path}")
    return {key: value.strip().strip('"')
            for key, value in (line.split(":", 1) for line in header.strip().splitlines())}


def list_field(header: dict[str, str], key: str) -> list[str]:
    value = header[key]
    if not (value.startswith("[") and value.endswith("]")):
        raise ValueError(f"Expected an archive list in {key}: {value}")
    return [entry for entry in value[1:-1].split(", ") if entry]


def official_score_evidence(root: Path) -> dict[str, dict]:
    paths = [root / ORIGINAL_SCORES, *sorted((root / SCORE_COHORTS).glob("*-grade??.json"))]
    scores = {}
    for path in paths:
        publication = json.loads(path.read_text(encoding="utf-8"))
        for case in publication.get("cases", [publication]):
            item = case["problem_number"]
            catalog_id = case["name"]
            if not 1 <= item <= len(case["item_means"]) or catalog_id in scores:
                raise ValueError(f"Invalid official score record for {catalog_id}")
            maximum = publication["max_points"]
            mean = case["item_means"][item - 1]
            if not (case["participants"] > 0 and maximum > 0 and 0 <= mean <= maximum):
                raise ValueError(f"Invalid cohort size or points for {catalog_id}")
            url = publication["source"]
            locator = {}
            if page := case.get("scores_page"):
                url = f"{url}#page={page}"
                locator["pdf_page"] = page
            if sheet := case.get("workbook_sheet"):
                locator["workbook_sheet"] = sheet
            if column := case.get("workbook_item_column"):
                locator["workbook_item_column"] = column
            scores[catalog_id] = {
                "source_url": url,
                "locator": locator,
                "participants": case["participants"],
                "mean_points": mean,
                "max_points": maximum,
                "item_position": item,
                "evidence_file": path.relative_to(root).as_posix(),
            }
    return scores


def occurrence(
    header: dict[str, str],
    catalog_row: dict[str, str],
    path: Path,
    solution: dict[str, str] | None,
    scores: dict | None,
    attribution: dict[str, str] | None = None,
) -> dict:
    catalog_id = header["id"]
    for key in ("competition", "olympiad", "year", "season", "day", "grade", "problem", "geometry", "source"):
        if catalog_row[key] != header[key]:
            raise ValueError(f"Archive index and statement disagree for {catalog_id}: {key}")
    # The archived ID counts items within each set, including the old contests
    # whose printed labels are sequential across grades or across the event.
    position = int(catalog_id.rsplit("/p", 1)[1])
    solution_urls = list_field(header, "solutions")
    originals = list_field(header, "originals")
    if attribution and (attribution["statement_url"] not in originals or int(attribution["pdf_page"]) < 1):
        raise ValueError(f"Invalid statement correction for {catalog_id}")
    solution_evidence = None
    if solution:
        solution_url = solution["document_url"]
        page = int(solution["pdf_page"]) if solution["pdf_page"] else None
        if (solution_url not in solution_urls or not solution["item_label"]
                or (solution_url.lower().endswith(".pdf") != (page is not None))
                or (page is not None and page < 1) or solution["kind"] not in {"solution", "hint"}
                or not re.fullmatch("[0-9a-f]{64}", solution["sha256"])):
            raise ValueError(f"Invalid solution evidence for {catalog_id}")
        solution_evidence = {
            "source_url": f"{solution_url}#page={page}" if page else solution_url,
            "item_label": solution["item_label"],
            "kind": solution["kind"],
            "document_sha256": solution["sha256"],
            "note": solution["note"] or None,
        }
    if scores and scores["item_position"] != position:
        raise ValueError(f"Score column and item position disagree for {catalog_id}")
    if solution:
        solution_status = "item_verified"
    elif solution_urls:
        solution_status = "document_listed"
    else:
        solution_status = "unknown"
    return {
        "catalog_id": catalog_id,
        "competition": header["competition"],
        "title": header["title"],
        "olympiad": int(header["olympiad"]) if header["olympiad"] else None,
        "year": int(header["year"]),
        "season": header["season"],
        "day": header["day"] or None,
        "difficulty_proxies": {"grade": header["grade"] or None, "item_position": position},
        "printed_label": header["problem"],
        "statement_path": path.as_posix(),
        "statement_source_url": header["source"],
        "statement_alternates": originals,
        "source_attribution": {
            "source_url": f"{attribution['statement_url']}#page={attribution['pdf_page']}",
            "reason": attribution["reason"],
        } if attribution else None,
        "topic": {
            "archive_geometry_tag": header["geometry"],
            "archive_keywords": list_field(header, "geometry_keywords"),
        },
        "official_solution": {
            "status": solution_status,
            "document_urls": solution_urls,
            "item_evidence": solution_evidence,
        },
        "official_scores": {"status": "item_verified" if scores else "unknown", "item_evidence": scores},
    }


def build_metadata(root: Path = ROOT) -> list[dict]:
    working_set = index_rows(read_csv(root / TRANSLATED / "working_set.csv"), "id")
    statuses = index_rows(read_csv(root / TRANSLATED / "status.csv"), "id")
    if working_set.keys() != statuses.keys():
        raise ValueError("Translation status IDs differ from working-set IDs")
    catalog = index_rows(read_csv(root / ARCHIVE / "index.csv"), "id")
    sorting = index_rows(read_csv(root / TRANSLATED / "sorting/sorting.csv"), "id")
    solutions = index_rows(read_csv(root / METADATA / "solution-evidence.csv"), "catalog_id")
    attributions = index_rows(read_csv(root / METADATA / "source-attributions.csv"), "study_id")
    scores = official_score_evidence(root)
    if unknown := attributions.keys() - working_set.keys():
        raise ValueError(f"Source corrections do not match a study ID: {sorted(unknown)}")
    records = []
    occurrence_ids = set()
    formalizations = {}
    for study_id, row in working_set.items():
        primary_path = Path(row["path"])
        primary = statement_header(root / primary_path)
        status = statuses[study_id]
        for key in ("competition", "season", "grade"):
            if row[key] != primary[key]:
                raise ValueError(f"Working set and original statement disagree for {study_id}: {key}")
        if row["pilot"] != status["pilot"]:
            raise ValueError(f"Pilot flags disagree for {study_id}")

        attribution = attributions.get(study_id)
        primary_id = attribution["catalog_id"] if attribution else primary["id"]
        aliases = [alias for alias in row["also_appears_as"].split(" | ") if alias]
        occurrences = []
        for catalog_id in [primary_id, *aliases]:
            if catalog_id in occurrence_ids:
                raise ValueError(f"Repeated archive occurrence: {catalog_id}")
            index = catalog[catalog_id]
            if catalog_id == primary["id"]:
                path, header = primary_path, primary
            else:
                path = ARCHIVE / index["path"]
                header = statement_header(root / path)
            if header["id"] != catalog_id:
                raise ValueError(f"Archive path disagrees with the catalog ID for {catalog_id}")
            correction = attribution if catalog_id == primary_id else None
            occurrences.append(occurrence(
                header, index, path, solutions.get(catalog_id), scores.get(catalog_id), correction,
            ))
            occurrence_ids.add(catalog_id)

        classification = sorting[study_id]
        if status["stage"] == "accepted":
            relative_id = Path(study_id).relative_to("latvia")
            formalization_path = root / TRANSLATED / relative_id.with_suffix(".txt")
            formalization = problem_line(formalization_path)
            if not formalization:
                raise ValueError(f"Missing accepted formalization for {study_id}")
            formalizations.setdefault(formalization, []).append(study_id)
        records.append({
            "study_id": study_id,
            "pilot": row["pilot"] == "yes",
            "references_figure": row["figure"] == "yes",
            "translation_stage": status["stage"],
            "sorting": {key: classification[key] for key in ("category", "confidence", "reason")},
            "working_set_statement_path": primary_path.as_posix(),
            "occurrences": occurrences,
        })
    if unknown := (solutions.keys() | scores.keys()) - occurrence_ids:
        raise ValueError(f"Evidence does not match a working-set occurrence: {sorted(unknown)}")
    same_formalization = {study_id: sorted(set(group) - {study_id})
                          for group in formalizations.values() for study_id in group}
    for record in records:
        record["same_formalization_as"] = same_formalization.get(record["study_id"])
    return records


def render_metadata(records: list[dict]) -> str:
    return json.dumps(records, ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / OUTPUT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify the existing output")
    args = parser.parse_args()
    records = build_metadata()
    rendered = render_metadata(records)
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != rendered.encode("utf-8"):
            raise SystemExit(f"Stale working-set metadata: {args.output}")
    else:
        args.output.write_text(rendered, encoding="utf-8")
    print(f"{len(records)} study cases, {sum(len(row['occurrences']) for row in records)} archive occurrences")


if __name__ == "__main__":
    main()
