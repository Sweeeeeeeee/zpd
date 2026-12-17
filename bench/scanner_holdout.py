"""Reproduce the two prospective scanner cohorts from statement files and metadata."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

from bench.dataset import read_problems
from bench.latvia.sort_geometry import ROOT, TRANSLATED, problems, statement
from bench.latvia.working_set import glued, norm


MANIFEST = ROOT / "results/scanner-evaluation/cohorts.json"
DATASETS = ROOT / "third_party/Newclid/newclid/problems_datasets"
SEED = "zpd-scanner-holdout-2026-12-02-v1"
NEWCLID = "ac6550732a950564cf7614d605b5bf1eadd29701"
QUOTAS = {"national": 8, "open": 4, "regional": 4, "school": 4}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def rows(path):
    with (TRANSLATED / path).open(newline="") as stream:
        return list(csv.DictReader(stream))


def latvian():
    paths = dict(problems())
    sorting = {r["id"]: r for r in rows("sorting/sorting.csv")}
    hints = {r["id"]: r for r in rows("sorting/prefilter.csv")}
    development = {r["id"] for r in rows("working_set.csv") + rows("sorting/check_sample.csv")}
    development.update(p for r in rows("working_set.csv") for p in r["also_appears_as"].split(" | ") if p)
    # Union the historical near-duplicate clusters and exact normalized wording.
    parent = {p: p for p in paths}

    def root(p):
        while p != parent[p]:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    def join(a, b):
        parent[root(b)] = root(a)

    for row in rows("duplicates.csv"):
        ids = row["ids"].split(" | ")
        for p in ids[1:]:
            join(ids[0], p)
    seen = {}
    texts = {p: statement(path) for p, path in paths.items()}
    for p, text in texts.items():
        key = norm(text)
        if key in seen:
            join(seen[key], p)
        seen[key] = p
    groups = {}
    for p in sorted(paths):
        groups.setdefault(root(p), []).append(p)

    pools = {comp: [] for comp in QUOTAS}
    for ids in groups.values():
        if development.intersection(ids):
            continue
        eligible = [p for p in ids if p in sorting and p in hints and
                    sorting[p]["category"] == "prove" and sorting[p]["confidence"] == "high" and
                    sorting[p]["figure"] == "no" and hints[p]["figure_hint"] == "0" and
                    sorting[p]["needs_review"] == "[]" and not glued(texts[p]) and
                    "[formula]" not in texts[p].lower() and p.split("/")[1] in QUOTAS]
        if eligible:
            p = min(eligible)
            pools[p.split("/")[1]].append({"id": p, "aliases": [i for i in ids if i != p],
                                           "statement_sha256": digest(texts[p])})
    chosen = []
    for comp, count in QUOTAS.items():
        pool = sorted(pools[comp], key=lambda row: digest(SEED + "/" + row["id"]))
        if len(pool) < count:
            raise ValueError(f"{comp} has only {len(pool)} eligible groups for {count} places")
        chosen.extend(pool[:count])
    return chosen


def signature(problem):
    """Canonicalize whitespace and point names in declaration order, preserving predicates."""
    setup, sep, goal = problem.lower().partition("?")
    if not sep:
        return None
    aliases = {}
    canonical = []
    for clause in setup.split(";"):
        left, eq, right = clause.partition("=")
        if not eq:
            return None
        names = left.split()
        for name in names:
            aliases.setdefault(name, f"p{len(aliases)}")
        calls = []
        for call in right.split(","):
            op, *args = call.split()
            calls.append([op, *(aliases.get(a, a) for a in args)])
        canonical.append([[aliases[n] for n in names], calls])
    goals = []
    for part in goal.split(";"):
        tokens = part.split()
        if tokens:
            goals.append([tokens[0], *(aliases.get(a, a) for a in tokens[1:])])
    return digest(json.dumps([canonical, goals], separators=(",", ":")))


def international():
    usamo = DATASETS / "usamo.txt"
    ids, used = set(), set()
    # Other bundled Newclid sets include the project's JGEX, IMO and example suites.
    for path in sorted(DATASETS.glob("*.txt")):
        if path != usamo:
            problems_by_id = read_problems(path)
            ids.update(problems_by_id)
            used.update(signature(p) for p in problems_by_id.values())
    data = read_problems(usamo)
    groups = {}
    for name, construction in data.items():
        key = signature(construction)
        groups.setdefault(key, []).append(name)
    selected = []
    for key, names in groups.items():
        names.sort()
        if key in used or ids.intersection(names):
            continue
        name = names[0]
        if not re.fullmatch(r"[a-zA-Z0-9_ ,=?;/\s-]+", data[name]) or data[name].count("?") != 1:
            continue
        selected.append({"id": name, "aliases": names[1:], "construction_sha256": digest(data[name]),
                         "renaming_invariant_sha256": key})
    if not selected:
        raise ValueError("No eligible USAMO problems")
    return sorted(selected, key=lambda row: row["id"])


def manifest():
    repo = DATASETS.parents[1]
    revision = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    if revision != NEWCLID or subprocess.run(
            ["git", "-C", repo, "diff", "--quiet", "HEAD", "--", "newclid/problems_datasets"]).returncode:
        raise ValueError(f"The evaluation requires the dataset files from Newclid {NEWCLID}.")
    return {"version": 1, "selection_seed": SEED, "latvian": latvian(), "usamo": international(),
            "newclid_revision": NEWCLID,
            "usamo_source_sha256": hashlib.sha256((DATASETS / "usamo.txt").read_bytes()).hexdigest()}


def check_segment_divisions(construction, divisions):
    """Check that the two given distances place each point on the correct side."""
    clauses = dict(part.split(" = ") for part in construction.split("; "))
    for spec in divisions:
        point, start, end = spec["point"], spec["from"], spec["to"]
        distances = {}
        for expression in clauses[point].split(", "):
            op, a, b, center, output, ratio = expression.split()
            if (op != "rconst" or {a, b} != {start, end} or output != point or
                    center not in (start, end) or center in distances or Fraction(ratio) <= 0):
                raise ValueError(f"{point}: expected one positive distance from each endpoint.")
            distances[center] = 1 / Fraction(ratio)
        if set(distances) != {start, end}:
            raise ValueError(f"{point}: two endpoint distances are required.")
        # Set the endpoints at (0,0) and (1,0). Subtracting the two
        # squared-distance equations fixes x even if it is outside [0,1].
        x = (1 + distances[start] ** 2 - distances[end] ** 2) / 2
        y_squared = distances[start] ** 2 - x ** 2
        if y_squared != 0 or x != Fraction(spec["parameter"]):
            raise ValueError(f"{point}: the input does not force the source's signed segment division.")


def check_placement_conditions(ident, problem, checks):
    from inspect import signature as call_signature
    from bench.scanner_placements import PREDICATES

    names = {p for clause in problem.partition(" ? ")[0].split("; ")
             for p in clause.partition(" = ")[0].split()}
    for expression, label in checks:
        op, *args = expression.split()
        if op not in PREDICATES or not set(args) <= names or not label.strip():
            raise ValueError(f"{ident}: invalid placement condition {expression}.")
        try:
            call_signature(PREDICATES[op]).bind(*args)
        except TypeError as error:
            raise ValueError(f"{ident}: invalid placement arguments for {expression}.") from error


def check_prepared_inputs(data):
    """Check statement identity and draft syntax without drawing or proof search."""
    from bench.scanner_solver import validate_problem

    review = json.loads((MANIFEST.parent / "ievadu-parbaude.json").read_text())
    if review["cohort_sha256"] != hashlib.sha256(MANIFEST.read_bytes()).hexdigest():
        raise ValueError("The preparation record belongs to a different cohort.")
    for key, hash_key in (("latvian", "statement_sha256"), ("usamo", "construction_sha256")):
        expected = [(row["id"], row[hash_key]) for row in data[key]]
        actual = [(row["id"], row[hash_key]) for row in review[key]]
        if actual != expected:
            raise ValueError(f"{key}: the ordered IDs or input digests do not match.")

    drafts = goals = 0
    for row in review["latvian"]:
        source = row["source"]
        if not (source["url"].startswith("https://www.nms.lu.lv/") and source["page"] >= 1
                and re.fullmatch(r"[a-f0-9]{64}", source["sha256"])):
            raise ValueError(f"{row['id']}: incomplete source reference.")
        if "construction_draft" in row:
            domain_review = row.get("source_domain_review")
            reviewed_input = json.dumps([row["construction_draft"], row.get("goal_drafts")],
                                        ensure_ascii=False, separators=(",", ":"))
            if domain_review and digest(reviewed_input) != domain_review["draft_sha256"]:
                raise ValueError(f"{row['id']}: source-domain review refers to an earlier draft.")
            if domain_review and domain_review.get("segment_divisions"):
                check_segment_divisions(row["construction_draft"], domain_review["segment_divisions"])
            if not row.get("goal_drafts"):
                raise ValueError(f"{row['id']}: missing draft goal.")
            for goal in row["goal_drafts"]:
                problem = validate_problem(row["construction_draft"] + " ? " + goal)
                check_placement_conditions(row["id"], problem, (domain_review or {}).get("checks", []))
                goals += 1
            drafts += 1

    source_problems = read_problems(DATASETS / "usamo.txt")
    accepted = usamo_drafts = 0
    for row in review["usamo"]:
        if "revised_draft" in row:
            problem = validate_problem(row["revised_draft"])
            placement = row["placement_review"]
            if digest(problem) != placement["draft_sha256"]:
                raise ValueError(f"{row['id']}: placement review belongs to an earlier draft.")
            check_placement_conditions(row["id"], problem, placement["checks"])
            usamo_drafts += 1
        problem = source_problems[row["id"]]
        marked = "|" in problem.partition("?")[0]
        if marked != row["reference_separator_present"]:
            raise ValueError(f"{row['id']}: reference separator differs.")
        try:
            validate_problem(problem)
        except ValueError:
            syntax_accepted = False
        else:
            syntax_accepted = True
            accepted += 1
        if syntax_accepted != row["syntax_accepted"]:
            raise ValueError(f"{row['id']}: syntax acceptance differs from the review.")
    print(f"Latvian construction drafts: {drafts}, one-goal syntax checks: {goals}. "
          f"USAMO original inputs accepted: {accepted}/{len(review['usamo'])}, revised drafts: {usamo_drafts}.")
    return review


def draft_targets(review):
    """Keep goal order within each source group and group order within each cohort."""
    cohorts = {}
    for key in ("latvian", "usamo"):
        groups = {}
        for row in review[key]:
            ident = row["id"]
            if key == "latvian":
                parts = [row["construction_draft"] + " ? " + goal for goal in row.get("goal_drafts", [])]
            else:
                parts = [row["revised_draft"]] if "revised_draft" in row else []
            ids = [ident] if len(parts) == 1 else [f"{ident}-goal{i}" for i in range(1, len(parts) + 1)]
            groups[ident] = dict(zip(ids, parts, strict=True))
        cohorts[key] = groups
    return cohorts


def target_digest(targets):
    return digest(json.dumps(list(targets.items()), ensure_ascii=False, separators=(",", ":")))


def decision_template(cohorts):
    return {key: {ident: {"decision": "pending", "reason": "",
                         "draft_sha256": target_digest(targets) if targets else None}
                  for ident, targets in groups.items()} for key, groups in cohorts.items()}


def write_cohorts(cohorts, directory):
    hashes = {}
    for key, groups in cohorts.items():
        group_map = {ident: list(targets) for ident, targets in groups.items()}
        text = "".join(f"{name}\n{draft}\n" for targets in groups.values() for name, draft in targets.items())
        group_text = json.dumps(group_map, ensure_ascii=False, indent=2) + "\n"
        files = {f"{key}-inputs.txt": text, f"{key}-groups.json": group_text}
        for name, content in files.items():
            (directory / name).write_bytes(content.encode("utf-8"))
            hashes[name] = digest(content)
    return hashes


def export_drafts(review, directory):
    """Write syntax-checked drafts for preflight, alongside an unfilled review file."""
    cohorts = draft_targets(review)
    directory.mkdir()
    write_cohorts(cohorts, directory)
    combined = b"".join((directory / f"{key}-inputs.txt").read_bytes() for key in cohorts)
    (directory / "draft-inputs.txt").write_bytes(combined)
    (directory / "review-decisions.json").write_text(
        json.dumps(decision_template(cohorts), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {sum(len(targets) for groups in cohorts.values() for targets in groups.values())} "
          f"draft goals to {directory}.")


def export_reviewed(review, decisions, directory):
    """Bind every inclusion and exclusion to the frozen group and exact revised input."""
    cohorts = draft_targets(review)
    if not isinstance(decisions, dict) or set(decisions) != set(cohorts):
        raise ValueError("Provide decisions for the Latvian and USAMO cohorts.")
    for key, groups in cohorts.items():
        rows = decisions[key]
        if not isinstance(rows, dict) or set(rows) != set(groups):
            raise ValueError(f"{key}: record a decision for every frozen group.")
        for ident, targets in groups.items():
            row = rows[ident]
            if not isinstance(row, dict) or row.get("decision") not in ("include", "exclude"):
                raise ValueError(f"{ident}: mark the group include or exclude.")
            if not isinstance(row.get("reason"), str) or not row["reason"].strip():
                raise ValueError(f"{ident}: record the source-review or exclusion reason.")
            if row["decision"] == "exclude":
                groups[ident] = {}
            elif not targets or row.get("draft_sha256") != target_digest(targets):
                raise ValueError(f"{ident}: the accepted input hash does not match the current draft.")
    directory.mkdir()
    files = write_cohorts(cohorts, directory)
    plan = {"kind": "reviewed scanner inputs", "cohort_sha256": review["cohort_sha256"],
            "review_sha256": digest(json.dumps(review, ensure_ascii=False, separators=(",", ":"))),
            "files_sha256": files, "decisions": decisions}
    (directory / "reviewed-inputs.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported the reviewed plan to {directory}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true", help="Create the manifest once, refusing to overwrite it")
    parser.add_argument("--check-inputs", action="store_true",
                        help="Check source identities and draft syntax without running the solver")
    parser.add_argument("--export-drafts", type=Path, metavar="NEW_DIRECTORY",
                        help="Export syntax-checked drafts and group maps for an engineering preview")
    parser.add_argument("--export-reviewed", nargs=2, type=Path, metavar=("DECISIONS_JSON", "NEW_DIRECTORY"),
                        help="Export a reviewed plan from explicit, checksum-bound source decisions")
    args = parser.parse_args()
    data = manifest()
    if args.freeze:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        with MANIFEST.open("x") as output:
            output.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    elif json.loads(MANIFEST.read_text()) != data:
        raise SystemExit("The current inputs differ from the frozen cohorts.")
    if args.check_inputs or args.export_drafts or args.export_reviewed:
        review = check_prepared_inputs(data)
        if args.export_drafts:
            export_drafts(review, args.export_drafts)
        if args.export_reviewed:
            path, directory = args.export_reviewed
            try:
                decisions = json.loads(path.read_text(encoding="utf-8"))
                export_reviewed(review, decisions, directory)
            except (OSError, ValueError) as error:
                parser.exit(1, f"{error}\n")
    print(f"{len(data['latvian'])} Latvian groups, {len(data['usamo'])} USAMO groups; "
          f"manifest SHA-256 {hashlib.sha256(MANIFEST.read_bytes()).hexdigest()}")
