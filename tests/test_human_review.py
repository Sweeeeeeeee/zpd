import csv
import fcntl
import json
import shutil
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from bench.latvia.human_review import CHECKS, ROOT, load_cases


@pytest.fixture(scope="module")
def source_queue():
    return load_cases()


@pytest.fixture
def review_checkout(tmp_path, source_queue):
    cases, fingerprint = source_queue
    checkout = tmp_path / "checkout"
    scripts = ("bench/__init__.py", "bench/store.py", "bench/latvia/__init__.py",
               "bench/latvia/human_review.py", "bench/latvia/translation_status.py",
               "bench/latvia/scan_plan.py", "pipeline/__init__.py", "pipeline/solve.py")
    files = {*fingerprint, *scripts}
    for relative in files:
        destination = checkout / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    return checkout, tmp_path / "reviewer" / "draft.json", cases


def cli(checkout, draft, *arguments, answers=()):
    return subprocess.run(
        [sys.executable, "-m", "bench.latvia.human_review", "--draft", str(draft), *arguments],
        cwd=checkout, input="\n".join(answers) + "\n", text=True,
        encoding="utf-8", capture_output=True, timeout=20,
    )


def verified(result):
    assert result.returncode == 0, result.stderr
    return result.stdout


def contents(draft):
    return json.loads(draft.read_text(encoding="utf-8"))


def test_real_queue_has_all_purposes_and_correct_official_labels(source_queue):
    cases, fingerprint = source_queue
    assert len(cases) == 24
    assert Counter(p for case in cases.values() for p in case.purposes) == {"audit": 6, "pilot": 10, "flagged": 10}
    overlap_audit = cases["latvia/national/2008-09_59/grade10/p4"]
    assert overlap_audit.purposes == ("audit", "pilot")
    assert overlap_audit.source["difficulty_proxies"]["grade"] == "9"
    assert overlap_audit.source["source_attribution"]["source_url"].endswith(".pdf#page=1")
    overlap_flagged = cases["latvia/national/2009-10_60/grade11/p3"]
    assert overlap_flagged.purposes == ("pilot", "flagged")
    assert "accept A" not in overlap_flagged.decisions
    assert "accept B" in overlap_flagged.decisions
    assert any("/_work/checks/" in path for path in fingerprint)


def test_guide_saves_source_before_disclosing_construction_and_resumes(review_checkout):
    checkout, draft, cases = review_checkout
    case_id = next(iter(cases))
    initial = verified(cli(checkout, draft, "guide",
                           answers=["Fixture Reviewer", "yes", "Fixture statement p. 1", "My source summary", "unseen", ":q"]))
    assert initial.index("Official statement") < initial.index("Frozen Newclid construction")
    assert "Candidate A" not in initial and "Earlier material" not in initial
    assert "Recorded flags" not in initial and "Recorded decision" not in initial
    assert set(contents(draft)["progress"][case_id]) == {"source"}
    assert stat.S_IMODE(draft.stat().st_mode) == 0o600

    wrong = cli(checkout, draft, "guide", "--reviewer", "Another Reviewer")
    assert wrong.returncode == 2 and "differs" in wrong.stderr

    resumed = verified(cli(
        checkout, draft, "guide",
        answers=["yes", "issue", "ok", "ok", "ok", "ok", "Fixture mismatch", ":q"],
    ))
    assert "My source summary" in resumed and resumed.count("Official statement") == 1
    result = contents(draft)["progress"][case_id]
    assert result["source"]["recorded_at"] <= result["audit"]["recorded_at"]
    assert result["audit"]["checks"]["hypotheses"] == "issue"
    assert result["audit"]["reason"] == "Fixture mismatch"
    status = verified(cli(checkout, draft, "status"))
    assert "Independent audit  1/6 recorded" in status
    assert "Usable independent judgments  1 (0 faithful, 1 material issues)" in status


def test_full_guide_deduplicates_sources_and_exports_without_touching_register(review_checkout):
    checkout, draft, cases = review_checkout
    register = checkout / "problems/latvia/geometry_translated"
    before = {file: (register / file).read_bytes() for file in ("working_set.csv", "status.csv", "decisions.csv")}
    answers = ["Fixture Reviewer", "yes"]
    audits = [case for case in cases.values() if "audit" in case.purposes]
    for index, case in enumerate(audits):
        exposure = "seen" if index == 1 else "unseen"
        choices = ["unsure", *(["ok"] * (len(CHECKS) - 1))] if index == 2 else ["ok"] * len(CHECKS)
        answers.extend([f"Fixture source for {case.name}", "Read independently for fixture", exposure,
                        *choices, "Fixture audit reason"])
    deferred = "latvia/national/2009-10_60/grade11/p3"
    for case in cases.values():
        if not {"pilot", "flagged"} & set(case.purposes):
            continue
        if "audit" not in case.purposes:
            answers.extend([f"Fixture source for {case.name}", "Read directly for fixture"])
        if "pilot" in case.purposes:
            answers.extend(["confirmed", "Fixture pilot evidence"])
        if "flagged" in case.purposes:
            answers.extend(["defer" if case.name == deferred else "fix", "Fixture decision evidence"])
    output = verified(cli(checkout, draft, "guide", answers=answers))
    assert output.count("Official statement") == 24
    assert output.count("Frozen Newclid construction") == 6
    assert output.rindex("Frozen Newclid construction") < output.index("Earlier material")
    assert "Pilot  10/10 recorded" in output and "Flagged translations  9/10 recorded" in output
    assert "Usable independent judgments  4 (4 faithful, 0 material issues)" in output
    data = contents(draft)
    assert len(data["progress"]) == 24
    assert set(data["progress"][deferred]) == {"source", "pilot", "flagged"}

    first_export = draft.parent / "proposals.csv"
    assert "Saved 9 proposed decisions" in verified(cli(checkout, draft, "export", str(first_export)))
    with first_export.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 9 and all(row["id"] != deferred and row["decision"] == "fix" for row in rows)
    collision = cli(checkout, draft, "export", str(first_export))
    assert collision.returncode == 2
    second = verified(cli(checkout, draft, "guide", answers=["yes", "accept B", "Fixture revised decision"]))
    assert "Official statement" not in second and "Flagged translations  10/10 recorded" in second
    last_export = draft.parent / "complete.csv"
    assert "Saved 10 proposed decisions" in verified(cli(checkout, draft, "export", str(last_export)))
    with last_export.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    exported = next(row for row in rows if row["id"] == deferred)
    assert exported == {"id": deferred, "reviewer": "Fixture Reviewer", "decision": "accept B",
                        "reason": "Fixture revised decision"}
    assert {file: (register / file).read_bytes() for file in before} == before

    # Apply one fixture row to the disposable copy through the existing CLI.
    with (register / "decisions.csv").open("a", encoding="utf-8", newline="") as stream:
        csv.DictWriter(stream, fieldnames=exported.keys()).writerow(exported)
    applied = subprocess.run(
        [sys.executable, "-m", "bench.latvia.translation_status", "status", "--only", deferred],
        cwd=checkout, text=True, encoding="utf-8", capture_output=True, timeout=20,
    )
    verified(applied)
    with (register / "status.csv").open(encoding="utf-8", newline="") as stream:
        candidate = next(row for row in csv.DictReader(stream) if row["id"] == deferred)
    assert (candidate["stage"], candidate["decision"], candidate["reviewer"]) == (
        "accepted", "accept B", "Fixture Reviewer",
    )
    rel = Path(deferred).relative_to("latvia").with_suffix(".txt")
    assert (register / rel).read_bytes() == (register / "_work/B" / rel).read_bytes()
    assert "Review inputs changed" in cli(checkout, draft, "status").stderr


def test_skipped_audit_stays_blind_and_unfinished(review_checkout):
    checkout, draft, cases = review_checkout
    overlap = next(case.name for case in cases.values() if case.purposes == ("audit", "pilot"))
    # Try the six audits, skip each source, then stop on the first independent pilot.
    output = verified(cli(checkout, draft, "guide",
                          answers=["Fixture Reviewer", "yes", *([":skip"] * 6), ":q"]))
    assert output.count("Independent audit") == 6
    assert output.count(overlap) == 1 and "Frozen Newclid construction" not in output
    assert "Earlier material" not in output and contents(draft)["progress"] == {}


def test_stale_source_invalid_draft_and_protected_outputs_are_rejected(review_checkout):
    checkout, draft, cases = review_checkout
    verified(cli(checkout, draft, "guide",
                 answers=["Fixture Reviewer", "yes", "Fixture locator", "Read source", "unseen", ":q"]))
    valid = draft.read_bytes()
    broken = contents(draft)
    next(iter(broken["progress"].values()))["source"]["exposure"] = "unknown"
    draft.write_text(json.dumps(broken), encoding="utf-8")
    failure = cli(checkout, draft, "status")
    assert failure.returncode == 2 and "disclosure" in failure.stderr

    draft.write_bytes(valid)
    case = next(iter(cases.values()))
    source = checkout / case.source["statement_path"]
    source.write_bytes(source.read_bytes() + b"\n")
    failure = cli(checkout, draft, "status")
    assert failure.returncode == 2 and "Review inputs changed" in failure.stderr
    assert draft.read_bytes() == valid

    target = checkout / "results/latvia-audit/drawings.json"
    before = target.read_bytes()
    output = cli(checkout, target, "guide")
    assert output.returncode == 2 and "outside" in output.stderr
    assert target.read_bytes() == before


def test_other_guide_cannot_update_the_same_draft(review_checkout):
    checkout, draft, _ = review_checkout
    draft.parent.mkdir()
    with draft.with_name(draft.name + ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result = cli(checkout, draft, "guide", answers=["Fixture Reviewer", "yes"])
        assert result.returncode == 2 and "open in another" in result.stderr
        assert not draft.exists()
