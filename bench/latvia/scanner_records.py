"""Compact, provenance-checked original scan records for the browser inspector."""
import hashlib
import json

from bench.latvia.ar_audit import appendix_steps
from bench.latvia.proof_catalog import parse_proof
from bench.latvia.scan import ROOT, accepted_cases
from bench.latvia.finalize import category
from ddar.domains import algebra_mode


def refuted_angle_input():
    """Identify the exact input for which the source's 60° condition was lost."""
    name = "latvia/open/2001-02_29/grade10/p4"
    evidence = ROOT / "results/latvia-domains/paired-ar/context-followup/construction-audit/results.json"
    audit = json.loads(evidence.read_text())
    if not any(not row["first_goal"] and not row["second_goal"]
               for row in audit["goal_blind_drawings"][name]["rows"]):
        raise ValueError("Arhīvā trūkst leņķa pretpiemēra")
    return name, audit["formalization_sha256"][name]


def trace_level(proof, auxiliary):
    """Classify the observed construction cost, independently of mathematical verification."""
    if not proof or not proof.strip():
        return None
    if not auxiliary:
        return 1
    # One proposal can introduce several points. Count the left sides of all clauses.
    points = set()
    for proposal in auxiliary:
        for clause in proposal["clauses"]:
            names, sep, definition = clause.partition("=")
            if not sep or not names.strip() or not definition.strip():
                raise ValueError(f"Nederīgs palīgkonstrukcijas pieraksts: {clause}")
            points.update(names.split())
    return 2 if len(points) == 1 else None


def trace_footprint(row):
    """Characterize only the numbered deductions in a trace with consistent references."""
    proof = row.get("proof")
    if proof is None or isinstance(proof, str) and not proof.strip():
        return None
    from ddar.rule_config import RULES_BY_ID

    try:
        counts = row["rules_in_proof"]
        if not isinstance(counts, dict) or any(type(n) is not int or n <= 0 for n in counts.values()):
            raise ValueError("Invalid rule counts in the solver record")
        indexed = parse_proof(row, appendix_steps(row))
        for step in indexed["steps"].values():
            label = step["rule"]
            if label in ("Direct consequence", "AR Deduction"):
                continue
            rule_id, _, name = label.partition(" ")
            if rule_id not in RULES_BY_ID or name != RULES_BY_ID[rule_id].description:
                raise ValueError(f"Unknown printed theorem {label!r}")
        counts = indexed["rules"]
        rules = {key: n for key, n in counts.items() if key in RULES_BY_ID}
        algebra = {mode: counts[key] for key, mode in (("AR:angle", "angles"), ("AR:ratio", "ratios"))
                   if key in counts}
        direct = sum(step["rule"] == "Direct consequence" for step in indexed["steps"].values())
        if sum(rules.values()) + sum(algebra.values()) + direct != len(indexed["steps"]):
            raise ValueError("Unidentified numbered step")
        # Ignore timing, numerical coordinates and the proposer name. Include the
        # constructed point, the goals, every cited step and its AR family.
        construction = [aux["clauses"] for aux in row["aux"]]
        numbered = proof.split("# Goals\n", 1)[1].partition("# Appendix:")[0].strip()
        families = [(key, step["audit"]["kind"]) for key, step in indexed["steps"].items()
                    if step["audit"]]
        signature = json.dumps([construction, numbered, families], ensure_ascii=False).encode()
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return {"status": "unknown", "reason": str(exc)}
    return {"status": "parsed", "steps": len(indexed["steps"]), "chain": indexed["chain"],
            "goal_steps": indexed["used_steps"], "rules": rules, "algebra": algebra,
            "direct": direct, "signature": hashlib.sha256(signature).hexdigest()}


def fits_domain(footprint, allowed_rules, ar_mode):
    """Do the printed rule IDs and AR families fit? This does not predict a new solve."""
    mode = algebra_mode(ar_mode)
    if not footprint or footprint["status"] != "parsed":
        return None
    enabled_ar = {"all": {"angles", "ratios"}, "none": set(),
                  "angles": {"angles"}, "ratios": {"ratios"}}[mode]
    return set(footprint["rules"]) <= set(allowed_rules) and set(footprint["algebra"]) <= enabled_ar


def browser_records(folder, labels):
    if not (folder / "summary.json").exists():
        return []
    frozen = json.loads((folder / "original-inputs.json").read_text())["problems"]
    inputs = accepted_cases()
    if {name: hashlib.sha256(text.encode()).hexdigest() for name, text in inputs.items()} != frozen:
        raise ValueError("Scanner inputs differ from the original measured formalizations")
    cases = {name: {"id": name, "label": labels[name][0], "input": text, "runs": {}}
             for name, text in sorted(inputs.items())}
    for config in json.loads((folder / "summary.json").read_text())["configurations"]:
        seen = set()
        for line in (folder / f"{config}.jsonl").read_text().splitlines():
            row = json.loads(line)
            name = row["name"]
            if name in seen or row["config"] != config:
                raise ValueError(f"Unexpected scanner row in {config}")
            seen.add(name)
            cases[name]["runs"][config] = {
                "outcome": category(row), "seconds": round(row["wall_time"], 2),
                "memory": round(row["peak_memory_mb"]), "reason": row["failure_reason"],
                "proof": row["proof"], "aux": row["aux"], "level": trace_level(row["proof"], row["aux"]),
                "footprint": trace_footprint(row),
            }
        if seen != cases.keys():
            raise ValueError(f"Incomplete scanner records in {config}")
    for case in cases.values():
        levels = {}
        for config, run in case["runs"].items():
            setting = config.rsplit("-", 1)[0]
            levels.setdefault(setting, [])
            level = run["level"]
            if level is not None:
                levels[setting].append(level)
        case["levels"] = {setting: min(found, default=None) for setting, found in levels.items()}
    return list(cases.values())
