import json
import pytest

from bench.finish_external_sixty import completed_documents


SNAPSHOT = (
    "The sixty-problem local extension measured all 180 deduction controls and 275 of 978 eligible model attempts. "
    "Deduction produced 17 proofs. The measured model attempts produced 0 additional proofs after adding a point. "
    "Across the verified CPU archives and the local run, 521 distinct conditions on the local eligibility list have at least one measurement. "
    "The hosted studies recorded 265 SmolLM2 and 88 GenesisGeo attempts."
)
REVIEW_CAVEAT = "The project records AI review decisions. The independent human validation sample remains unobserved."


def write_documents(root, documents):
    for name, contents in documents.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)


@pytest.mark.parametrize("review_complete, expected, percent", [(False, "36 of 39", "92.3"), (True, "38 of 39", "97.4")])
def test_finalize_only_closes_the_grid(tmp_path, review_complete, expected, percent):
    review_mark = "x" if review_complete else " "
    open_items = (
        "The two remaining milestones are the external model comparison (8.4) and failure attribution (10.5)."
        if review_complete else
        "The four remaining milestones are joint review (7.4), source review (7.5), the comparison (8.4) and failure attribution (10.5)."
    )
    review_lines = [
        f"- [{review_mark}] 7.4. Recorded pilot review decision.",
        f"- [{review_mark}] 7.5. Recorded translation review decision.",
    ]
    completed_lines = [f"- [x] 1.{i}. Already complete." for i in range(1, 36)]
    tasks = [
        "# Tasks\n\n## Progress on 29 November 2026",
        "**37 of 39 milestones are complete (94.9%).** Each item carries equal weight." if review_complete else
        "**35 of 39 milestones are complete (89.7%). Four remain open (10.3%).** Each item carries equal weight.",
        f"{open_items} {REVIEW_CAVEAT} [Review](human_review.md)",
        "At the 29 November cutoff, the local six-model benchmark had 703 of 978 eligible attempts left. "
        "Its 203 newly saved attempts after the four-case pilot arrived at about 87.5 per hour, including pauses. "
        "At that pace the remaining local run would take about eight more compute hours. "
        "Independent review and unresolved solver failure causes have no measured completion time. "
        "[Local coverage and per-model outcomes](../results/compare-external/jgex-sixty/)",
        "\n".join([*completed_lines, *review_lines, f"- [ ] 8.4. {SNAPSHOT}", "- [ ] 10.5. Attribute historical failures."]),
    ]
    state = [
        "# Project state",
        f"Updated 29 November 2026. The original roadmap counts {37 if review_complete else 35} of 39 top-level milestones complete. "
        f"{open_items} {REVIEW_CAVEAT} [Roadmap](../docs/tasks.md)",
        "The remaining 703 eligible local model attempts represented about eight compute hours at the observed 87.5 attempts/hour. "
        "The overnight run resumed at 17:52 Riga time. A separate single-core replay is tracing the historical solver on all 43 original figures. "
        "The two milestones requiring human judgments and the unresolved historical causes have no measured finish time. "
        f"{REVIEW_CAVEAT}",
        SNAPSHOT,
    ]
    fixture = {
        "README.md": SNAPSHOT + " Keep the conclusion about AI validation.\n",
        "docs/tasks.md": "\n\n".join(tasks) + "\n",
        "claude/STATE.md": "\n\n".join(state) + "\n",
        "docs/rezultati.md": "Ārējo modeļu 60 JGEX uzdevumu izlasē pabeidza 275 mēģinājumus. Kaggle CPU vidē atsevišķi veica 265 mēģinājumus.\n",
        "results/latvia-domains/original-input-stages/summary.json": json.dumps({"cases": [None] * 43, "matching": 39}),
    }
    write_documents(tmp_path, fixture)

    final = completed_documents(tmp_path, 180, 978, 2, "30 November 2026")
    roadmap = final["docs/tasks.md"]
    assert f"**{expected} milestones are complete ({percent}%).**" in roadmap
    assert f"The original roadmap has {expected} milestones complete." in final["claude/STATE.md"]
    if review_complete:
        assert "The remaining milestone is unresolved causes of historical solver failures (10.5)." in roadmap
        assert "joint pilot review (7.4)" not in roadmap
    else:
        assert "joint pilot review (7.4)" in roadmap
    for line in review_lines + completed_lines + ["- [ ] 10.5. Attribute historical failures."]:
        assert line in roadmap.splitlines()
    assert roadmap.count("- [x] 8.4.") == 1
    for name in ("docs/tasks.md", "claude/STATE.md"):
        assert REVIEW_CAVEAT in final[name]
        assert "eight compute hours" not in final[name]
        assert "have no measured finish time" not in final[name]
    assert "A separate single-core replay" in final["claude/STATE.md"]
    assert "The full six-model CPU comparison is complete." in roadmap
    assert "In 39 cases the archived and repeated full-rule runs had the same stopping category." in roadmap
    assert "Deduction produced 17 proofs." in final["README.md"]
    assert "The six external models produced 2 proofs" in final["README.md"]
    assert "Keep the conclusion about AI validation." in final["README.md"]
    assert final["docs/rezultati.md"].count("Kaggle CPU vidē atsevišķi veica 265 mēģinājumus.") == 1

    write_documents(tmp_path, final)
    assert completed_documents(tmp_path, 180, 978, 2, "30 November 2026") == final
