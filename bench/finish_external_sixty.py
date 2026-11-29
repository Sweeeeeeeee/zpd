"""Reconcile the project roadmap and narrative after the frozen 60-case grid finishes."""

from datetime import datetime
import re
from zoneinfo import ZoneInfo

from bench.report_external_sixty import LOCAL, ROOT, local_rows, read


def replace_paragraph(text, prefix, replacement):
    paragraphs = text.split("\n\n")
    positions = [i for i, paragraph in enumerate(paragraphs) if paragraph.startswith(prefix)]
    if len(positions) != 1:
        raise ValueError(f"Expected one paragraph starting with {prefix!r}")
    paragraphs[positions[0]] = replacement
    return "\n\n".join(paragraphs)


def completed_documents(root, controls, attempts, winners, date):
    docs = {name: (root / name).read_text() for name in ("README.md", "docs/tasks.md", "claude/STATE.md", "docs/rezultati.md")}
    finding = (f"The sixty-problem local extension completed all {controls} deduction controls and all {attempts} eligible model attempts. "
               f"The six external models produced {winners} proofs after adding a point. ")
    for name in ("README.md", "docs/tasks.md", "claude/STATE.md"):
        docs[name], count = re.subn(r"The sixty-problem local extension (?:measured|completed).*?(?=The hosted (?:archives|studies))",
                                    lambda _: finding, docs[name], count=1)
        if count != 1:
            raise ValueError(f"Missing local benchmark paragraph in {name}")
    path = "docs/tasks.md"
    s = docs[path].replace("- [ ] 8.4.", "- [x] 8.4.")
    if s.count("- [x] 8.4.") != 1:
        raise ValueError("External comparison milestone missing")
    flags = re.findall(r"^- \[([ x])\] (\d+(?:\.\d+)?[a-z]?)\.", s, re.M)
    done = sum(flag == "x" for flag, _ in flags)
    pending = [num for flag, num in flags if flag != "x"]
    labels = {"7.4":"joint pilot review", "7.5":"independent translation review", "10.5":"unresolved causes of historical solver failures"}
    if len(flags) != 39 or set(pending) - labels.keys():
        raise ValueError("Roadmap structure changed; review the new milestones")
    remaining = ", ".join(f"{labels[n]} ({n})" for n in pending)
    s = re.sub(r"^## Progress on [^\n]+", f"## Progress on {date}", s, count=1, flags=re.M)
    s = replace_paragraph(s, "**", f"**{done} of {len(flags)} milestones are complete ({100*done/len(flags):.1f}%).** Each original numbered milestone carries equal weight.")
    s = replace_paragraph(s, "The " + ("four remaining milestones" if "The four remaining milestones" in s else "remaining milestones"),
                          f"The remaining milestones cover {remaining}. [Human review](human_review.md) · [Failure evidence](../results/latvia-domains/failure-audit/attribution.md)")
    timing = "The full six-model CPU comparison is complete. [Measured outcomes and timings](../results/compare-external/jgex-sixty/)"
    s = replace_paragraph(s, "At the 29 November cutoff" if "At the 29 November cutoff" in s else "The full six-model CPU comparison", timing)
    stages = root / "results/latvia-domains/original-input-stages/summary.json"
    if stages.is_file():
        r = read(stages)
        if len(r["cases"]) != 43:
            raise ValueError("Original-figure stage audit incomplete")
        if "[Original-figure stage audit]" not in s:
            s += f"\n[Original-figure stage audit](../results/latvia-domains/original-input-stages/). All 43 historical nonwins were replayed on the original figure. In {r['matching']} cases the archived and repeated full-rule runs had the same stopping category.\n"
    docs[path] = s
    s = replace_paragraph(docs["claude/STATE.md"], "Updated ", f"Updated {date}. The original roadmap has {done} of {len(flags)} milestones complete. Remaining work covers {remaining}. [Roadmap](../docs/tasks.md) · [Review workflow](../docs/human_review.md)")
    docs["claude/STATE.md"] = replace_paragraph(s, "The remaining 703" if "The remaining 703" in s else "The full six-model CPU comparison", timing)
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
