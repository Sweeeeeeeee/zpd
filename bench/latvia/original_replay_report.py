"""Render verified stage and intervention counts on the same 43 historical figures."""
from collections import Counter
from pathlib import Path

from bench.latvia.python_midpoint_control import digest, read


def reports(domain: Path):
    source = domain / "original-input-stages/summary.json"
    if not source.is_file():
        return "", ""
    cohort = read(source)
    cases = cohort["cases"]
    if len(cases) != 43:
        raise ValueError("Incomplete original-figure replay")
    for name, row in cases.items():
        if digest(source.parent / "records" / (name + ".json")) != row["sha256"]:
            raise ValueError(f"Changed historical replay for {name}")
    timeouts = Counter(row["stage"] for row in cases.values() if row["replay"] == "wall_time_limit")
    dd = timeouts["deduction"]
    extraction = timeouts["extract_proof_dependencies"]
    en = [f"The 43 original figures were replayed. Of {sum(timeouts.values())} timeouts, {dd} occurred during deduction and {extraction} while extracting proof dependencies."]
    lv = [f"Atkārtojot pārbaudi 43 sākotnējās figūrās, laika limits tika sasniegts {sum(timeouts.values())} reizes, tostarp {dd} reizes dedukcijas laikā un {extraction} reizes pierādījuma soļu izgūšanas laikā."]
    for folder, stage in [("original-extraction", "extract_proof_dependencies"), ("original-budget-pairs", "deduction")]:
        path = domain / folder / "summary.json"
        if not path.is_file():
            continue
        result = read(path)
        selected = {k for k, row in cases.items() if row["replay"] == "wall_time_limit" and row["stage"] == stage}
        if selected != set(result["cases"]) or result["eligible"] != len(selected):
            raise ValueError(f"Unexpected cohort for {folder}")
        if folder == "original-extraction":
            count = sum(row["all_goals"] for row in result["cases"].values())
            if count != result["all_goals_reconstructed"]:
                raise ValueError("Inconsistent goal reconstruction count")
            en.append(f"A separate inspection captured {result['complete_graphs']} complete goal graphs and reconstructed every goal on {count} original figures.")
            lv.append(f"Atsevišķā pārbaudē ieguva {result['complete_graphs']} pilnus pamatojumu grafus un {count} figūrām atjaunoja visu mērķu pamatojumu.")
        else:
            gains = {k for k, row in result["cases"].items() if row["reproduced"]}
            if gains != set(result["reproduced"]):
                raise ValueError("Inconsistent replicated time-budget gains")
            en.append(f"In {len(selected)} paired trials, increasing the time budget from 60 to 600 seconds yielded a transcript only in the longer arm on both repetitions for {len(gains)} figures.")
            lv.append(f"No {len(selected)} salīdzinātajām figūrām {len(gains)} abos atkārtojumos izdruku ieguva tikai ar 600~s budžetu.")
    return " ".join(en), " ".join(lv)


def case_index(domain: Path):
    source = domain / "original-input-stages/summary.json"
    if not source.is_file():
        return
    from bench.latvia.release_failures import links
    final_details = links(domain)
    stage_rows = read(source)["cases"]
    summaries = {}
    for study in ("original-extraction", "original-budget-pairs"):
        path = domain / study / "summary.json"
        summaries[study] = read(path)["cases"] if path.is_file() else {}
    lines = [
        "# Follow-up evidence on the 43 original figures", "",
        "The first two columns compare the archived full-rule run with the replay of the same input. "
        "Follow-up results appear after the corresponding selected cohort has finished and its records have been checked. "
        "A timeout records where execution stopped within the budget. A replicated time-budget recovery requires "
        "a returned transcript in both longer runs and neither shorter run. A reconstructed goal can still depend on drawing side conditions. "
        "[Stage audit](README.md) · [Time-budget protocol](../original-budget-pairs/protocol.md) · "
        "[Graph protocol](../original-extraction/protocol.md) · [Earlier case evidence](../failure-audit/attribution.md)", "",
        "| Contest item | Archived full deduction | Stage replay | Selected follow-up |",
        "|---|---|---|---|",
    ]
    for name, stage in stage_rows.items():
        stop = stage["replay"]
        label = stage["stage"]
        detail = "Outside both follow-up cohorts." if name not in final_details else ""
        if stop == "wall_time_limit" and label == "deduction":
            study = "original-budget-pairs"
            row = summaries[study].get(name)
            if row:
                short = row["arms"]["1-60"]["outcome"]
                long = row["arms"]["1-600"]["outcome"]
                repeat = "yes" if row["reproduced"] else "no"
                detail = f"[60 s {short}, 600 s {long}, replicated longer-budget gain {repeat}](../{study}/records/{name}/)"
            else:
                detail = "Selected for the 60/600-second comparison"
        if stop == "wall_time_limit" and label == "extract_proof_dependencies":
            study = "original-extraction"
            row = summaries[study].get(name)
            if row:
                status = row["extraction"] or row["outcome"]
                restored = "yes" if row["all_goals"] else "no"
                detail = f"[{status}, {row['cycles']} cyclic components, every goal reconstructed {restored}](../{study}/records/{name}.json)"
            else:
                detail = "Selected for goal-ancestor inspection"
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}.json) | {stage['archive']} | {stop} / {label} | {detail}{final_details.get(name, '')} |")
    (source.parent / "followups.md").write_text("\n".join(lines) + "\n")
