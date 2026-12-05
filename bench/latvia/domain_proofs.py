"""Catalog successful Latvian solves and match archived rule and AR comparisons."""

import argparse
from collections import Counter
from hashlib import sha256 as digest
from itertools import combinations
import json
from pathlib import Path
from statistics import median

from bench.latvia.ar_audit import audit_proof
from bench.latvia.domain_results import POLICIES
from bench.latvia.finalize import as_line, category
from bench.latvia.paired_ar import records
from bench.latvia.proof_catalog import GOAL, STEP, parse_proof
from bench.latvia.retry_merges import affected
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import DOMAINS, ROOT, sha256
from bench.latvia.translation_status import problem_line

ARCHIVE = Path("results/latvia-domains/completed")
PLAN = Path("results/latvia-domain-plan.json")
TRANSLATIONS = Path("problems/latvia/geometry_translated")
OUTPUT = Path("results/latvia-domains/domain-proofs")
SUFFIXES = ("", "_no_ar")
AR_RULES = {"AR:angle", "AR:ratio"}


def text_digest(text):
    return digest(text.encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def row_digest(row):
    """Hash the original runner's JSON representation, as in the retry archive."""
    return text_digest(json.dumps(row, indent=2, ensure_ascii=False) + "\n")


def load_study(root):
    folder = root / ARCHIVE
    plan = read_json(root / PLAN)
    original_path = folder / "original-inputs.json"
    revised_path = folder / "revised-inputs.json"
    original = read_json(original_path)
    revised = read_json(revised_path)
    if ({key: value for key, value in original.items() if key != "solver_sources"}
            != {key: value for key, value in revised.items() if key != "solver_sources"}):
        raise ValueError("Original and revised study inputs differ beyond solver sources")
    if sha256(root / PLAN) != original["configuration_manifest_sha256"]:
        raise ValueError("The configuration plan differs from the frozen study")

    names = set(original["problems"])
    formalizations = {}
    for name, checksum in sorted(original["problems"].items()):
        path = TRANSLATIONS / (name.removeprefix("latvia/") + ".txt")
        statement = problem_line(root / path)
        if not statement or text_digest(statement) != checksum:
            raise ValueError(f"Formalization differs from the frozen input for {name}")
        formalizations[name] = {"source": str(path), "sha256": checksum, "newclid": statement}

    settings = [domain + suffix for domain in DOMAINS for suffix in SUFFIXES]
    configs = [f"{setting}-{policy}" for setting in settings for policy in POLICIES]
    counts_path = folder / "summary.json"
    published = read_json(counts_path)
    if (set(plan["configs"]) != {config + ".json" for config in configs}
            or set(published["configurations"]) != set(configs)
            or published["problems"] != len(names) or published["runs"] != len(names) * len(configs)):
        raise ValueError("The published archive does not cover the frozen configuration grid")

    sources = [root / PLAN, original_path, revised_path, counts_path]
    rules = {}
    for setting in settings:
        relative = f"ddar/configs/domains/{setting}.json"
        path = root / relative
        if sha256(path) != plan["sources"][relative]:
            raise ValueError(f"Rule file differs from the frozen plan for {setting}")
        ruleset = read_json(path)
        if ruleset["ar"] != (not setting.endswith("_no_ar")):
            raise ValueError(f"Unexpected AR switch for {setting}")
        rules[setting] = set(ruleset["enabled_rules"])
        sources.append(path)
    for domain in DOMAINS:
        if rules[domain] != rules[domain + "_no_ar"]:
            raise ValueError(f"The AR switch also changes the rules in {domain}")

    originals = {}
    wins = set()
    for config in configs:
        path = folder / (config + ".jsonl")
        rows = records(path, config)
        if set(rows) != names:
            raise ValueError(f"Wrong frozen problem IDs for {config}")
        if Counter(map(category, rows.values())) != Counter(published["configurations"][config]["baseline"]):
            raise ValueError(f"Original outcome counts differ for {config}")
        wins.update(name for name, row in rows.items() if row["solved"])
        originals[config] = rows
        sources.append(path)
    if len(wins) != published["proved_by_any"]:
        raise ValueError("The number of distinct original winners differs from the archive summary")

    retries_path = folder / "retries.jsonl"
    retries = [json.loads(line) for line in retries_path.read_text(encoding="utf-8").splitlines()]
    retry_keys = {(row["config"], row["name"]) for row in retries}
    eligible = {(cfg, name) for cfg, rows in originals.items() for name, row in rows.items() if affected(row)}
    if retry_keys != eligible or len(retry_keys) != len(retries) or len(retries) != published["retried"]:
        raise ValueError("Missing, ineligible or duplicate revised retry records")
    for row in retries:
        if row_digest(originals[row["config"]][row["name"]]) != row["baseline_record_sha256"]:
            raise ValueError(f"Retry input digest differs for {row['config']}/{row['name']}")
    actual = Counter((row["config"], category(row)) for row in retries)
    expected = Counter({(cfg, result): count for cfg, rows in published["configurations"].items()
                        for result, count in rows["retries"].items()})
    if actual != expected:
        raise ValueError("Revised outcome counts differ from the published archive")
    sources.append(retries_path)
    source_hashes = {path.relative_to(root).as_posix(): sha256(path) for path in sources}
    return originals, retries, rules, formalizations, source_hashes


def revised_steps(row, targets, body, ar_checks):
    """Count revised transcript steps without assigning implicit premise references."""
    steps = {}
    counts = Counter()
    direct = 0
    ar_by_step = {str(check["step"]): check for check in ar_checks}
    for line in body.strip().splitlines():
        match = STEP.fullmatch(line)
        if not match:
            raise ValueError(f"Unrecognized revised proof step in {row['name']}: {line}")
        number, _, printed_rule, conclusion, key = match.groups()
        if int(number) != int(key) or key in steps:
            raise ValueError(f"Invalid revised proof step {key} in {row['name']}")
        steps[key] = conclusion
        if printed_rule == "Direct consequence":
            direct += 1
        elif printed_rule == "AR Deduction":
            check = ar_by_step.pop(key, None)
            if check is None or check["goal"] != conclusion:
                raise ValueError(f"Missing or inconsistent revised AR audit in {row['name']}, step {key}")
            counts[f"AR:{check['kind'].lower()}"] += 1
        else:
            counts[printed_rule.split(" ", 1)[0]] += 1

    goals = []
    for line in targets.strip().splitlines():
        match = GOAL.fullmatch(line)
        if not match or steps.get(match[2]) != match[1]:
            raise ValueError(f"Goal differs from its revised proof in {row['name']}")
        goals.append(match[1])
    if not goals or ar_by_step or dict(counts) != row["rules_in_proof"]:
        raise ValueError(f"Rule, audit or goal count mismatch in revised proof for {row['name']}")
    return goals, len(steps), direct


def index_proof(row, rules, path, line, *, revised=False):
    setting, policy = row["config"].rsplit("-", 1)
    allowed = rules[setting] | (AR_RULES if not setting.endswith("_no_ar") else set())
    if set(row["rules_in_proof"]) - allowed:
        raise ValueError(f"Proof cites rules outside the frozen setting for {row['name']}")
    if row["depth"] != len(row["aux"]) or (policy == "deduction" and row["aux"]):
        raise ValueError(f"Inconsistent search depth or auxiliary construction for {row['name']}")

    ar_checks = audit_proof(row)
    _, numbered_text = row["proof"].split("# Goals\n", 1)
    targets, body = numbered_text.partition("# Appendix:")[0].split("# Proof:", 1)
    if revised:
        goals, count, direct = revised_steps(row, targets, body, ar_checks)
        chain = None
        reachable = None
    else:
        indexed = parse_proof(row, ar_checks)
        conclusions = dict(indexed["initial"]) | {key: step["conclusion"] for key, step in indexed["steps"].items()}
        goals = [conclusions[key] for key in indexed["goals"]]
        count, direct = len(indexed["steps"]), 0
        chain, reachable = indexed["chain"], indexed["used_steps"]
    item = {
        "name": row["name"], "configuration": row["config"], "version": "revised" if revised else "original",
        "source": {"path": path.as_posix(), "line": line, "record_sha256": row_digest(row)},
        "goals": goals, "numbered_deductions": count, "direct_consequences": direct,
        "goal_reachable_deductions": reachable, "longest_cited_chain": chain,
        "rules_in_proof": dict(sorted(row["rules_in_proof"].items())),
        "ar_printed_equations": dict(sorted(Counter(check["outcome"] for check in ar_checks).items())),
        "transcript_sha256": text_digest(row["proof"]),
        "numbered_proof_sha256": text_digest(numbered_text.partition("# Appendix:")[0].strip()),
        "auxiliary": row["aux"], "depth": row["depth"],
        "elapsed_seconds": row["wall_time"], "loading_seconds": row["load_time"],
        "search_elapsed_seconds": round(row["wall_time"] - row["load_time"], 3),
        "cpu_seconds": row["cpu_time"], "peak_memory_mib": row["peak_memory_mb"],
    }
    if revised:
        item["source"]["original_record_sha256"] = row["baseline_record_sha256"]
    return item


def outcome(row):
    reason = row["failure_reason"]
    if reason == "DDAR saturated and no proposer tools are enabled":
        return "deduction_exhausted"
    if reason == "not solved within depth 1":
        return "depth_limit"
    if reason and reason.startswith("time limit"):
        return "time_limit"
    return category(row)


def pair_report(originals, indexed, left, right, kind, removed):
    cases = {}
    transitions = Counter()
    for name, first in sorted(originals[left].items()):
        second = originals[right][name]
        outcomes = outcome(first), outcome(second)
        transitions[outcomes] += 1
        a, b = indexed.get((left, name)), indexed.get((right, name))
        if not a and not b:
            continue
        matched = a is not None and b is not None
        cases[name] = {
            "left_outcome": outcomes[0], "right_outcome": outcomes[1],
            "left_rules_disabled_at_right": sorted(removed.intersection(first["rules_in_proof"])),
            "same_transcript": a["transcript_sha256"] == b["transcript_sha256"] if matched else None,
            "same_numbered_proof": a["numbered_proof_sha256"] == b["numbered_proof_sha256"] if matched else None,
            "left_deductions": a["numbered_deductions"] if a else None,
            "right_deductions": b["numbered_deductions"] if b else None,
        }
    return {
        "kind": kind, "left": left, "right": right, "disabled_rules": sorted(removed),
        "matched_cases": len(originals[left]), "proved_in_both": transitions["proved", "proved"],
        "proved_only_left": sum(n for (a, b), n in transitions.items() if a == "proved" and b != "proved"),
        "proved_only_right": sum(n for (a, b), n in transitions.items() if a != "proved" and b == "proved"),
        "same_numbered_proof": sum(case["same_numbered_proof"] is True for case in cases.values()),
        "transitions": [{"left": a, "right": b, "cases": n} for (a, b), n in sorted(transitions.items())],
        "cases_with_a_proof": cases,
    }


def describe_wins(proofs):
    return {
        "wins": len(proofs), "with_auxiliary": sum(bool(p["auxiliary"]) for p in proofs),
        "median_numbered_deductions": median(p["numbered_deductions"] for p in proofs) if proofs else None,
        "median_elapsed_seconds": round(median(p["elapsed_seconds"] for p in proofs), 4) if proofs else None,
        "median_peak_memory_mib": round(median(p["peak_memory_mib"] for p in proofs), 2) if proofs else None,
        "using_ar": sum(bool(set(p["rules_in_proof"]) & AR_RULES) for p in proofs),
    }


def analyze(root):
    originals, retries, rules, formalizations, sources = load_study(root)
    config_summary = {}
    original_index = {}
    for config, rows in originals.items():
        wins = []
        for line, row in enumerate(rows.values(), 1):
            if row["solved"]:
                item = index_proof(row, rules, ARCHIVE / (config + ".jsonl"), line)
                original_index[(config, row["name"])] = item
                wins.append(item)
        config_summary[config] = describe_wins(wins)
    revised_index = [index_proof(row, rules, ARCHIVE / "retries.jsonl", line, revised=True)
                     for line, row in enumerate(retries, 1) if row["solved"]]

    comparisons = []
    for policy in POLICIES:
        for domain in DOMAINS:
            comparisons.append(pair_report(originals, original_index, f"{domain}-{policy}",
                                           f"{domain}_no_ar-{policy}", "algebraic_reasoning", AR_RULES))
        for suffix in SUFFIXES:
            for broad, narrow in combinations(DOMAINS, 2):
                broad, narrow = broad + suffix, narrow + suffix
                if not rules[narrow] < rules[broad]:
                    raise ValueError(f"Expected a strictly nested rule set for {broad}/{narrow}")
                comparisons.append(pair_report(originals, original_index, f"{broad}-{policy}",
                                               f"{narrow}-{policy}", "rule_removal", rules[broad] - rules[narrow]))

    original_winners = {name for _, name in original_index}
    revised_winners = {item["name"] for item in revised_index}
    formalization_ids = {}
    for name, formalization in formalizations.items():
        formalization_ids.setdefault(formalization["sha256"], []).append(name)
    summary = {
        "problems": len(formalizations), "distinct_formalizations": len(formalization_ids),
        "repeated_formalizations": {checksum: names for checksum, names in formalization_ids.items() if len(names) > 1},
        "original_runs": sum(len(rows) for rows in originals.values()),
        "original_proofs": len(original_index), "original_winners": len(original_winners),
        "targeted_retries": len(retries), "revised_proofs": len(revised_index),
        "additional_winners": sorted(revised_winners - original_winners),
        "source_sha256": sources, "configurations": config_summary,
        "formalizations": formalizations, "comparisons": comparisons,
    }
    return summary, [*original_index.values(), *revised_index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=ROOT / OUTPUT)
    args = parser.parse_args()
    summary, proofs = analyze(ROOT)
    write_json(args.output / "summary.json", summary)
    temporary = args.output / "proofs.jsonl.tmp"
    temporary.write_text("".join(as_line(proof) for proof in proofs), encoding="utf-8")
    temporary.replace(args.output / "proofs.jsonl")
    print(f"Indexed {summary['original_proofs']} original and {summary['revised_proofs']} revised proofs. "
          f"Published {len(summary['comparisons'])} matched comparisons.")


if __name__ == "__main__":
    main()
