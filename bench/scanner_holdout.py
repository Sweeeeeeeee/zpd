"""Reproduce the two prospective scanner cohorts from statement files and metadata."""

import argparse
import csv
import hashlib
import json
import re
import subprocess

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true", help="Create the manifest once, refusing to overwrite it")
    args = parser.parse_args()
    data = manifest()
    if args.freeze:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        with MANIFEST.open("x") as output:
            output.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    elif json.loads(MANIFEST.read_text()) != data:
        raise SystemExit("The current inputs differ from the frozen cohorts.")
    print(f"{len(data['latvian'])} Latvian groups, {len(data['usamo'])} USAMO groups; "
          f"manifest SHA-256 {hashlib.sha256(MANIFEST.read_bytes()).hexdigest()}")
