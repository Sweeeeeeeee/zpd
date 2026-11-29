"""Summarize actual outcomes in the first complete combined CPU snapshot."""
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from bench.report_external_sixty import CLOUD, DOMAINS, LOCAL, local_rows, read, report_rows, sha256
from bench.ss2_split_worker import save


BASE = LOCAL.parent / "ss2-split"


def source_rows():
    sources = {"original local": local_rows()}
    for tag in ("cpu-sixty", "cpu-large-sixty"):
        directory = CLOUD / tag
        records = {}
        for rel, digest in read(directory / "verification.json")["member_sha256"].items():
            domain = rel.split(".")[0]
            if domain not in DOMAINS:
                continue
            path = directory / rel
            if sha256(path) != digest:
                raise ValueError(f"Hosted archive changed: {path}")
            for row in report_rows(path):
                key = (domain, row["name"], row["policy"])
                if key in records:
                    raise ValueError(f"Duplicate {tag} record: {key}")
                records[key] = row
        sources[tag] = records
    for batch, directory in (("first", BASE), ("second", BASE / "second")):
        for lane in ("ss2", "x86"):
            records = {}
            for path in (directory / lane / "records").rglob("*.json"):
                raw = read(path)
                key = (raw["domain"], raw["name"], raw["policy"])
                records[key] = raw["result"]
            sources[f"{batch}-{lane}"] = records
    return sources


def main():
    snapshot = BASE / "first-full.json"
    first = read(snapshot)
    sources = source_rows()
    groups = {}
    seen = set()
    for domain, name, policy, source in first["cells"]:
        key = (domain, name, policy)
        if policy == "ddar" or key in seen:
            raise ValueError(f"Unexpected snapshot condition: {key}")
        seen.add(key)
        records = sources[source]
        row, control = records[key], records[domain, name, "ddar"]
        solved = bool(row["solved"])
        if solved != bool(row["proof"]) or solved == bool(row["failure_reason"]):
            raise ValueError(f"Inconsistent result: {key}")
        counts = groups.setdefault(source, Counter())
        counts["attempts"] += 1
        counts["returned_proofs"] += solved
        counts["depth_zero_proofs"] += solved and row["depth"] == 0 and not row["aux"]
        counts["proofs_with_added_construction"] += solved and bool(row["aux"])
        counts["added_construction_after_unsolved_control"] += solved and bool(row["aux"]) and not control["solved"]
    models = set(read(LOCAL / "inputs.json")["configs"]["full"]) - {"ddar"}
    eligible = {(domain, name, model)
                for (domain, name, policy), control in sources["original local"].items()
                if policy == "ddar" and not control["solved"] for model in models}
    if seen != eligible or len(seen) != first["summary"]["unique_measured"]:
        raise ValueError("The first-coverage ledger is incomplete")
    if {name: c["attempts"] for name, c in groups.items()} != first["summary"]["source_counts"]:
        raise ValueError("Counts differ from the first snapshot")
    payload = dict(first_full_sha256=sha256(snapshot), utc=first["summary"]["utc"],
                   attempts=len(seen), by_source=groups)
    observed = datetime.fromisoformat(payload["utc"]).astimezone(ZoneInfo("Europe/Riga"))
    lines = ["# Outcomes at first complete CPU coverage", "",
             f"At {observed:%Y-%m-%d %H:%M %Z} every one of the {len(seen)} eligible conditions had a measured outcome. The original local run had completed {first['summary']['local_measured']} of its 978 attempts at that observation. Each condition below uses the host selected by the [frozen first-coverage ledger](first-full.json).",
             "", "| Source | Attempts | Returned proofs | Depth-zero proofs | Proofs with an added construction | Added-construction proofs after an unsuccessful same-host control |",
             "|---|---:|---:|---:|---:|---:|"]
    for name, c in groups.items():
        lines.append(f"| {name} | {c['attempts']} | {c['returned_proofs']} | {c['depth_zero_proofs']} | {c['proofs_with_added_construction']} | {c['added_construction_after_unsolved_control']} |")
    explanation = "A depth-zero proof is obtained by the model run’s initial deduction step. The prover can return such a proof on a later attempt even if its corresponding earlier control timed out. The table reports outcomes by source because hosts and runtime conditions differed. [Machine-readable counts](first-outcomes.json) · [Protocol](protocol.md)"
    with_aux = sum(g["proofs_with_added_construction"] for g in groups.values())
    at_root = sum(g["depth_zero_proofs"] for g in groups.values())
    if sum(g["returned_proofs"] for g in groups.values()) != with_aux + at_root:
        raise ValueError("A returned proof has an unclassified construction history")
    gains = sum(g["added_construction_after_unsolved_control"] for g in groups.values())
    lines.extend([f"| **All sources** | **{len(seen)}** | **{at_root + with_aux}** | **{at_root}** | **{with_aux}** | **{gains}** |", "", explanation])
    paper = (
        "Apvienojot vietējos, Kaggle un Arm servera rezultātus, "
        f"visām {len(seen)} iepriekš noteiktajām konfigurācijām ieguva vismaz vienu mērījumu. "
        f"Pirmajā pilnajā apkopojumā {at_root} mēģinājumos pierādījumu deva sākotnējā dedukcija. "
        + (f"Pēc palīgkonstrukcijas pievienošanas pierādījumu ieguva vēl {with_aux} mēģinājumos." if with_aux
           else "Pēc palīgkonstrukcijas pievienošanas pierādījumu neieguva nevienā mēģinājumā.")
    )
    save(BASE / "first-outcomes.json", payload)
    (BASE.parents[2] / "zpd_darbs/tables/external_combined.tex").write_text(paper + "\n")
    (BASE / "first-outcomes.md").write_text("\n".join(lines) + "\n")
    return payload


if __name__ == "__main__":
    main()
