import json

import pytest

from bench.publish import construction, score


def test_strict_match_preserves_point_and_argument_roles():
    gold = "x : coll a b x, perp x a b c"
    assert construction(gold) == construction("x : perp x a b c, coll a b x")
    assert construction(gold) != construction("x : coll a b x, perp x b a c")
    assert construction(gold) != construction("j : coll a b x, perp x a b c")


def test_empty_reference_stays_in_denominator():
    rows = [{"gold": "x :", "beams": ["x :"], "exact": [True], "seconds": 0.1}]
    assert score(rows) == {"n": 1, "top1": 0, "top4": 0, "relaxed": 1, "empty": 1, "seconds": 0.1}


def test_frequency_baseline_keeps_unseen_figures_and_empty_references_as_misses(tmp_path):
    from bench.construction_frequency import evaluate

    train, val = tmp_path / "train", tmp_path / "val"
    known = "a :; b : ? cong a b a b <aux> c : coll a b c\n"
    train.write_text(known)
    val.write_text(known + known.replace("c : coll a b c", "c :") +
                   "a :; b :; c : ? coll a b c <aux> d : coll a b d\n")
    assert evaluate(train, val) == (3, 1, 1)


def test_live_scale_keeps_both_competition_entries_for_one_identical_input():
    from bench.publish import live_level_counts

    figure = "a b = segment a b ? diff a b"
    cases = [{"id": name, "input": figure, "levels": {"circles": 1}} for name in ("junior", "senior")]
    rows = [{"ids": ["junior", "senior"], "input": figure, "archive_levels": [1, 1],
             "result": {"input": figure, "trace_level": None, "proof": None, "aux": []}}]
    assert live_level_counts(cases, rows) == {None: 2}
    assert live_level_counts([cases[0], {**cases[1], "invalid_input": True}], rows) == {None: 1}
    with pytest.raises(ValueError):
        live_level_counts(cases, rows + rows)
    with pytest.raises(ValueError):
        live_level_counts(cases, [{**rows[0], "archive_levels": [1, 2]}])
    with pytest.raises(ValueError):
        live_level_counts(cases, [{**rows[0], "input": "c d = segment c d ? diff c d"}])
    with pytest.raises(ValueError, match="izvedumam"):
        live_level_counts(cases, [{**rows[0], "result": {**rows[0]["result"], "trace_level": 1}}])


def test_case_table_uses_official_grade_for_the_frozen_altitude_problem():
    from bench.latvia.case_table import render_cases
    from bench.publish import ROOT

    fresh = json.loads((ROOT / "results/latvia-audit/fresh-drawings.json").read_text())
    passed = {row["name"]: row["all_goals_hold"] for row in fresh["records"]}
    table = render_cases(ROOT, passed)
    assert "/2008-09_59/grade09/p4.md" in table
    assert "/2008-09_59/grade10/p4.md" not in table


def test_fresh_drawing_audit_rejects_repeated_seeds():
    from bench.latvia.fresh_drawings import frozen_hashes, summarize
    from bench.publish import ROOT

    data = json.loads((ROOT / "results/latvia-audit/fresh-drawings.json").read_text())
    hashes = frozen_hashes()
    totals = summarize(data, hashes)
    assert totals["attempts"] == 4160
    assert totals["all_goals_hold"] + totals["unbuilt"] == 4160
    row = next(row for row in data["records"] if row["unbuilt"])
    row["degenerate"].append(row["unbuilt"][0])
    row["all_goals_hold"] -= 1
    with pytest.raises(ValueError, match="Inconsistent seed outcomes"):
        summarize(data, hashes)


def test_proof_reader_checks_exact_statements_shared_dependencies_and_audit():
    from bench.latvia.proof_catalog import parse_proof

    text = """# Problem setup:
[C0] : A = B
# Goals
B = C : Proved [1]
B = D : Proved [2]
# Proof:
000. | A = B [C0] =(r01 Rule)> A = C [0]
001. | A = C [0] =(AR Deduction)> B = C [1]
002. | A = C [0] =(r02 Rule)> B = D [2]
# Appendix:
"""
    row = dict(name="example", proof=text, rules_in_proof={"r01": 1, "AR:ratio": 1, "r02": 1})
    audit = [dict(step=1, kind="Ratio", goal="B = C", outcome="needs_context")]
    result = parse_proof(row, audit)
    assert result["chain"] == 2 and result["used_steps"] == 3
    assert result["goals"] == ["1", "2"]
    for before, after, message in (("A = C [0] =(AR", "A = B [0] =(AR", "Incorrect cited fact"),
                                   ("A = B [C0]", "A = B [2]", "Incorrect cited fact"),
                                   ("B = D : Proved [2]", "B = C : Proved [2]", "Goal differs")):
        with pytest.raises(ValueError, match=message):
            parse_proof({**row, "proof": text.replace(before, after)}, audit)
    with pytest.raises(ValueError, match="AR audit"):
        parse_proof(row, [])


def test_imo_pairs_deduplicate_encodings_and_check_both_official_score_sources(tmp_path):
    from bench.imo_student_scores import compare
    from bench.publish import ROOT

    source = ROOT / "results/local-cpu/imo"
    for name in ("problems.txt", "ddar_only.jsonl", "official-paired-scores.json", "scanner.json"):
        (tmp_path / name).write_bytes((source / name).read_bytes())
    result = compare(tmp_path)
    assert (result["formalizations"], result["official_items"], result["matched_encodings"], result["matched_items"]) == (29, 27, 13, 12)
    assert result["comparisons"] == {"proved_higher": 3, "same_solver_outcome": 3}
    assert result["predictions"] == {
        "deduction": {"correct": 3, "undistinguished": 3},
        "deduction_and_length": {"correct": 3, "reversed": 1, "undistinguished": 2},
        "given_points": {"correct": 3, "reversed": 3},
        "day_position": {"correct": 6},
    }
    madrid = next(e for e in result["editions"] if e["year"] == 2008)
    assert madrid["items"][0]["ids"] == ["2008_p1a", "2008_p1b"]
    assert madrid["items"][0]["point_counts"] == [13]
    path = tmp_path / "official-paired-scores.json"
    archive = json.loads(path.read_text())
    archive["editions"][0]["score_counts_0_to_7"][0][1] += 1
    path.write_text(json.dumps(archive))
    with pytest.raises(ValueError, match="Individual and team"):
        compare(tmp_path)


def test_site_exports_the_same_review_materials_as_local_scanner(tmp_path):
    import re

    from bench.export_site import export
    from bench.scanner_server import MATERIAL_ROUTES, PAGE

    (tmp_path / "solver").mkdir()
    (tmp_path / "solver/Dockerfile").touch()
    (tmp_path / "compose.yml").touch()
    export(tmp_path)
    for route, artifact in MATERIAL_ROUTES.items():
        assert (tmp_path / "site" / route.removeprefix("/")).read_bytes() == artifact.read_bytes()
    slides = tmp_path / "site/prezentacija"
    assert (slides / "demo.html").is_file()
    for language in ("lv", "en"):
        for page in range(1, 9):
            image = slides / f"{language}-{page}.webp"
            assert image.read_bytes() == (PAGE.parent / "prezentacija" / image.name).read_bytes()
    for route, local in re.findall(r'href="(/[^"]+\.(?:pdf|pptx))" data-local="([^"]+)"', PAGE.read_text()):
        assert (PAGE.parent / local).resolve() == MATERIAL_ROUTES[route]


def test_packaged_scanner_imports_its_local_dependencies(tmp_path):
    import os
    import subprocess
    import sys
    import tarfile

    from bench.export_site import pack_solver

    packed = tmp_path / "source.tar.gz"
    pack_solver(packed)
    source = tmp_path / "source"
    source.mkdir()
    with tarfile.open(packed) as archive:
        archive.extractall(source, filter="data")
    command = "from bench.scanner_server import prepare_worker; assert prepare_worker()"
    subprocess.run([sys.executable, "-c", command], check=True, cwd=source,
                   env={**os.environ, "PYTHONPATH": ""}, timeout=30)
