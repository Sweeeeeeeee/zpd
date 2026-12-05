"""Render the frozen paired deduction results with corrected official problem labels."""
import csv
import json
from html import escape
from urllib.parse import quote

from bench.latvia.paired_ar import CONFIGS, records
from bench.latvia.paired_results import outcome
from bench.latvia.proof_catalog import anchor, catalog

COMPETITIONS = {"national": "Valsts olimpiāde", "regional": "Novada olimpiāde", "open": "Atklātā olimpiāde",
                "school": "Sagatavošanās olimpiāde"}
LABELS = {"proved": "Iegūta izdruka", "saturated": "Secinājumi izsmelti",
          "timeouts": "Laika limits", "errors": "Risinātāja kļūda"}


def problem_labels(root):
    with (root / "problems/latvia/geometry_translated/working_set.csv").open(newline="") as stream:
        selection = {r["id"]: r for r in csv.DictReader(stream)}
    with (root / "problems/latvia/index.csv").open(newline="") as stream:
        sources = {r["id"]: r for r in csv.DictReader(stream)}
    labels = {}
    for name, selected in selection.items():
        path = selected["path"]
        key = "latvia/" + path.removeprefix("problems/latvia/geometry/").removesuffix(".md")
        source = sources[key]
        group = source["competition"]
        if group == "tst":
            competition = "Atlase uz «Baltijas ceļu»" if "_bw/" in key else "Atlase uz IMO"
        else:
            competition = COMPETITIONS[group]
        parts = [competition, source["season"]]
        if source["day"]:
            parts.append("papildkārta" if source["day"] == "extra" else source["day"] + ". diena")
        if source["grade"]:
            parts.append(source["grade"].replace("-", "–") + ". klase")
        parts.append(source["problem"] + ". uzdevums")
        labels[name] = (" · ".join(parts), "problems/latvia/" + source["path"])
    return labels


def render_cases(root, passed_drawings, *, labels=None, proofs=None):
    research = root / "results/latvia-domains"
    if labels is None:
        labels = problem_labels(root)
    if proofs is None:
        audit = (research / "paired-ar/ar-steps.jsonl").read_text().splitlines()
        proofs, _ = catalog(research / "full-deduction.jsonl", [json.loads(line) for line in audit])
    on = records(research / "full-deduction.jsonl", CONFIGS[0])
    off = records(research / "paired-ar/original-full_no_ar-deduction.jsonl", CONFIGS[1])
    if set(on) != set(off) or set(on) != set(passed_drawings):
        raise ValueError("The deduction and drawing records have different problem sets")
    rows = []
    for name, row in on.items():
        label, path = labels[name]
        result = outcome(row)
        step_link = "—"
        if row["solved"]:
            steps = len(proofs[name]["steps"])
            step_link = f'<a href="#{escape(anchor(name))}" aria-label="{escape(label)}. Skatīt pierādījumu ({steps} soļi)">{steps}</a>'
        elapsed = f'{row["wall_time"]:.1f}'.replace(".", ",")
        rows.append(
            f'<tr data-outcome="{result}"><th scope="row"><a href="https://github.com/Sweeeeeeeee/zpd/blob/main/{quote(path)}" data-local="../../{quote(path)}">'
            f'{escape(label)}</a></th><td>{LABELS[result]}</td><td>{LABELS[outcome(off[name])]}</td>'
            f'<td>{step_link}</td><td>{elapsed}</td><td>{row["peak_memory_mb"]:.0f}</td><td>{passed_drawings[name]}</td></tr>'
        )
    return "\n".join(rows)
