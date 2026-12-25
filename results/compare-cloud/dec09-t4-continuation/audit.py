"""Summarize completion times and matching from the saved T4 rows."""

from collections import Counter
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SHORT_SECONDS = 15


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def search_time(row):
    return round(row["wall_time"] - row["load_time"], 3)


def timeout(row):
    return (row["failure_reason"] or "").startswith("time limit")


def main():
    plan = read("benchmark-manifest.json")["plan"]
    baseline = plan["baseline"]
    policies = plan["proposers"]
    domains = {
        domain: {tuple(json.loads(key)): row for key, row in read(f"{domain}-snapshot.json")["rows"].items()}
        for domain in plan["domains"]
    }
    print(f"Search limit: {plan['search_seconds']} s; load limit: {plan['load_seconds']} s")
    print("domain,policy,rows,time_limit,within_15_search,within_15_wall,recorded_candidate_checks,no_usable_proposals")
    complete_blocks = []
    for domain, rows in domains.items():
        controls = {name: row for (name, policy), row in rows.items() if policy == baseline}
        complete_blocks.append({
            name for name, row in controls.items()
            if not row["solved"] and all((name, policy) in rows for policy in policies)
        })
        for policy in (baseline, *policies):
            measured = [row for (_, key), row in rows.items() if key == policy]
            print(domain, policy, len(measured), sum(map(timeout, measured)),
                  sum(search_time(row) <= SHORT_SECONDS for row in measured),
                  sum(row["wall_time"] <= SHORT_SECONDS for row in measured),
                  sum(row["ddar_calls"] > 1 for row in measured),
                  sum(row["failure_reason"] == "no usable proposals" for row in measured), sep=",")

        slow = {name for name, row in controls.items() if not row["solved"] and search_time(row) > SHORT_SECONDS}
        slow_trials = [row for (name, policy), row in rows.items() if name in slow and policy != baseline]
        short_trials = [
            row for (_, policy), row in rows.items() if policy != baseline and search_time(row) <= SHORT_SECONDS
        ]
        print(f"{domain}: {len(slow)} slow unsolved controls, {len(slow_trials)} associated proposer trials, "
              f"{sum(map(timeout, slow_trials))} at the time limit, "
              f"{sum(search_time(row) <= SHORT_SECONDS for row in slow_trials)} returned within 15 s after loading, "
              f"{sum(row['failure_reason'] == 'no usable proposals' for row in slow_trials)} with no usable proposal")
        print(f"{domain}: {len(short_trials)} proposer trials returned within 15 s after loading, "
              f"{sum(row['ddar_calls'] > 1 for row in short_trials)} with a recorded candidate check")
        for name, row in controls.items():
            if row["solved"] and search_time(row) > SHORT_SECONDS:
                print(f"{domain}: late control proof at {search_time(row):.3f} s, {name}")

    common = set.intersection(*complete_blocks)
    print(f"Matched problems with all six proposers in both domains: {len(common)}")
    print("policy,both_at_limit,full_only,circles_only,neither")
    totals = Counter()
    for policy in policies:
        paired = Counter(
            (timeout(domains["full"][name, policy]), timeout(domains["circles"][name, policy])) for name in common
        )
        totals.update(paired)
        print(policy, paired[True, True], paired[True, False], paired[False, True], paired[False, False], sep=",")
    print("all", totals[True, True], totals[True, False], totals[False, True], totals[False, False], sep=",")


if __name__ == "__main__":
    main()
