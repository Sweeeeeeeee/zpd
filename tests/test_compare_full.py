import pytest

from bench.compare_full import (
    DOMAINS, POLICIES, baseline_jobs, proposer_jobs, record_path, sample_order, summarize, verify_row,
)
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256


def result(*, solved=False, depth=0):
    return {
        "solved": solved, "proof": "proof" if solved else None,
        "failure_reason": None if solved else "time limit (60s)",
        "started_utc": "2026-11-25T13:05:00+00:00", "finished_utc": "2026-11-25T13:06:00+00:00",
        "wall_time": 62.0, "load_time": 2.0, "peak_memory_mb": 229.0,
        "depth": depth, "aux": [{"clauses": ["test"]}] if depth else [],
    }


def test_order_covers_sample_and_interleaves_strata():
    sample = {f"case-{i}": "" for i in range(60)}
    failures = {f"case-{i}" for i in range(26)}
    order = sample_order(sample, failures)
    assert len(set(order)) == 60 and set(order) == sample.keys()
    assert set(order[:52:2]) == failures
    assert not (set(order[1:52:2]) & failures)
    jobs = list(baseline_jobs(order))
    assert len(set(jobs)) == 180
    assert jobs[0][0] != jobs[3][0]
    assert set(domain for domain, _, _ in jobs[:3]) == set(DOMAINS)


def test_protocol_and_winner_phases_partition_full_grid():
    names = ["solved", "unproved"]
    rows = {(domain, "ddar", name): result(solved=(name == "solved"))
            for domain in DOMAINS for name in names}
    failures = set(proposer_jobs(names, rows))
    winners = set(proposer_jobs(names, rows, baseline_proved=True))
    assert failures == {(d, p, "unproved") for d in DOMAINS for p in POLICIES}
    assert winners == {(d, p, "solved") for d in DOMAINS for p in POLICIES}
    assert not (failures & winners)
    assert len(set(rows) | failures | winners) == len(names) * 15


def test_partial_summary_keeps_unknown_eligibility_and_real_winner_followups_separate():
    plan = {"case_order": ["one", "two", "unknown"]}
    rows = {}
    for domain in DOMAINS:
        rows[domain, "ddar", "one"] = result()
        rows[domain, "ddar", "two"] = result(solved=True)
        for policy in POLICIES:
            rows[domain, policy, "one"] = result(solved=True, depth=1)
    rows[DOMAINS[0], POLICIES[0], "two"] = result(solved=True)
    report = summarize(plan, rows)
    assert report["grid"]["measured"] == 19
    assert report["grid"]["expected"] == 45
    assert report["grid"]["baseline_winner_followups_measured"] == 1
    assert report["failure_protocol"]["measured"] == 18
    assert report["failure_protocol"]["known_eligible"] == 21
    assert report["failure_protocol"]["eligibility_pending"] == 12
    counts = report["domains"][DOMAINS[0]]
    assert counts["fully_matched_failure_cases"] == ["one"]
    assert counts["matched_policies"][POLICIES[0]]["proved_after_construction"] == 1
    assert counts["winner_followup_policies"][POLICIES[0]]["measured"] == 1
    assert report["grid"]["cases_complete_across_all_domains"] == 1


def test_policy_record_requires_exact_contemporaneous_baseline(tmp_path):
    baseline_cell = (DOMAINS[0], "ddar", "example")
    path = record_path(tmp_path, baseline_cell)
    baseline = dict(domain=DOMAINS[0], policy="ddar", name="example", cpu=4,
                    baseline_record_sha256=None, **result(solved=True))
    write_json(path, baseline)
    cell = (DOMAINS[0], POLICIES[0], "example")
    row = dict(baseline, policy=POLICIES[0], baseline_record_sha256=sha256(path))

    verify_row(tmp_path, cell, row, {4, 5})
    write_json(path, dict(baseline, wall_time=12.0))
    with pytest.raises(ValueError, match="Missing or mismatched deduction record"):
        verify_row(tmp_path, cell, row, {4, 5})
