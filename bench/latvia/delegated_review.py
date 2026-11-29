"""Recompute the paired AI-review agreement and validate the linked study records."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from bench.latvia.human_review import load_cases
from bench.latvia.python_midpoint_control import REPO, digest, read, write
from bench.latvia.translation_status import problem_line

OUT = REPO / "results/latvia-audit/delegated-review"
CRITERIA = ("hypotheses", "constructions", "helpers", "conclusion", "nondegeneracy")
CLASSIFICATIONS = {"source_conditions_required", "faithful_on_defined_figures"}


def verify(check, message):
    if not check:
        raise ValueError(message)


def judgments(row):
    checks = {("conclusion" if k == "conclusions" else k): v for k, v in row["checks"].items()}
    verify(set(checks) == set(CRITERIA), "Missing rubric item")
    for entry in checks.values():
        verify(entry["judgment"] in {"issue", "ok", "unsure"} and entry["reason"], "Incomplete judgment")
    values = {k: v["judgment"] for k, v in checks.items()}
    expected = next(v for v in ("issue", "unsure", "ok") if v in values.values())
    verify(row["overall"] == expected, "Overall judgment inconsistent with rubric")
    return dict(values, overall=row["overall"])


def evidence():
    cases, _ = load_cases()
    sampled = {k: v for k, v in cases.items() if "audit" in v.purposes}
    files = [f"reader-{k}{suffix}.json" for k in "ab" for suffix in ("", "-sources")]
    files.extend(["dispositions.json", "source-drawings.json", "findings.json"])
    inputs = {f: digest(OUT / f) for f in files}
    reads = [read(OUT / f"reader-{k}.json") for k in "ab"]
    notes = [read(OUT / f"reader-{k}-sources.json") for k in "ab"]
    drawings = read(OUT / "source-drawings.json")
    decisions = read(OUT / "dispositions.json")
    findings = read(OUT / "findings.json")
    verify(len(cases) == 24 and len(sampled) == 6, "Unexpected review population")
    for register in [*reads, *notes, drawings["cases"], findings]:
        verify(set(register) == set(sampled), "Changed six-case cohort")
    verify(drawings["driver_sha256"] == digest(Path(__file__).with_name("delegated_drawings.py")), "Drawing driver changed")
    for path, checksum in decisions["historical_inputs"].items():
        verify(digest(REPO / path) == checksum, f"Historical input changed: {path}")
    for purpose in ("pilot", "flagged"):
        rows = {name: r[purpose] for name, r in decisions["cases"].items() if purpose in r}
        verify(set(rows) == {n for n, c in cases.items() if purpose in c.purposes}, f"Changed {purpose} membership")
        verify(dict(Counter(r["decision"] for r in rows.values())) == decisions["totals"][purpose], f"Incorrect {purpose} totals")

    paired = {}
    agreement = Counter()
    for name, case in sampled.items():
        line_hash = sha256(problem_line(case.audit_file).encode()).hexdigest()
        a, b = [judgments(r[name]) for r in reads]
        for ballot, source in zip(reads, notes):
            verify(ballot[name]["formalization_sha256"] == line_hash, f"Different frozen line: {name}")
            verify(ballot[name]["source_locator"] == source[name]["source_locator"], f"Source notes differ: {name}")
        verify(notes[0][name]["source_locator"]["url"] == notes[1][name]["source_locator"]["url"], f"Different official pages: {name}")
        d = drawings["cases"][name]
        verify(d["input_sha256"] == digest(case.audit_file), f"Drawing file changed: {name}")
        verify([r["seed"] for r in d["draws"]] == list(range(320,384)), f"Unexpected drawing seeds: {name}")
        built = [r["checks"] for r in d["draws"] if r["built"]]
        verify((len(d["draws"]),len(built),sum(all(x.values()) for x in built)) == (d["attempted"],d["built"],d["passing_all"]), f"Drawing totals: {name}")
        verify({k: sum(not x[k] for x in built) for k in built[0]} == d["failed"], f"Guard totals: {name}")
        verify(findings[name]["adjudication"] in CLASSIFICATIONS and findings[name]["reason"], f"Missing decision: {name}")
        agreement.update({k: int(a[k] == b[k]) for k in a})
        paired[name] = dict(reader_a=a["overall"], reader_b=b["overall"], differences=[k for k in CRITERIA if a[k] != b[k]],
                            adjudication=findings[name]["adjudication"], frozen_line_sha256=line_hash)
    return dict(inputs_sha256=inputs, human_judgments=0, sample_size=len(sampled), automatic_acceptances=57,
                exact_agreement=dict(agreement), adjudicated_totals=dict(Counter(v["adjudication"] for v in paired.values())),
                cases=paired)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = evidence()
    target = OUT / "adjudication.json"
    if args.write:
        write(target, result)
    else:
        verify(result == read(target), "Published adjudication differs from the evidence")
    print("Exact agreement among six cases", result["exact_agreement"])
    print("Adjudicated classifications", result["adjudicated_totals"])


if __name__ == "__main__":
    main()
