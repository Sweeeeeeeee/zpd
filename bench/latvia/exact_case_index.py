"""Join the three completed diagnostics for every historically unproved contest ID."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from bench.latvia.translation_status import ROOT

STUDY = ROOT / "results/latvia-domains"
OUTPUT = STUDY / "exact-coordinates"
NOTES = ("extra-proofs.md", "bisector-notes.md", "angle-notes.md", "tst-notes.md",
         "imo-selection-2024-day2.md", "tst-2024-imo-d3.md", "tst-2025-bw.md")


def case_index():
    residuals = json.loads((OUTPUT / "residuals.json").read_text())["cases"]
    builders = json.loads((STUDY / "followup_drawing_seeds/results.json").read_text())["seed_zero"]
    attempts = {r["name"]: r["attempts"] for r in builders}
    outcomes = [json.loads(line) for line in (STUDY / "failure-audit/problem-outcomes.jsonl").read_text().splitlines()]
    unproved = {r["name"]: r for r in outcomes if "proved" not in (*r["original"].values(), *r["merge_retry"].values())}
    names = [r["name"] for r in residuals]
    if set(names) != set(unproved) or set(names) != set(attempts) or len(names) != len(set(names)):
        raise ValueError("The coordinate, builder and historical selections disagree")
    notes = {}
    for file in NOTES:
        for rel in set(re.findall(r"geometry_translated/([^ )\n]+?)\.txt", (OUTPUT / file).read_text())):
            name = "latvia/" + rel
            if name in notes:
                raise ValueError(f"Multiple hand derivation records for {name}")
            notes[name] = file
    if set(notes) != {r["name"] for r in residuals if r["outcome"] != "identity"}:
        raise ValueError("Every entry outside the coordinate verifier must have a hand analysis")
    lines = [
        "# Evidence for each unproved Latvian contest entry", "",
        "Each row pairs its 18 original solver outcomes with the number of construction attempts "
        "at seed zero and an independent geometric analysis. The third column gives the number "
        "of selected line-merge retries. No entry in this table received a proof transcript in "
        "either historical run. Case-specific arguments state the nondegeneracy, construction "
        "branch or source restrictions they require. A mathematical derivation identifies a "
        "route to the goal. The counts describe why the actual search processes stopped.", "",
        "Original outcomes are shown as wall-time limit / deduction exhausted / depth limit / "
        "line-merge exception. Their sum is 18 on every row. The count at seed zero includes "
        "the final successful attempt. [Original records](../completed/) · "
        "[Builder measurements](../followup_drawing_seeds/) · [Methods and worked examples](README.md)", "",
        "| Contest ID and formalization | Original outcomes | Retries | Attempts at seed 0 | Geometric evidence |",
        "|---|---:|---:|---:|---|",
    ]
    for r in residuals:
        name = r["name"]
        source = unproved[name]
        counts = Counter(source["original"].values())
        stages = ("wall_time_limit", "deduction_exhausted", "depth_limited", "line_merge_error")
        if sum(counts.values()) != 18 or set(counts) - set(stages) or attempts[name][-1] != "accepted":
            raise ValueError(f"Unexpected original outcomes or failed seed-zero construction for {name}")
        if r["formalization_sha256"] != source["formalization_sha256"]:
            raise ValueError(f"Input changed: {name}")
        rel = name.removeprefix("latvia/")
        evidence = "[Exact residuals](residuals.json)" if name not in notes else f"[Hand argument]({notes[name]})"
        measure = " / ".join(str(counts[s]) for s in stages)
        formal = f"[{rel}](../../../problems/latvia/geometry_translated/{rel}.txt)"
        lines.append(f"| {formal} | {measure} | {len(source['merge_retry'])} | {len(attempts[name])} | {evidence} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(case_index())
