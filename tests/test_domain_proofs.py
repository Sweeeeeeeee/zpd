from hashlib import sha256
import json

import pytest

from bench.latvia.domain_proofs import ROOT, analyze, index_proof
from bench.latvia import attribution_index


def test_every_displayed_failure_row_names_its_contest_case(tmp_path, monkeypatch):
    history = "problem-outcomes.jsonl"
    (tmp_path / history).write_bytes((attribution_index.AUDIT / history).read_bytes())
    monkeypatch.setattr(attribution_index, "AUDIT", tmp_path)
    attribution_index.main()
    expected = sorted(json.loads((tmp_path / "attribution.json").read_text())["cases"])
    lines = (tmp_path / "attribution.md").read_text().splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("| Contest ID"))
    labels = [line.split("|")[1].strip().removeprefix("[").split("]")[0]
              for line in lines[header + 2:] if line.startswith("|")]
    assert ["latvia/" + label for label in labels] == expected


@pytest.fixture(scope="module")
def archive():
    return analyze(ROOT)


def test_catalog_reports_original_and_revised_solutions_separately(archive):
    summary, proofs = archive
    assert (summary["problems"], summary["original_runs"], summary["targeted_retries"]) == (65, 1170, 190)
    assert summary["distinct_formalizations"] == 64 and len(summary["repeated_formalizations"]) == 1
    assert (summary["original_proofs"], summary["original_winners"], summary["revised_proofs"]) == (136, 21, 3)
    assert summary["additional_winners"] == ["latvia/national/2024-25_75/grade09/p2"]
    assert len(proofs) == 139
    assert len({(p["version"], p["configuration"], p["name"]) for p in proofs}) == 139
    assert len(summary["comparisons"]) == 27
    assert all(c["matched_cases"] == sum(t["cases"] for t in c["transitions"]) == 65
               for c in summary["comparisons"])

    revised = [p for p in proofs if p["version"] == "revised"]
    for proof in revised:
        assert proof["numbered_deductions"] == 8
        assert proof["direct_consequences"] == 2
        assert sum(proof["rules_in_proof"].values()) == 6
        assert proof["longest_cited_chain"] is None


def test_catalog_preserves_archived_proof_sources_and_auxiliary_attribution(archive):
    summary, proofs = archive
    documents = {path: (ROOT / path).read_text(encoding="utf-8").splitlines()
                 for path in {p["source"]["path"] for p in proofs}}
    for proof in proofs:
        source = proof["source"]
        row = json.loads(documents[source["path"]][source["line"] - 1])
        assert (row["name"], row["config"]) == (proof["name"], proof["configuration"])
        encoded = (json.dumps(row, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        assert sha256(encoded).hexdigest() == source["record_sha256"]
        assert sha256(row["proof"].encode("utf-8")).hexdigest() == proof["transcript_sha256"]
        assert proof["search_elapsed_seconds"] == pytest.approx(row["wall_time"] - row["load_time"], abs=0.001)
        assert proof["peak_memory_mib"] == row["peak_memory_mb"]
    points = [(p["configuration"], p["auxiliary"][0]["source"], p["numbered_deductions"])
              for p in proofs if p["auxiliary"]]
    assert points == [("circles-heuristics", "heuristics", 11), ("circles-combined", "heuristics", 11),
                      ("circles-combined", "transformer", 16)]
    assert all(sha256(f["newclid"].encode("utf-8")).hexdigest() == f["sha256"]
               for f in summary["formalizations"].values())


def test_matched_rule_and_ar_comparisons_retain_timeouts_and_changed_proofs(archive):
    summary, _ = archive
    by_pair = {(c["left"], c["right"]): c for c in summary["comparisons"]}
    circles = by_pair["full-deduction", "circles-deduction"]
    assert (circles["proved_in_both"], circles["proved_only_left"], circles["proved_only_right"]) == (9, 11, 1)
    assert circles["same_numbered_proof"] == 8
    tangent = circles["cases_with_a_proof"]["latvia/tst/2021_bw/p9"]
    assert (tangent["left_outcome"], tangent["right_outcome"], tangent["right_deductions"]) == ("time_limit", "proved", 16)
    assert tangent["same_numbered_proof"] is None

    reduced = by_pair["full-deduction", "no_similarity-deduction"]
    hexagon = reduced["cases_with_a_proof"]["latvia/open/2021-22_47/grade09/p3"]
    assert hexagon["left_rules_disabled_at_right"] == ["r34", "r52"]
    assert (hexagon["left_deductions"], hexagon["right_deductions"]) == (7, 5)
    assert hexagon["same_numbered_proof"] is False

    ar = [c for c in summary["comparisons"] if c["kind"] == "algebraic_reasoning"]
    assert sum(c["proved_only_left"] for c in ar) == 136
    assert sum(c["matched_cases"] for c in ar) == 585
    assert all(c["proved_only_right"] == c["proved_in_both"] == 0 for c in ar)
    assert all(c["wins"] == c["using_ar"] for c in summary["configurations"].values())


def test_index_rejects_disallowed_proof_rules_before_parsing():
    bad = {"name": "a", "config": "circles_no_ar-deduction", "rules_in_proof": {"AR:angle": 1}}
    with pytest.raises(ValueError, match="outside the frozen setting"):
        index_proof(bad, {"circles_no_ar": set()}, ROOT, 1)
