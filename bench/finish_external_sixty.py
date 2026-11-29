"""Reconcile the project roadmap and narrative after the frozen 60-case grid finishes."""

from datetime import datetime
import re
from zoneinfo import ZoneInfo

from bench.report_external_sixty import LOCAL, ROOT, local_rows, read


REMAINING_ITEMS = {
    "7.4": "joint pilot review",
    "7.5": "independent translation review",
    "10.5": "unresolved causes of historical solver failures",
}
COMPLETED_GRID = (
    "The full six-model CPU comparison is complete. "
    "[Measured outcomes and timings](../results/compare-external/jgex-sixty/)"
)


def replace_paragraph(text, prefix, replacement):
    paragraphs = text.split("\n\n")
    positions = [i for i, paragraph in enumerate(paragraphs) if paragraph.startswith(prefix)]
    if len(positions) != 1:
        raise ValueError(f"Expected one paragraph starting with {prefix!r}")
    paragraphs[positions[0]] = replacement
    return "\n\n".join(paragraphs)


def replace_once(text, pattern, replacement):
    text, count = re.subn(pattern, lambda _: replacement, text, flags=re.M)
    if count != 1:
        raise ValueError(f"Expected one match for {pattern!r}, found {count}")
    return text


def status_sentence(remaining):
    if not remaining:
        return "All roadmap milestones are complete."
    if len(remaining) == 1:
        return f"The remaining milestone is {remaining[0]}."
    return "The remaining milestones are " + ", ".join(remaining[:-1]) + " and " + remaining[-1] + "."


def close_roadmap_grid(text, date):
    text = replace_once(text, r"^- \[[ x]\] 8\.4\.", "- [x] 8.4.")
    flags = re.findall(r"^- \[([ x])\] (\d+(?:\.\d+)?[a-z]?)\.", text, re.M)
    if len({item for _, item in flags}) != len(flags):
        raise ValueError("Duplicate roadmap milestone")
    done = sum(flag == "x" for flag, _ in flags)
    remaining = [
        f"{REMAINING_ITEMS[item]} ({item})" if item in REMAINING_ITEMS else f"milestone {item}"
        for flag, item in flags if flag != "x"
    ]
    text = replace_once(text, r"^## Progress on [^\n]+", f"## Progress on {date}")
    text = replace_once(
        text, r"^\*\*\d+ of \d+ milestones are complete .*?\*\*",
        f"**{done} of {len(flags)} milestones are complete ({100*done/len(flags):.1f}%).**",
    )
    text = replace_once(
        text, r"^(?:The (?:\w+ )?remaining milestones? (?:are|is|cover)|All roadmap milestones are complete)[^\n]*?\.(?= |$)",
        status_sentence(remaining),
    )
    text = re.sub(
        r"^At the \d{1,2} \w+ cutoff, .*?At that pace [^\n.]+\. "
        r"(?:Independent review and unresolved solver failure causes have no measured completion time\. )?"
        r"\[Local coverage and per-model outcomes\]\(\.\./results/compare-external/jgex-sixty/\)",
        lambda _: COMPLETED_GRID, text, flags=re.M,
    )
    return text, done, len(flags), remaining


def update_state_summary(text, done, total, remaining, date):
    text = replace_once(
        text,
        r"^Updated \d{1,2} \w+ \d{4}\. The original roadmap (?:counts|has) \d+ of \d+ (?:top-level )?milestones complete\."
        r"(?: (?:Its open items are|Remaining work covers|The (?:\w+ )?remaining milestones? (?:are|is|cover))[^\n]*?\.(?= |$)"
        r"| All roadmap milestones are complete\.)?",
        f"Updated {date}. The original roadmap has {done} of {total} milestones complete. {status_sentence(remaining)}",
    )
    text = re.sub(
        r"^The remaining \d+ eligible local model attempts [^\n]*?attempts/hour(?: observed in this window)?\.",
        "The full six-model CPU comparison is complete.", text, flags=re.M,
    )
    for obsolete in (
        "The local report service waits for the completed matrix before verifying it and rebuilding both papers.",
        "This extrapolation includes pauses and depends on load and case order.",
        "The two milestones requiring human judgments and the unresolved historical causes have no measured finish time.",
    ):
        text = text.replace(" " + obsolete, "")
    return text


def completed_documents(root, controls, attempts, winners, date):
    docs = {name: (root / name).read_text() for name in ("README.md", "docs/tasks.md", "claude/STATE.md", "docs/rezultati.md")}

    def finding(match):
        return (
            f"The sixty-problem local extension completed all {controls} deduction controls and all {attempts} eligible model attempts. "
            + (match["deduction_result"] or "")
            + f"The six external models produced {winners} proofs after adding a point. "
        )

    for name in ("README.md", "docs/tasks.md", "claude/STATE.md"):
        docs[name], count = re.subn(
            r"The sixty-problem local extension (?:measured|completed) all \d+ deduction controls and (?:all \d+|\d+ of \d+) eligible model attempts\. "
            r"(?P<deduction_result>Deduction produced \d+ proofs\. )?"
            r"(?:The measured model attempts produced \d+ additional proofs|The six external models produced \d+ proofs) after adding a point\. "
            r"(?:Across the verified CPU archives and the local run, \d+ distinct conditions on the local eligibility list have at least one measurement\. )?",
            finding, docs[name],
        )
        if count != 1:
            raise ValueError(f"Missing local benchmark paragraph in {name}")
    path = "docs/tasks.md"
    s, done, total, remaining = close_roadmap_grid(docs[path], date)
    stages = root / "results/latvia-domains/original-input-stages/summary.json"
    if stages.is_file():
        r = read(stages)
        if len(r["cases"]) != 43:
            raise ValueError("Original-figure stage audit incomplete")
        if "[Original-figure stage audit]" not in s:
            s += f"\n[Original-figure stage audit](../results/latvia-domains/original-input-stages/). All 43 historical nonwins were replayed on the original figure. In {r['matching']} cases the archived and repeated full-rule runs had the same stopping category.\n"
    docs[path] = s
    docs["claude/STATE.md"] = update_state_summary(docs["claude/STATE.md"], done, total, remaining, date)
    path = "docs/rezultati.md"
    old = docs[path]
    start = "Ārējo modeļu 60 JGEX uzdevumu izlasē"
    paragraph = next(line for line in old.splitlines() if line.startswith(start))
    remote = paragraph[paragraph.index("Kaggle CPU vidē"):]
    docs[path] = replace_paragraph(old, start, f"{start} vietējā CPU vidē pabeidza visas {controls} dedukcijas kontroles un visus {attempts} paredzētos modeļu mēģinājumus. Ar pievienotu palīgpunktu izdruku ieguva {winners} mēģinājumos. {remote}")
    return docs


def main():
    rows = local_rows()
    control_rows = [r for (*_, model), r in rows.items() if model == "ddar"]
    model_rows = [r for (*_, model), r in rows.items() if model != "ddar"]
    expected = 6 * sum(not r["solved"] for r in control_rows)
    summary = read(LOCAL / "summary.json")
    if len(control_rows) != 180 or len(model_rows) != expected or summary["proposer_measured"] != expected or summary["eligible_proposer_cells_known"] != expected:
        raise ValueError("The verified local grid is still incomplete")
    winners = sum(bool(r["solved"] and r["aux"]) for r in model_rows)
    date = datetime.now(ZoneInfo("Europe/Riga")).strftime("%d %B %Y")
    for name, value in completed_documents(ROOT, len(control_rows), expected, winners, date).items():
        path = ROOT / name
        if path.read_text() != value:
            temp = path.with_suffix(path.suffix + ".tmp")
            temp.write_text(value)
            temp.replace(path)


if __name__ == "__main__":
    main()
