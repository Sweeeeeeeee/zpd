"""Guide a human through the Latvian translation review and preserve a separate draft."""

import argparse
import csv
import fcntl
import hashlib
import io
import json
import os
import tempfile
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.translation_status import GT, WORK, problem_line, untranslatable

SAMPLE = ROOT / "results/latvia-audit/drawings.json"
SCAN_INPUTS = ROOT / "results/latvia-domains/completed/original-inputs.json"
PACKET = GT / "pending-source-review.md"
DEFAULT_DRAFT = Path.home() / ".local/state/zpd/human-review.json"
SCHEMA = 1
EXPOSURES = ("unseen", "seen", "unsure")
CHECKS = {
    "hypotheses": "Hypotheses and scope, including acute, convex or interior conditions",
    "construction": "Named points and branch choices, including angle, ray and segment order",
    "helpers": "Extra points, free parameters and any reasoning supplied before search",
    "goals": "Every requested conclusion and direction",
    "nondegeneracy": "Required distinct points and nondegenerate figures",
}
AUDIT_CHOICES = ("ok", "issue", "unsure")
PILOT_CHOICES = ("confirmed", "needs-fix", "unsure")


@dataclass(frozen=True)
class Case:
    name: str
    purposes: tuple[str, ...]
    source: dict
    status: dict
    candidates: dict[str, Path]
    audit_file: Path | None
    check_files: dict[str, Path]

    @property
    def decisions(self):
        return tuple(
            f"accept {variant}" for variant, path in self.candidates.items()
            if problem_line(path) and untranslatable(path) is None
        ) + ("fix", "reject", "defer")


class StopReview(Exception):
    """Keep completed records and exit the session."""


class SkipCase(Exception):
    """Leave this case open and continue with other cases."""


def by_id(rows, key):
    indexed = {}
    for row in rows:
        identity = row[key]
        if not identity or identity in indexed:
            raise ValueError(f"Missing or repeated ID in {key}: {identity!r}")
        indexed[identity] = row
    return indexed


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def drawing_check(variant, candidate):
    return WORK / "checks" / candidate.relative_to(WORK / variant).with_suffix(f".{variant}.json")


def load_cases():
    working = GT / "working_set.csv"
    state = GT / "status.csv"
    metadata = GT / "metadata/working-set.json"
    sources = [working, state, GT / "decisions.csv", metadata, SAMPLE, SCAN_INPUTS, PACKET, GT / "REVIEW.md"]
    rows = by_id(read_csv(working), "id")
    statuses = by_id(read_csv(state), "id")
    locations = by_id(json.loads(metadata.read_text()), "study_id")
    if rows.keys() != statuses.keys() or rows.keys() != locations.keys():
        raise ValueError("The working set, status register and source metadata must cover the same IDs")
    if any(row["pilot"] != statuses[name]["pilot"] for name, row in rows.items()):
        raise ValueError("Pilot flags differ between the working set and the status register")

    pilots = [name for name, row in rows.items() if row["pilot"] == "yes"]
    flagged = [name for name, row in statuses.items() if row["stage"] == "review"]
    sample = json.loads(SAMPLE.read_text())
    audits = by_id(sample["cases"], "name")
    pool = [name for name, row in statuses.items() if row["stage"] == "accepted" and not row["decision"].strip()]
    ranked = sorted(pool, key=lambda name: hashlib.sha256((sample["sampling_salt"] + name).encode()).digest())
    if len(pilots) != 10 or len(audits) != 6 or len(pool) != sample["pool"] or list(audits) != ranked[:6]:
        raise ValueError("The pilot or acceptance pool differs from the published review design")
    frozen = json.loads(SCAN_INPUTS.read_text())["problems"]
    cases = {}
    for name in dict.fromkeys([*audits, *pilots, *flagged]):
        rel = Path(name).relative_to("latvia").with_suffix(".txt")
        purposes = tuple(key for key, group in (("audit", audits), ("pilot", pilots), ("flagged", flagged)) if name in group)
        source = locations[name]["occurrences"][0]
        source_path = ROOT / source["statement_path"]
        sources.append(source_path)
        audit_file = GT / rel if name in audits else None
        if audit_file is not None:
            text = problem_line(audit_file)
            if not text or hashlib.sha256(text.encode()).hexdigest() != audits[name]["formalization_sha256"]:
                raise ValueError(f"The audited construction differs from the published drawing sample for {name}")
            if frozen[name] != audits[name]["formalization_sha256"]:
                raise ValueError(f"The audit does not refer to the frozen scan construction for {name}")
            sources.append(audit_file)
        candidates = {}
        check_files = {}
        if name in pilots or name in flagged:
            candidates = {variant: WORK / variant / rel for variant in ("A", "B")}
            sources.extend(candidates.values())
            for variant, candidate in candidates.items():
                check = drawing_check(variant, candidate)
                if check.is_file():
                    check_files[variant] = check
            sources.extend(check_files.values())
        cases[name] = Case(name, purposes, source, statuses[name], candidates, audit_file, check_files)
    fingerprint = {str(path.relative_to(ROOT)): sha256(path) for path in sorted(set(sources))}
    return cases, fingerprint


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def text_field(value):
    return isinstance(value, str) and bool(value.strip())


def check_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Expected a UTC timestamp")
    time = datetime.fromisoformat(value)
    if time.tzinfo != timezone.utc:
        raise ValueError("Expected a UTC timestamp")
    return time


def audit_outcome(checks):
    if "issue" in checks.values():
        return "material-issue"
    return "unresolved" if "unsure" in checks.values() else "faithful"


def validate(draft, cases, fingerprint):
    if not isinstance(draft, dict) or draft.get("schema") != SCHEMA:
        raise ValueError("The file is not a human review draft")
    if not text_field(draft.get("reviewer")) or draft.get("human_attestation") is not True:
        raise ValueError("The draft lacks a named human reviewer and their attestation")
    created = check_timestamp(draft.get("created_at"))
    if draft.get("inputs") != fingerprint:
        raise ValueError("Review inputs changed. Resume from the original checkout or make a separate draft.")
    progress = draft.get("progress")
    if not isinstance(progress, dict):
        raise ValueError("The draft progress must be an object keyed by study ID")
    for name, record in progress.items():
        if name not in cases or not isinstance(record, dict) or "source" not in record:
            raise ValueError(f"Invalid review entry for {name}")
        case = cases[name]
        if not set(record) <= {"source", *case.purposes}:
            raise ValueError(f"Unexpected review purpose for {name}")
        source = record["source"]
        if not isinstance(source, dict) or not all(text_field(source.get(k)) for k in ("locator", "summary")):
            raise ValueError(f"The official source was not logged for {name}")
        if ("audit" in case.purposes and source.get("exposure") not in EXPOSURES
                or "audit" not in case.purposes and "exposure" in source):
            raise ValueError(f"Invalid prior-evidence disclosure for {name}")
        read_at = check_timestamp(source.get("recorded_at"))
        if read_at < created:
            raise ValueError(f"The source review for {name} predates the draft")
        if "audit" in case.purposes and "audit" not in record and ({"pilot", "flagged"} & record.keys()):
            raise ValueError(f"Complete the independent audit before logging other purposes for {name}")
        for purpose in case.purposes:
            if purpose not in record:
                continue
            entry = record[purpose]
            if not isinstance(entry, dict) or not text_field(entry.get("reason")):
                raise ValueError(f"Missing {purpose} judgment or reason for {name}")
            at = check_timestamp(entry.get("recorded_at"))
            if at < read_at or (purpose != "audit" and "audit" in record
                               and at < check_timestamp(record["audit"].get("recorded_at"))):
                raise ValueError(f"Invalid {purpose} review date for {name}")
            if purpose == "audit":
                checks = entry.get("checks")
                if (not isinstance(checks, dict) or checks.keys() != CHECKS.keys()
                        or any(v not in AUDIT_CHOICES for v in checks.values())):
                    raise ValueError(f"Incomplete audit check list for {name}")
            else:
                choices = PILOT_CHOICES if purpose == "pilot" else case.decisions
                if entry.get("choice") not in choices:
                    raise ValueError(f"Ineligible {purpose} judgment for {name}")


def output_path(path, suffix):
    path = path.expanduser()
    if path.is_symlink() or (path.exists() and not path.is_file()) or path.suffix != suffix:
        raise ValueError(f"Choose a regular {suffix} file for review output")
    path = path.resolve()
    if any(path.is_relative_to(tree) for tree in (ROOT / "problems", ROOT / "results", ROOT / ".git")):
        raise ValueError("Keep the private review files outside the translation and results directories")
    return path


def write_file(path, text, *, replace=False):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        if replace:
            os.replace(temp, path)
        else:
            os.link(temp, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def review_lock(draft_path):
    draft_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = draft_path.with_name(draft_path.name + ".lock")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("The draft is open in another guided review") from error
        yield
    finally:
        os.close(fd)


def answer(prompt, choices=(), *, allow_skip=True):
    options = f" [{'/'.join(choices)}]" if choices else ""
    while True:
        reply = input(f"{prompt}{options} > ").strip()
        if reply == ":q":
            raise StopReview
        if reply == ":skip" and allow_skip:
            raise SkipCase
        if reply and reply != ":skip" and (not choices or reply in choices):
            return reply
        print("Enter one of the listed choices" if choices else "Enter a nonempty answer")


def show_source(case):
    source = case.source
    correction = source.get("source_attribution") or {}
    url = correction.get("source_url") or source["statement_source_url"]
    alternate_pdf = url.rsplit(".", 1)[0] + ".pdf"
    if not correction and alternate_pdf in source["statement_alternates"]:
        url = alternate_pdf
    grade = source["difficulty_proxies"]["grade"]
    location = [source["season"], f"item {source['printed_label']}"]
    if grade:
        location.append(f"grade {grade}")
    if source.get("day"):
        location.append(f"day or round {source['day']}")
    print(f"\n{case.name} · {source['title']} · {', '.join(location)}")
    print(f"Official statement  {url}")
    print(f"Catalog copy        {source['statement_path']}")


def record_source(case):
    show_source(case)
    print("Read the official statement before continuing. Type :skip if you cannot locate it.")
    result = {
        "locator": answer("Record the official page and item or document locator"),
        "summary": answer("Summarize the hypotheses and exact goal in your own words"),
    }
    if "audit" in case.purposes:
        result["exposure"] = answer(
            "Before this source check, had you translated this item or seen its translation, analysis or solver result?",
            EXPOSURES,
        )
    return {**result, "recorded_at": timestamp()}


def show_construction(text):
    print("\n".join(text.replace(" ? ", "\nGoal  ").split("; ")))


def record_audit(case):
    print("Frozen Newclid construction")
    show_construction(problem_line(case.audit_file))
    print("Use issue for a difference that materially changes the source statement or supplies part of its proof.")
    print("Use unsure if the evidence is insufficient. Document harmless restatements in the reason.")
    checks = {key: answer(prompt, AUDIT_CHOICES) for key, prompt in CHECKS.items()}
    reason = answer("Give the reasoning, including any differences and where they occur")
    return {"checks": checks, "reason": reason, "recorded_at": timestamp()}


def show_prior_evidence(case):
    print(f"\nEarlier material for {case.name} · {', '.join(p for p in case.purposes if p != 'audit')}")
    print(f"Previous register stage  {case.status['stage']}")
    if case.status["flags"]:
        print(f"Recorded flags  {case.status['flags']}")
    if case.status["decision"]:
        print(f"Recorded decision  {case.status['reviewer']} · {case.status['decision']}")
    for variant, path in case.candidates.items():
        print(f"Candidate {variant}  {path.relative_to(ROOT)}")
        if line := problem_line(path):
            show_construction(line)
        else:
            print("No runnable construction")
        if check := case.check_files.get(variant):
            print(f"Archived drawing and freedom check  {check.relative_to(ROOT)}")
    if "pilot" in case.purposes:
        print("Use the translation guide to assess each formalization and the archived checks.")
    if "flagged" in case.purposes:
        print(f"Read the earlier source-review packet to consider the documented choices\n{PACKET.relative_to(ROOT)}")


def read_draft(path, cases, fingerprint):
    draft = json.loads(path.read_text(encoding="utf-8"))
    validate(draft, cases, fingerprint)
    return draft


def save(path, draft, cases, fingerprint, *, replace=True):
    if any(not (ROOT / file).is_file() or sha256(ROOT / file) != digest for file, digest in fingerprint.items()):
        raise ValueError("Review inputs changed during the session. The last saved review is intact.")
    validate(draft, cases, fingerprint)
    write_file(path, json.dumps(draft, ensure_ascii=False, indent=2) + "\n", replace=replace)


def guide(path, cases, fingerprint, reviewer=None):
    print("Completed steps are saved automatically. Type :q to stop or :skip to leave a case open.")
    if path.exists():
        draft = read_draft(path, cases, fingerprint)
        if reviewer is not None and reviewer.strip() != draft["reviewer"]:
            raise ValueError("The named reviewer differs from the person who started this draft")
        print(f"Draft reviewer  {draft['reviewer']}")
        if answer("Confirm that you are the named human reviewer", ("yes", "no"), allow_skip=False) != "yes":
            raise StopReview
    else:
        name = (reviewer or "").strip() or answer("Name to record for the human reviewer", allow_skip=False)
        if answer("Confirm that you are this human reviewer and will enter your own judgments", ("yes", "no"),
                  allow_skip=False) != "yes":
            raise StopReview
        draft = {"schema": SCHEMA, "reviewer": name, "human_attestation": True, "created_at": timestamp(),
                 "inputs": fingerprint, "progress": {}}
        save(path, draft, cases, fingerprint, replace=False)

    def store(case, purpose, data):
        draft["progress"].setdefault(case.name, {})[purpose] = data
        save(path, draft, cases, fingerprint)

    for case in cases.values():
        record = draft["progress"].get(case.name, {})
        if "audit" not in case.purposes or "audit" in record:
            continue
        print("\nIndependent audit")
        try:
            if "source" not in record:
                store(case, "source", record_source(case))
            else:
                print(f"Resuming {case.name} using your saved source notes.")
                print(record["source"]["locator"], record["source"]["summary"])
            store(case, "audit", record_audit(case))
        except SkipCase:
            continue

    for case in cases.values():
        record = draft["progress"].get(case.name, {})
        pilot = "pilot" in case.purposes and "pilot" not in record
        flagged = "flagged" in case.purposes and record.get("flagged", {}).get("choice", "defer") == "defer"
        if (not pilot and not flagged) or ("audit" in case.purposes and "audit" not in record):
            continue
        try:
            if "source" not in record:
                store(case, "source", record_source(case))
            show_prior_evidence(case)
            if pilot:
                choice = answer("Pilot workflow judgment", PILOT_CHOICES)
                reason = answer("Explain how the translation and checking procedure fits this source")
                store(case, "pilot", {"choice": choice, "reason": reason, "recorded_at": timestamp()})
            if flagged:
                choice = answer("Proposed translation decision", case.decisions)
                reason = answer("Give the reason and any correction or restriction needed")
                store(case, "flagged", {"choice": choice, "reason": reason, "recorded_at": timestamp()})
        except SkipCase:
            continue
    show_progress(draft, cases)


def show_progress(draft, cases):
    progress = draft["progress"]
    for purpose, label in (("pilot", "Pilot"), ("flagged", "Flagged translations"), ("audit", "Independent audit")):
        total = sum(purpose in case.purposes for case in cases.values())
        entries = [record[purpose] for record in progress.values() if purpose in record]
        done = sum(entry.get("choice") != "defer" for entry in entries)
        print(f"{label}  {done}/{total} recorded")

    pilot_choices = Counter(record["pilot"]["choice"] for record in progress.values() if "pilot" in record)
    if pilot_choices:
        print("Pilot judgments  " + ", ".join(f"{pilot_choices[choice]} {choice}" for choice in PILOT_CHOICES))
    audit_results = Counter(
        audit_outcome(record["audit"]["checks"]) for record in progress.values()
        if record["source"].get("exposure") == "unseen" and "audit" in record
    )
    eligible = audit_results["faithful"] + audit_results["material-issue"]
    print(f"Usable independent judgments  {eligible} ({audit_results['faithful']} faithful, "
          f"{audit_results['material-issue']} material issues)")
    print(f"Distinct study IDs in this queue  {len(cases)}")


def export_decisions(path, draft, cases):
    rows = io.StringIO(newline="")
    writer = csv.DictWriter(rows, fieldnames=["id", "reviewer", "decision", "reason"])
    writer.writeheader()
    decisions = 0
    for name, case in cases.items():
        entry = draft["progress"].get(name, {}).get("flagged")
        if entry and entry["choice"] != "defer":
            writer.writerow({"id": case.name, "reviewer": draft["reviewer"],
                             "decision": entry["choice"], "reason": entry["reason"]})
            decisions += 1
    if not decisions:
        raise ValueError("No proposed translation decisions are ready to export")
    write_file(path, rows.getvalue())
    print(f"Saved {decisions} proposed decisions to {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, default=DEFAULT_DRAFT)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("guide", help="Start or continue the source-first walkthrough").add_argument("--reviewer")
    commands.add_parser("status", help="Check the draft against the recorded inputs and show progress")
    commands.add_parser("export", help="Save proposed decisions to a new CSV file").add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        draft_path = output_path(args.draft, ".json")
        cases, fingerprint = load_cases()
        if args.command == "guide":
            with review_lock(draft_path):
                guide(draft_path, cases, fingerprint, args.reviewer)
        else:
            if not draft_path.exists():
                raise ValueError("No draft exists yet. Start with the guide command.")
            draft = read_draft(draft_path, cases, fingerprint)
            if args.command == "status":
                show_progress(draft, cases)
            else:
                export_decisions(output_path(args.output, ".csv"), draft, cases)
    except (StopReview, EOFError, KeyboardInterrupt):
        print("\nReview paused. Completed steps are saved as they are recorded.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Review could not continue. {error}\n")


if __name__ == "__main__":
    main()
