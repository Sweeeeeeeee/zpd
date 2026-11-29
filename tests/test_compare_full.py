import os

import pytest

from bench import compare_full
from bench.compare_full import (
    DOMAINS, POLICIES, baseline_jobs, proposer_jobs, record_path, sample_order, summarize, verify_row,
)
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256


def result(*, solved=False, depth=0, failure_reason="time limit (60s)", tool_calls=None):
    return {
        "solved": solved, "proof": "proof" if solved else None,
        "failure_reason": None if solved else failure_reason,
        "started_utc": "2026-11-25T13:05:00+00:00", "finished_utc": "2026-11-25T13:06:00+00:00",
        "wall_time": 62.0, "load_time": 2.0, "peak_memory_mb": 229.0,
        "depth": depth, "aux": [{"clauses": ["test"]}] if depth else [],
        "tool_calls": tool_calls or {},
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


@pytest.mark.parametrize("scope", [{"deduction_only": True}, {"proposer_prefix": 1}])
def test_run_scope_preserves_full_baseline_plan(tmp_path, monkeypatch, scope):
    names = ["first", "second"]
    chosen_cpus = {min(os.sched_getaffinity(0))}
    plan = {"case_order": names, "policies": ["ddar", *POLICIES]}
    monkeypatch.setattr(compare_full, "require_single_thread", lambda: None)
    monkeypatch.setattr(compare_full, "files_and_plan", lambda: ({}, {}, plan))
    monkeypatch.setattr(compare_full, "runtime", lambda cpus: {"eligible_cpus": sorted(cpus)})

    phases = []

    def dispatch(_pool, jobs, rows, *_context):
        phases.append(jobs)
        winner = (DOMAINS[0], "ddar", "first")
        rows.update({cell: result(solved=(cell == winner)) for cell in jobs})

    monkeypatch.setattr(compare_full, "dispatch", dispatch)
    compare_full.run(tmp_path, chosen_cpus, stop_at=None, **scope)

    assert phases[0] == list(baseline_jobs(names))
    if scope.get("deduction_only"):
        assert len(phases) == 1
    else:
        assert len(phases) == 2
        assert set(phases[1]) == {(domain, policy, "first")
                                  for domain in DOMAINS[1:] for policy in POLICIES}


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
    assert report["deduction_controls"] == {
        "measured": 6,
        "expected": 9,
        "fully_measured_cases": 2,
        "cases_proved_by_n_domains": [1, 0, 0, 1],
    }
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


def test_matched_summary_distinguishes_explicit_counters_from_absent_counters():
    domain = DOMAINS[0]
    plan = {"case_order": ["saturation", "timeout"]}
    rows = {
        (domain, "ddar", "saturation"): result(failure_reason=compare_full.DEDUCTION_SATURATION),
        (domain, "ddar", "timeout"): result(),
        (domain, "heuristics", "saturation"): result(
            failure_reason="not solved within depth 1", tool_calls={"heuristics": 1},
        ),
        (domain, "mini", "saturation"): result(solved=True, depth=1, tool_calls={"transformer": 1}),
        (domain, "mini_long", "saturation"): result(solved=True, tool_calls={"transformer": 0}),
        (domain, "mid", "saturation"): result(failure_reason="crashed: tool error"),
    }
    for policy in POLICIES:
        rows[domain, policy, "timeout"] = result()

    strata = summarize(plan, rows)["matched_proposers_by_baseline_outcome"]
    saturated = strata["saturation"]
    assert saturated["domain_cases"] == [{"domain": domain, "name": "saturation"}]
    traces = saturated["policies"]
    assert traces["heuristics"]["reported_invocation"] == 1
    assert traces["mini"]["reported_invocation"] == 1
    assert traces["mini"]["proved_after_construction"] == 1
    assert traces["mini"]["proved_depth_zero"] == 0
    assert traces["mini_long"]["reported_no_invocation"] == 1
    assert traces["mini_long"]["proved_depth_zero"] == 1
    assert traces["mid"]["other_missing_counters"] == 1
    for counts in strata["timeout"]["policies"].values():
        assert counts["reported_no_invocation"] == 0
        assert counts["watchdog_without_counters"] == 1
    assert strata["other"]["domain_cases"] == []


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
