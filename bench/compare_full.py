"""Run or summarize the frozen 60-problem JGEX light proposer comparison."""
import argparse
from collections import Counter, deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
from queue import Queue
from statistics import median
from time import monotonic, sleep

from bench.compare_light import DATASET, DOMAINS, FAILURES, POLICIES, inputs
from bench.dataset import read_problems
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.measurement_cache import require_single_thread
from pipeline.solve import solve

DEFAULT_OUTPUT = ROOT / "results/compare-full"
SALT = "zpd-20261125-full-jgex/"
MIN_MEMORY_MIB = 1792
START_MEMORY_MIB = 448
DEDUCTION_SATURATION = "DDAR saturated and no proposer tools are enabled"
WATCHDOG_LIMITS = ("time limit (", "load limit (", "memory limit (", "CPU limit (")


def read_json(path):
    return json.loads(path.read_text())


def sample_order(dataset, archived_failures):
    if len(dataset) != 60 or len(archived_failures) != 26 or not archived_failures <= dataset.keys():
        raise ValueError("Expected the frozen 60-case JGEX sample and its 26 historical Yuclid failures")
    ordered = [
        sorted(names, key=lambda name: hashlib.sha256((SALT + name).encode()).digest())
        for names in (archived_failures, dataset.keys() - archived_failures)
    ]
    first, second = ordered
    return [name for pair in zip(first, second) for name in pair] + second[len(first):]


def baseline_jobs(names):
    for index, name in enumerate(names):
        for domain in DOMAINS[index % len(DOMAINS):] + DOMAINS[:index % len(DOMAINS)]:
            yield domain, "ddar", name


def proposer_jobs(names, rows, *, baseline_proved=False):
    for index, name in enumerate(names):
        shift = index % len(DOMAINS)
        domains = DOMAINS[shift:] + DOMAINS[:shift]
        for position, domain in enumerate(domains):
            if rows[domain, "ddar", name]["solved"] != baseline_proved:
                continue
            policy_shift = (index + position) % len(POLICIES)
            for policy in POLICIES[policy_shift:] + POLICIES[:policy_shift]:
                yield domain, policy, name


def record_path(output, cell):
    domain, policy, name = cell
    return output / "records" / domain / policy / (name + ".json")


def files_and_plan():
    dataset = read_problems(DATASET)
    historical = set(FAILURES.read_text().splitlines())
    names = sample_order(dataset, historical)
    paths, hashes = {}, {}
    for domain in DOMAINS:
        config_paths, source_hashes = inputs(domain)
        paths[domain] = config_paths
        hashes.update(source_hashes)
    plan = {
        "case_order": names,
        "historical_strata": {name: "unproved" if name in historical else "proved" for name in names},
        "domains": list(DOMAINS),
        "policies": ["ddar", *POLICIES],
        "selection_salt": SALT,
        "file_sha256": hashes,
    }
    return dataset, paths, plan


def runtime(cpus):
    cpuinfo = Path("/proc/cpuinfo").read_text().splitlines()
    model = next((line.split(":", 1)[1].strip() for line in cpuinfo if line.startswith("model name")),
                 platform.processor())
    return {
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("newclid", "torch", "numpy", "sympy", "pydantic")},
        "machine": platform.machine(), "cpu_model": model, "eligible_cpus": sorted(cpus),
        "threads": 1, "python_hash_seed": 0,
        "min_available_memory_mib": MIN_MEMORY_MIB, "startup_memory_reserve_mib": START_MEMORY_MIB,
    }


def verify_row(output, cell, row, cpus):
    domain, policy, name = cell
    if (row["domain"], row["policy"], row["name"]) != cell or row["cpu"] not in cpus:
        raise ValueError(f"Unexpected recorded identifiers for {cell}")
    if (row["solved"] != bool(row["proof"]) or row["solved"] == bool(row["failure_reason"])
            or not 0 <= row["depth"] <= 1
            or (row["solved"] and len(row["aux"]) != row["depth"])):
        raise ValueError(f"Inconsistent solver outcome for {cell}")
    if policy == "ddar":
        if row["depth"] or row["aux"] or row["baseline_record_sha256"] is not None:
            raise ValueError(f"Unexpected proposer evidence on deduction-only cell {cell}")
    else:
        path = record_path(output, (domain, "ddar", name))
        if not path.is_file() or row["baseline_record_sha256"] != sha256(path):
            raise ValueError(f"Missing or mismatched deduction record for {cell}")


def read_records(output, plan):
    cpus = set(plan["runtime"]["eligible_cpus"])
    names = set(plan["case_order"])
    rows = {}
    for path in (output / "records").rglob("*.json"):
        row = read_json(path)
        cell = (row["domain"], row["policy"], row["name"])
        if (cell[0] not in DOMAINS or cell[1] not in plan["policies"] or cell[2] not in names
                or path != record_path(output, cell) or cell in rows):
            raise ValueError(f"Unexpected archived record {path}")
        verify_row(output, cell, row, cpus)
        rows[cell] = row
    return rows


def available_memory_mib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    raise RuntimeError("Cannot determine available host memory")


def measure(cell, dataset, configs, output):
    domain, policy, name = cell
    started = datetime.now(timezone.utc).isoformat()
    result = asdict(solve(dataset[name], configs[domain][policy]))
    baseline = record_path(output, (domain, "ddar", name))
    cpu, = os.sched_getaffinity(0)
    return {
        "domain": domain, "policy": policy, "name": name, "cpu": cpu,
        "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_record_sha256": None if policy == "ddar" else sha256(baseline), **result,
    }


def dispatch(pool, jobs, rows, dataset, configs, output, cpus, stop_at):
    todo = deque(cell for cell in jobs if cell not in rows)
    active = {}
    memory_wait = False
    while todo or active:
        before_deadline = stop_at is None or datetime.now(timezone.utc) < stop_at
        if not before_deadline and todo:
            print(f"Start cutoff reached with {len(todo)} cells queued in this phase", flush=True)
            todo.clear()
        while todo and len(active) < len(cpus):
            available = available_memory_mib()
            recent = sum(monotonic() - started < 8 for _, started in active.values())
            if available < MIN_MEMORY_MIB + (recent + 1) * START_MEMORY_MIB:
                if not memory_wait:
                    print(f"Waiting for memory ({available} MiB available)", flush=True)
                memory_wait = True
                break
            memory_wait = False
            cell = todo.popleft()
            future = pool.submit(measure, cell, dataset, configs, output)
            active[future] = cell, monotonic()
        if not active:
            if todo:
                sleep(2)
            continue
        finished, _ = wait(active, timeout=2, return_when=FIRST_COMPLETED)
        for future in finished:
            cell, _ = active.pop(future)
            row = future.result()
            verify_row(output, cell, row, cpus)
            write_json(record_path(output, cell), row)
            rows[cell] = row
            outcome = row["failure_reason"] or f"proved at depth {row['depth']}"
            print(f"{row['domain']} {row['policy']} {row['name']} {outcome} "
                  f"({row['wall_time']:.1f}s, CPU {row['cpu']})", flush=True)


def run(output, cpus, stop_at, *, full_grid=False, deduction_only=False, proposer_prefix=None):
    require_single_thread()
    if not cpus or not cpus <= os.sched_getaffinity(0):
        raise ValueError("Choose a nonempty subset of the current CPU affinity mask")
    dataset, configs, plan = files_and_plan()
    names = plan["case_order"]
    if proposer_prefix is not None and not 1 <= proposer_prefix <= len(names):
        raise ValueError(f"Choose a proposer prefix between 1 and {len(names)}")
    plan["runtime"] = runtime(cpus)
    output.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = output / "inputs.json"
        if path.exists():
            archived = read_json(path)
            eligible = archived["runtime"]["eligible_cpus"]
            plan["runtime"]["eligible_cpus"] = eligible
            if archived != plan or not cpus <= set(eligible):
                raise ValueError("The input, runtime or eligible CPU pool changed. Choose a new output directory.")
        else:
            write_json(path, plan)
        (output / "records").mkdir(exist_ok=True)
        rows = read_records(output, plan)
        free_cpus = Queue()
        for cpu in sorted(cpus):
            free_cpus.put(cpu)

        def pin():
            os.sched_setaffinity(0, {free_cpus.get_nowait()})

        with ThreadPoolExecutor(max_workers=len(cpus), initializer=pin) as pool:
            baseline = list(baseline_jobs(names))
            print(f"Deduction coverage at start: {sum(cell in rows for cell in baseline)}/{len(baseline)}", flush=True)
            dispatch(pool, baseline, rows, dataset, configs, output, cpus, stop_at)
            if deduction_only or not all(cell in rows for cell in baseline):
                return
            jobs = list(proposer_jobs(names[:proposer_prefix], rows))
            print(f"Proposer coverage at start: {sum(cell in rows for cell in jobs)}/{len(jobs)}", flush=True)
            dispatch(pool, jobs, rows, dataset, configs, output, cpus, stop_at)
            if full_grid and all(cell in rows for cell in jobs):
                parity = list(proposer_jobs(names, rows, baseline_proved=True))
                print(f"Baseline-winner follow-ups at start: {sum(cell in rows for cell in parity)}/{len(parity)}",
                      flush=True)
                dispatch(pool, parity, rows, dataset, configs, output, cpus, stop_at)
    finally:
        os.close(fd)


def policy_counts(batch):
    reasons = Counter(row["failure_reason"] for row in batch if not row["solved"])
    wins = sum(row["solved"] for row in batch)
    added = sum(row["solved"] and bool(row["aux"]) for row in batch)
    timeouts = sum(n for reason, n in reasons.items() if reason.startswith("time limit"))
    return {
        "measured": len(batch),
        "proved": wins,
        "proved_depth_zero": wins - added,
        "proved_after_construction": added,
        "timeouts": timeouts,
        "other_unproved": len(batch) - wins - timeouts,
        "failure_reasons": dict(sorted(reasons.items())),
        "median_wall_s": round(median(r["wall_time"] for r in batch), 3) if batch else None,
        "median_load_s": round(median(r["load_time"] for r in batch), 3) if batch else None,
        "peak_memory_mib": max((r["peak_memory_mb"] for r in batch), default=None),
    }


def baseline_stop(row):
    reason = row["failure_reason"]
    if reason == DEDUCTION_SATURATION:
        return "saturation"
    if reason.startswith("time limit ("):
        return "timeout"
    return "other"


def proposer_counts(policy, batch):
    tool = "heuristics" if policy == "heuristics" else "transformer"
    invocations = Counter()
    for row in batch:
        tool_calls = row["tool_calls"]
        if tool in tool_calls:
            invocations["reported_invocation" if tool_calls[tool] > 0 else "reported_no_invocation"] += 1
        elif not row["solved"] and row["failure_reason"].startswith(WATCHDOG_LIMITS):
            invocations["watchdog_without_counters"] += 1
        else:
            invocations["other_missing_counters"] += 1
    return {
        **policy_counts(batch),
        "reported_invocation": invocations["reported_invocation"],
        "reported_no_invocation": invocations["reported_no_invocation"],
        "watchdog_without_counters": invocations["watchdog_without_counters"],
        "other_missing_counters": invocations["other_missing_counters"],
    }


def summarize(plan, rows):
    names = plan["case_order"]
    output = {}
    complete_cases = set(names)
    known_eligible = 0
    pending_eligibility = 0
    parity_measured = 0
    matched_by_baseline = {stop: [] for stop in ("saturation", "timeout", "other")}
    for domain in DOMAINS:
        measured_baseline = {name for name in names if (domain, "ddar", name) in rows}
        failures = {name for name in measured_baseline if not rows[domain, "ddar", name]["solved"]}
        winners = measured_baseline - failures
        matched = {name for name in failures if all((domain, policy, name) in rows for policy in POLICIES)}
        for name in names:
            if name in matched:
                matched_by_baseline[baseline_stop(rows[domain, "ddar", name])].append((domain, name))
        complete_cases &= winners | matched
        pending = len(names) - len(measured_baseline)
        known_eligible += len(names) + len(POLICIES) * len(failures)
        pending_eligibility += len(POLICIES) * pending
        policies = {}
        winner_policies = {}
        for policy in ("ddar", *POLICIES):
            eligible = set(names) if policy == "ddar" else failures
            batch = [rows[domain, policy, name] for name in names
                     if name in eligible and (domain, policy, name) in rows]
            policies[policy] = {
                **policy_counts(batch), "known_eligible": len(eligible),
                "known_eligible_unmeasured": len(eligible) - len(batch),
                "eligibility_pending": pending if policy != "ddar" else 0,
            }
            if policy != "ddar":
                winner_batch = [rows[domain, policy, name] for name in names
                                if name in winners and (domain, policy, name) in rows]
                winner_policies[policy] = {**policy_counts(winner_batch), "eligible": len(winners)}
                parity_measured += len(winner_batch)
        output[domain] = {
            "deduction_measured": len(measured_baseline),
            "deduction_failures": len(failures),
            "baseline_proofs_excluded_from_failure_protocol": len(winners),
            "fully_matched_failure_cases": [name for name in names if name in matched],
            "policies": policies,
            "matched_policies": {
                policy: proposer_counts(policy, [rows[domain, policy, name] for name in names if name in matched])
                for policy in POLICIES
            },
            "winner_followup_policies": winner_policies,
        }
    grid_size = len(names) * len(DOMAINS) * (len(POLICIES) + 1)
    protocol_measured = len(rows) - parity_measured
    baseline_measured = sum(detail["deduction_measured"] for detail in output.values())
    matched_baselines = [
        name for name in names if all((domain, "ddar", name) in rows for domain in DOMAINS)
    ]
    baseline_proof_counts = Counter(
        sum(rows[domain, "ddar", name]["solved"] for domain in DOMAINS)
        for name in matched_baselines
    )
    return {
        "cases": len(names),
        "deduction_controls": {
            "measured": baseline_measured,
            "expected": len(names) * len(DOMAINS),
            "fully_measured_cases": len(matched_baselines),
            "cases_proved_by_n_domains": [baseline_proof_counts[n] for n in range(len(DOMAINS) + 1)],
        },
        "matched_proposers_by_baseline_outcome": {
            stop: {
                "domain_cases": [{"domain": domain, "name": name} for domain, name in matched],
                "policies": {
                    policy: proposer_counts(policy, [rows[domain, policy, name] for domain, name in matched])
                    for policy in POLICIES
                },
            }
            for stop, matched in matched_by_baseline.items()
        },
        "grid": {"measured": len(rows), "expected": grid_size, "unmeasured": grid_size - len(rows),
                 "complete": len(rows) == grid_size, "baseline_winner_followups_measured": parity_measured,
                 "cases_complete_across_all_domains": sum(
                     all((domain, policy, name) in rows for domain in DOMAINS for policy in ("ddar", *POLICIES))
                     for name in names)},
        "failure_protocol": {"measured": protocol_measured, "known_eligible": known_eligible,
                             "known_eligible_unmeasured": known_eligible - protocol_measured,
                             "eligibility_pending": pending_eligibility,
                             "complete": pending_eligibility == 0 and protocol_measured == known_eligible,
                             "cases_complete_across_all_domains": len(complete_cases)},
        "first_started_utc": min((row["started_utc"] for row in rows.values()), default=None),
        "last_finished_utc": max((row["finished_utc"] for row in rows.values()), default=None),
        "domains": output,
    }


def report(plan, summary):
    grid, protocol = summary["grid"], summary["failure_protocol"]
    controls = summary["deduction_controls"]
    proof_counts = controls["cases_proved_by_n_domains"]
    complete_cases = protocol["cases_complete_across_all_domains"]
    case_unit = "problem ID" if complete_cases == 1 else "problem IDs"
    lines = [
        "# Full JGEX sample with light proposers",
        "",
        "The standard sample contains 60 JGEX problem IDs per domain. Deduction runs first. Each of "
        "the four light proposers then runs on the cases left unproved by that domain's deduction "
        "baseline. A final phase can measure those policies on the deduction winners to complete "
        "the 900-cell grid. A proposer run can still prove a case at depth zero. A proof after "
        "a search-added construction is counted separately.",
        "",
        f"The archive contains **{controls['measured']} of {controls['expected']} deduction controls**. "
        f"Among the {controls['fully_measured_cases']} problem IDs measured in all three domains, "
        f"{sum(proof_counts[1:])} produced a proof in at least one domain and "
        f"{proof_counts[-1]} produced a proof in all three.",
        "",
        f"The standard protocol has **{protocol['measured']} of {protocol['known_eligible']} known "
        f"eligible measurements**. "
        f"{protocol['eligibility_pending']} proposer cells still await a baseline outcome for protocol "
        f"eligibility. Every eligible cell under the failure protocol is measured across the three domains "
        f"for {complete_cases} {case_unit}. The optional grid of every "
        f"case-policy pairing has {grid['measured']} of {grid['expected']} actual measurements, including "
        f"{grid['baseline_winner_followups_measured']} separate proposer runs on deduction winners.",
        "",
        "## Original failure-focused protocol",
        "",
        "| Domain | Policy | Measured / known eligible | Eligibility pending | Proofs | After construction | "
        "Search timeouts | Other unproved | Median wall s | Peak MiB |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for domain in DOMAINS:
        for policy, counts in summary["domains"][domain]["policies"].items():
            wall = f"{counts['median_wall_s']:.1f}" if counts["measured"] else "—"
            peak = f"{counts['peak_memory_mib']:.0f}" if counts["measured"] else "—"
            lines.append(f"| {domain} | {policy} | {counts['measured']} / {counts['known_eligible']} | "
                         f"{counts['eligibility_pending']} | {counts['proved']} | "
                         f"{counts['proved_after_construction']} | {counts['timeouts']} | "
                         f"{counts['other_unproved']} | {wall} | {peak} |")
    lines.extend([
        "",
        "The table contains actual completed solves. Baseline proofs exclude those cases from "
        "the failure-focused proposer runs. Later policies may have different coverage in an incomplete archive. "
        "The following table restricts every policy to the same fully measured deduction failures "
        "within each domain.",
        "",
        "| Domain | Matched failures | Heuristics proved | mini proved | mini_long proved | mid proved |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for domain in DOMAINS:
        detail = summary["domains"][domain]
        counts = detail["matched_policies"]
        wins = "".join(f" {counts[p]['proved']} |" for p in POLICIES)
        lines.append(f"| {domain} | {len(detail['fully_matched_failure_cases'])} |" + wins)
    lines.extend([
        "",
        "## Matched proposer runs by deduction outcome",
        "",
        "Each row counts domain–problem pairs measured under all four proposer policies. "
        "The deduction outcome comes from the archived baseline for the same domain and problem. "
        "A positive proposer counter confirms an invocation. A recorded zero confirms that "
        "deduction returned before invoking it. The solver omits partial counters when "
        "the watchdog stops a run, leaving proposer invocation unknown for those runs.",
        "",
        "| Deduction outcome | Policy | Matched runs | Depth-zero proofs | Proofs after construction | "
        "Proposer invoked | Recorded zero calls | Watchdog limit without counters | Other missing counters |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for stop, group in summary["matched_proposers_by_baseline_outcome"].items():
        if not group["domain_cases"]:
            continue
        for policy, counts in group["policies"].items():
            lines.append(
                f"| {stop} | {policy} | {counts['measured']} | {counts['proved_depth_zero']} | "
                f"{counts['proved_after_construction']} | {counts['reported_invocation']} | "
                f"{counts['reported_no_invocation']} | {counts['watchdog_without_counters']} | "
                f"{counts['other_missing_counters']} |"
            )
    lines.extend([
        "",
        "## Additional measurements on deduction winners",
        "",
        "| Domain | Baseline proofs | Heuristics measured | mini measured | mini_long measured | mid measured |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for domain in DOMAINS:
        detail = summary["domains"][domain]
        counts = detail["winner_followup_policies"]
        coverage = "".join(f" {counts[p]['measured']} |" for p in POLICIES)
        lines.append(f"| {domain} | {detail['baseline_proofs_excluded_from_failure_protocol']} |" + coverage)
    cpus = ",".join(map(str, plan["runtime"]["eligible_cpus"]))
    lines.extend([
        "",
        "The search budget is 60 seconds after loading, with a 120-second load cap and a 2,048 MiB "
        "memory limit per solve. Median wall time includes loading. Geometry and Python hash seeds "
        f"are both zero. The archived eligible CPU pool is {cpus}, with one logical CPU and one computational "
        "thread per active solve. Hash-ranked historical Yuclid strata were interleaved, with domain "
        "and proposer order rotated across cases. Other workloads and host performance can affect "
        "wall-clock outcomes.",
        "",
        "[Inputs and environment fingerprints](inputs.json) · [Machine-readable results](summary.json) · "
        "[Per-solve records](records/) · [Earlier four-case trial](../compare-light/README.md)",
        "",
        "## Reproduce or resume",
        "",
        "Activate the project environment from a checkout matching the source fingerprints in "
        "inputs.json. Choose an output directory and "
        "a comma-separated set of available logical CPUs. Reuse the same directory and choose CPUs "
        "within its archived eligible pool to resume. Each row records its actual CPU. "
        "The optional cutoff stops launching jobs while completed cells are saved. "
        "Use `--deduction-only` to finish the baseline phase by itself. "
        "Use `--proposer-prefix N` to measure proposer policies only on the first N cases in "
        "the archived order after completing deduction. "
        "Add `--full-grid` to also measure the four policies on baseline winners after completing "
        "the failure-focused protocol.",
        "",
        "```sh",
        "export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1",
        'output=$(mktemp -d)',
        'python -m bench.compare_full run "$output" --cpus 4,5,6,7,8,9',
        'python -m bench.compare_full summary "$output"',
        'python -m bench.compare_full check "$output"',
        "```",
    ])
    return "\n".join(lines) + "\n"


def publish(output, check=False):
    plan = read_json(output / "inputs.json")
    _, _, current = files_and_plan()
    if any(plan.get(k) != value for k, value in current.items()):
        raise ValueError("The study input fingerprints differ from the source files")
    rows = read_records(output, plan)
    summary = summarize(plan, rows)
    text = report(plan, summary)
    if check:
        if read_json(output / "summary.json") != summary or (output / "README.md").read_text() != text:
            raise ValueError("The published summary differs from the verified raw records")
    else:
        write_json(output / "summary.json", summary)
        path = output / "README.md"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(text)
        temporary.replace(path)
    grid, protocol = summary["grid"], summary["failure_protocol"]
    print(f"{protocol['measured']}/{protocol['known_eligible']} known eligible standard measurements, "
          f"{protocol['eligibility_pending']} proposer eligibility decisions pending, "
          f"{grid['measured']}/{grid['expected']} actual measurements in the optional all-policy grid")


def parse_cutoff(text):
    cutoff = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if cutoff.tzinfo is None:
        raise argparse.ArgumentTypeError("Use a cutoff with a UTC offset or the Z suffix")
    return cutoff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "summary", "check"))
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--cpus", default="4,5,6,7,8,9")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--full-grid", action="store_true",
                       help="After the failure protocol, also run proposers on deduction winners")
    scope.add_argument("--deduction-only", action="store_true",
                       help="Run the deduction controls without proposer follow-ups")
    scope.add_argument("--proposer-prefix", metavar="N", type=int,
                       help="After deduction, run proposers on baseline failures in the first N cases")
    parser.add_argument("--stop-at", type=parse_cutoff, help="Stop starting jobs at this timestamp")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.command == "run":
        run(output, {int(item) for item in args.cpus.split(",")}, args.stop_at,
            full_grid=args.full_grid, deduction_only=args.deduction_only,
            proposer_prefix=args.proposer_prefix)
    else:
        publish(output, check=args.command == "check")


if __name__ == "__main__":
    main()
