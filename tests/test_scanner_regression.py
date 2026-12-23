"""Skenera vērtējumu pārbaudes ar saglabātiem pierādījumiem."""

import json

import pytest
import sympy as sp

from bench import scanner_solver
from bench.scanner_certificate import goal_certificate
from bench.latvia.exact_coordinates import Diagram, ROOT, point
from bench.latvia.scanner_records import fits_domain, trace_footprint
from bench.latvia.guided_branch_witness import BASE, NAME, SETUP
from bench.latvia.guided_exact_steps import predicate
from bench.scanner_replay import noncollinear_requests, replay
from ddar.domains import domain_config
from pipeline.solve import Budget, SolveResult


def verified_circle_run():
    rows = json.loads((ROOT / "results/scanner-live/browser-runs.json").read_text())
    row, = [r for r in rows if r["independently_verified"]]
    return row


def test_real_circular_ar_dependency_stops_without_a_transcript(monkeypatch):
    row = json.loads((ROOT / "results/scanner-live/extraction-stop.json").read_text())
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    result = scanner_solver.scan_problem(row["input"], budget=Budget(time_s=5))
    assert result["status"] == "goal_without_transcript"
    assert result["reason"] == "DD-AR reached the goal. Extraction stopped (circular proof dependencies)."
    assert result["proof"] is None and not result["independently_verified"]
    assert result["depth"] == 0 and result["ddar_calls"] == 1


def test_optional_traceback_recovery_still_replays_the_reported_goal(monkeypatch):
    from bench.scanner_placements import placement_reviews

    problem = ("x y a = triangle x y a; b = on_line b x a; d = on_circum d x y a, on_pline d y x a; "
               "c = on_circum c x y b, on_pline c y x a ? para a b c d")
    ident = "latvia/regional/2021-22_72/grade10/p3-goal1"
    review = placement_reviews("latvian")[ident]["placement_review"]
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    result = scanner_solver.scan_problem(problem, traceback_recovery_s=3, source_review=review)
    assert result["traceback_recovered"]
    assert result["status"] == "transcript" and result["independently_verified"]


def test_live_angle_trace_cites_both_perpendiculars(monkeypatch):
    problem = ("a b c = triangle a b c; h = orthocenter h a b c; "
               "o = foot o c a b ? para c o c h")
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    result = scanner_solver.scan_problem(problem, ar="angles", budget=Budget(time_s=5))
    assert result["status"] == "transcript" and result["independently_verified"]
    assert result["rules_in_proof"] == {"AR:angle": 1}
    assert "AB ⟂ CH" in result["proof"] and "AB ⟂ CO" in result["proof"]


def test_six_true_premises_and_true_final_goal_do_not_certify_the_printed_angle():
    witness = json.loads((BASE / "branch-witness.json").read_text())
    diagram = Diagram(())
    diagram.points = {k: point(*(sp.Rational(v) for v in xy)) for k, xy in witness["coordinates"].items()}
    premises = witness["printed_premises"]
    assert len(premises) == 6
    for premise in premises:
        assert diagram.residuals(predicate(premise).split()) == [0]
    assert diagram.residuals(predicate(witness["target"]).split()) == [sp.Rational(45, 2)]
    assert diagram.residuals(SETUP.split("?")[1].split()) == [0]
    proof = json.loads((BASE / "records" / NAME / "run-1.json").read_text())["result"]["proof"]
    rules = json.loads((ROOT / "ddar/configs/domains/full.json").read_text())["enabled_rules"]
    assert replay(SETUP, proof, rules)["status"] == "unchecked"


def test_archived_circle_proof_requires_the_original_goal_and_permitted_rule():
    row = verified_circle_run()
    problem, proof = row["input"], row["proof"]
    assert replay(problem, proof, ["r72"]) == row["transcript_check"]
    assert replay(problem, proof, [])["status"] == "unchecked"
    wrong_goal = problem.split(" ? ")[0] + " ? cong ivy oak hub elm"
    assert replay(wrong_goal, proof, ["r72"])["status"] == "unchecked"


def test_acute_triangle_radii_certificate_applies_to_the_original_goal_only():
    setup = ("a b c = acute_triangle a b c; h = orthocenter h a b c; "
             "o1 = circle o1 a b c; o2 = circle o2 a b h")
    radii = goal_certificate(setup + " ? cong o1 a o2 a")
    assert radii["status"] == "verified" and radii["residuals"] == ["0"]
    assert any("acute" in condition for condition in radii["assumptions"])
    # A nonidentity never produces a counterexample from an unrestricted drawing.
    different_goal = goal_certificate(setup + " ? cong o1 a a b")
    assert different_goal["status"] == "unverified"
    assert "coordinates" not in different_goal


def test_certificate_handles_a_circle_reflection_and_two_line_intersection():
    setup = ("b c = segment b c; m = midpoint m b c; l = on_circle l b c; "
             "c1 = reflect c1 c b l; a = on_line a b c1, on_tline a m b l")
    certificate = goal_certificate(setup + " ? cong a b b m")
    assert certificate["status"] == "verified" and certificate["residuals"] == ["0"]
    assert any("continuity" in condition for condition in certificate["assumptions"])
    assert any("unique point" in condition for condition in certificate["assumptions"])
    assert goal_certificate(setup + " ? cong a b b c")["status"] == "unverified"


def test_cyclic_certificate_requires_a_noncollinear_witness():
    problem = "a b c = triangle a b c; d = on_circum d a b c ? cyclic a b c d"
    checked = goal_certificate(problem)
    assert checked["status"] == "verified" and checked["residuals"] == ["0"]
    assert checked["noncollinear"][0]["witness"] == ["a", "b", "c"]
    proof = ("## Assumptions:\n[C0] : ABCD are cyclic\n# Goals\nABCD are cyclic : Proved [C0]\n"
             "# Proof:\n# Appendix: AR deductions:\nEnd of proof.")
    assert replay(problem, proof, [])["status"] == "verified"

    collinear = "a b = segment a b; c = midpoint c a b; d = midpoint d a c ? cyclic a b c d"
    assert goal_certificate(collinear)["status"] == "inapplicable"
    assert goal_certificate(problem.replace("on_circum d a b c", "free d"))["status"] == "unverified"


def test_coordinate_certificate_checks_the_second_intersection():
    setup = ("a b c = triangle a b c; d = on_circle d a b, on_circle d c b; "
             "e = on_line e a d, on_circum e a b c")
    assert goal_certificate(setup + " ? perp a c b d")["status"] == "verified"
    assert goal_certificate(setup + " ? cyclic a b c e")["status"] == "verified"
    assert goal_certificate(setup + " ? cong a b a c")["status"] == "unverified"
    unsupported = "a b c = triangle a b c; d = free d; e = on_line e d c, on_circle e a b"
    assert goal_certificate(unsupported + " ? coll e d c")["status"] == "inapplicable"
    chord = ("a b c = triangle a b c; d = on_circle d a b; e = free e; "
             "f = on_line f d e, on_circle f a b")
    assert goal_certificate(chord + " ? cong a b a f")["status"] == "verified"


def test_equal_radii_prove_noncollinearity_across_circle_charts():
    problem = ("o a = segment o a; b = on_circle b o a; c = on_circle c o a "
               "? cong o a o b")
    checked = goal_certificate(problem, noncollinear=[("a", "b", "c")])
    assert checked["status"] == "verified"
    assert checked["noncollinear"][0]["points"] == ["a", "b", "c"]
    assert "same circle centered at o" in checked["noncollinear"][0]["conditions"][0]


def test_source_disk_check_needs_both_radii_endpoints_inside_the_closed_disk():
    from bench.scanner_holdout import digest
    from bench.scanner_reviewed import disc_noncollinearity

    problem = ("o a = segment o a; b = on_circle b o a; c = free c; d = free d "
               "? cong o a o b")
    exterior = ["outside_circumcircle o a c d", "O is outside the disk."]
    interior = ["inside_circumcircle b a c d", "B is inside the disk."]
    review = {"draft_sha256": digest(problem), "checks": [exterior, interior]}
    groups = [("a", "b", "o")]
    assert disc_noncollinearity(problem, review, groups)[0]["points"] == ["a", "b", "o"]
    assert disc_noncollinearity(problem, {**review, "checks": [exterior]}, groups) == []


def test_certificate_and_replay_accept_a_bisector_after_two_free_points():
    setup = "a = free a; b = free b; x = on_bline x a b"
    problem = setup + " ? cong a x b x"
    assert goal_certificate(problem)["status"] == "verified"
    assert goal_certificate(setup + " ? cong a x a b")["status"] == "unverified"
    proof = ("## Assumptions:\n[C0] : AX = BX\n# Goals\nAX = BX : Proved [C0]\n"
             "# Proof:\n# Appendix: AR deductions:\nEnd of proof.")
    assert replay(problem, proof, [])["status"] == "verified"
    assert replay(setup + " ? cong a x a b", proof, [])["status"] == "unchecked"


@pytest.mark.parametrize(("setup", "goal", "wrong_goal"), [
    ("o a = segment o a; t = lc_tangent t a o", "perp o a a t", "para o a a t"),
    ("a b = segment a b; x = between_bound x a b", "coll a x b", "perp a b a x"),
])
def test_original_tangent_and_bounded_segment_facts_are_verified(setup, goal, wrong_goal):
    result = scanner_solver.scan_problem(setup + " ? " + goal)
    assert result["goal_certificate"]["status"] == "verified"
    assert result["within_easy_limits"]
    assert result["transcript_check"]["goal_reference"] == "[C0]"
    assert goal_certificate(setup + " ? " + wrong_goal)["status"] == "unverified"
    assert replay(setup + " ? " + wrong_goal, result["proof"], [])["status"] == "unchecked"


def test_archived_isosceles_steps_require_independently_proved_noncollinearity():
    cases = json.loads((ROOT / "results/scanner-live/dec10-development-repeat.json").read_text())["records"]
    row = next(item["result"] for item in cases if item["ids"] == ["latvia/school/2010-11_61/grade09/p2"])
    problem, proof = row["input"], row["proof"]
    queries = noncollinear_requests(problem, proof)
    certificate = goal_certificate(problem, noncollinear=queries)
    assert certificate["status"] == "verified"
    assert [item["points"] for item in certificate["noncollinear"]] == [list(triple) for triple in queries]
    rules = domain_config("circles", "all")["enabled_rules"]
    assert replay(problem, proof, rules, angle_algebra=True)["status"] == "unchecked"
    assert replay(problem, proof, rules, angle_algebra=True,
                  noncollinear=certificate["noncollinear"])["status"] == "verified"

    collinear = "a b = segment a b; m = midpoint m a b ? coll a b m"
    countercheck = goal_certificate(collinear, noncollinear=[("a", "b", "m")])
    assert countercheck["status"] == "verified" and countercheck["noncollinear"] == []


def test_recovered_right_triangle_proof_requires_checked_collinearity_citations():
    recovery = json.loads((ROOT / "results/scanner-live/dec10-circular-traceback-recovery.json").read_text())
    first = next(case for case in recovery["cases"] if case["id"] == "latvia/national/1977-78_28/grade08/p3")
    problem, proof = first["input"], first["proof"]
    goal = goal_certificate(problem, noncollinear=noncollinear_requests(problem, proof))
    assert goal["status"] == "verified" and len(goal["noncollinear"]) == 2
    rules = domain_config("circles", "all")["enabled_rules"]
    result = replay(problem, proof, rules, angle_algebra=True, noncollinear=goal["noncollinear"])
    assert result["status"] == "verified" and len(result["steps"]) == 9

    without_collinearity = proof.replace("B₁, B₂, O are collinear [C4], ", "")
    without_collinearity = "\n".join(line for line in without_collinearity.splitlines()
                                     if not line.startswith("| Premise B₁, B₂, O are collinear "))
    rejected = replay(problem, without_collinearity, rules, angle_algebra=True, noncollinear=goal["noncollinear"])
    assert rejected["status"] == "unchecked"
    assert "cited directions" in rejected["reason"]


@pytest.mark.parametrize("ident, witness", [
    ("latvia/national/1998-99_49/grade09/p2", ["b", "c", "m"]),
    ("latvia/school/1993-94_44/grade11/p1", ["a", "b", "c"]),
])
def test_recovered_cyclic_proofs_require_a_proved_noncollinear_witness(ident, witness):
    recovery = json.loads((ROOT / "results/scanner-live/dec10-circular-traceback-recovery.json").read_text())
    case = next(row for row in recovery["cases"] if row["id"] == ident)
    problem, proof = case["input"], case["proof"]
    goal = goal_certificate(problem, noncollinear=noncollinear_requests(problem, proof))
    assert goal["status"] == "verified"
    checks = goal["noncollinear"]
    assert len(checks) == 1 and len(checks[0]["points"]) == 4 and checks[0]["witness"] == witness
    rules = domain_config("circles", "all")["enabled_rules"]
    verified = replay(problem, proof, rules, angle_algebra=True, noncollinear=checks)
    assert verified["status"] == "verified" and len(verified["steps"]) == case["steps"]
    assert replay(problem, proof, rules, angle_algebra=True)["status"] == "unchecked"
    assert replay(problem, proof, [r for r in rules if r != "r04"], angle_algebra=True,
                  noncollinear=checks)["status"] == "unchecked"


def test_search_branch_point_is_not_required_by_a_proof_from_the_original_figure(monkeypatch):
    from bench.scanner_comparison import proof_checked

    report = json.loads((ROOT / "results/scanner-live/dec10-deduction-slice/full.json").read_text())
    pair = next(row for row in report["pairs"] if row["id"] == "latvia/tst/2023_bw/p12" and row["goal"] == 2)
    row = pair["results"]["initial_slice"]
    result = SolveResult(solved=True, proof=row["proof"], depth=1, ddar_calls=row["ddar_calls"], aux=row["aux"],
                         rules_in_proof=row["rules_in_proof"], load_time=row["load_time"], wall_time=row["wall_time"],
                         cpu_time=row["cpu_time"], peak_memory_mb=row["peak_memory_mb"])
    monkeypatch.setattr(scanner_solver, "solve", lambda *args, **kwargs: result)
    checked = scanner_solver.scan_problem(row["input"], "one_point", "full", "all")
    assert checked["independently_verified"] and checked["within_easy_limits"]
    assert checked["aux"] == row["aux"] and checked["proof_uses_auxiliary"] is False
    assert checked["trace_level"] == 1 and len(checked["transcript_check"]["steps"]) == 2
    assert proof_checked(checked)


def test_scanner_replays_only_independently_established_distinctness(monkeypatch):
    problem = "a b c = triangle a b c; m = midpoint m a b; n = on_line n a b ? midp m a b"
    proof = """## Assumptions:
[C0] : M is the midpoint of AB
## Numerical checks
[N0] : A, B, C are not collinear
[N1] : M ≠ A
# Goals
M is the midpoint of AB : Proved [C0]
# Proof:
# Appendix: AR deductions:
End of proof."""
    result = SolveResult(solved=True, proof=proof, wall_time=0, peak_memory_mb=0, cpu_time=0, depth=0)
    monkeypatch.setattr(scanner_solver, "solve", lambda *args, **kwargs: result)

    checked = scanner_solver.scan_problem(problem)
    assert checked["independently_verified"]
    assert checked["goal_certificate"]["distinct"] == [
        {"points": ["a", "m"], "basis": ["a", "b", "c"], "coefficients": ["1/2", "0"]},
    ]

    result.proof = proof.replace("M ≠ A", "M ≠ N")
    unchecked = scanner_solver.scan_problem(problem)
    assert unchecked["goal_certificate"]["status"] == "verified"
    assert unchecked["transcript_check"]["assumption"] == "N1"
    assert unchecked["transcript_check"]["predicate"] == "different"
    assert not unchecked["independently_verified"]


def test_verified_proof_outside_search_budget_loses_easy_label(monkeypatch):
    row = verified_circle_run()
    result = SolveResult(solved=True, proof=row["proof"], depth=0, ddar_calls=1,
                         load_time=2, wall_time=17, cpu_time=3, peak_memory_mb=180)
    monkeypatch.setattr(scanner_solver, "solve", lambda *args, **kwargs: result)
    monkeypatch.setattr(scanner_solver, "goal_certificate", lambda problem, **kwargs: row["goal_certificate"])

    def scan():
        return scanner_solver.scan_problem(row["input"], "deduction", "circles", False)

    # Fifteen seconds after loading is the inclusive limit on search time.
    on_time = scan()
    assert on_time["trace_level"] == 1
    assert on_time["independently_verified"] and on_time["within_easy_limits"]
    result.wall_time += 0.01
    late = scan()
    assert late["independently_verified"] and not late["within_easy_limits"]


def test_scale_counts_actual_points_and_leaves_missing_proof_unrated():
    from bench.latvia.scanner_records import trace_level

    direct, with_point = json.loads((ROOT / "results/scanner-live/paired-auxiliary.json").read_text())
    assert trace_level(direct["proof"], direct["aux"]) is None
    assert trace_level("  \n", []) is None
    assert trace_level(with_point["proof"], with_point["aux"]) == 2
    assert trace_level(with_point["proof"], [{"clauses": ["x y = segment x y"]}]) is None


def test_footprint_checks_named_steps_ar_family_and_goals_before_filtering():
    row = verified_circle_run() | {"name": "circle"}
    original = trace_footprint(row)
    assert original["status"] == "parsed" and original["rules"] == {"r72": 1}
    assert original["chain"] == original["goal_steps"] == original["steps"] == 1
    assert fits_domain(original, ["r72"], "none") and not fits_domain(original, [], "all")

    path = ROOT / "results/latvia-domains/completed/full-deduction.jsonl"
    mixed = next(r for r in map(json.loads, path.read_text().splitlines())
                 if {"AR:ratio", "AR:angle"} <= r["rules_in_proof"].keys())
    profile = trace_footprint(mixed)
    assert profile["algebra"] == {"angles": mixed["rules_in_proof"]["AR:angle"],
                                  "ratios": mixed["rules_in_proof"]["AR:ratio"]}
    assert fits_domain(profile, profile["rules"], "all")
    assert not fits_domain(profile, profile["rules"], "ratios")
    for changed in (
        row | {"proof": row["proof"].replace("r72 Disassembling a circle", "r72 Other theorem")},
        row | {"proof": row["proof"].replace("Proved [0]", "Proved [C0]")},
        mixed | {"proof": mixed["proof"].replace("Ratio Chasing", "Unknown operation")},
        row | {"rules_in_proof": {"r72": 2}},
    ):
        damaged = trace_footprint(changed)
        assert damaged["status"] == "unknown" and fits_domain(damaged, ["r72"], "all") is None

    given = {"name": "given", "aux": [], "rules_in_proof": {},
             "proof": "[C0] : AB = CD\n# Goals\nAB = CD : Proved [C0]\n# Proof:\n# Appendix: AR deductions:\nEnd of proof."}
    initial = trace_footprint(given)
    assert initial["status"] == "parsed" and initial["steps"] == initial["chain"] == 0
    assert fits_domain(initial, [], False)


def test_collection_plan_resume_and_denominators(tmp_path, monkeypatch):
    collection = tmp_path / "input.txt"
    setup = "a b = segment a b; m = midpoint m a b"
    good = setup + " | x = midpoint x a m ? cong a m b m"
    collection.write_text(f"first\n{good}\nsecond\n{good}\nunsupported\n{setup} ? missing m\n")
    output = tmp_path / "report.json"
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        monkeypatch.setenv(key, "1")
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    calls = []

    def fake_scan(text, policy, domain, mode):
        assert "|" not in text and "x" not in text
        calls.append((policy, domain, mode))
        if len(calls) == 2:
            raise RuntimeError("interrupted")
        return {"status": "saturated", "trace_level": None, "independently_verified": False}

    monkeypatch.setattr(scanner_solver, "scan_problem", fake_scan)
    options = (collection, output, ["midpoints", "altitudes"], ["none"], ["deduction"])
    scanner_solver.scan_collection(*options, plan_only=True)
    assert not calls and not output.exists()
    with pytest.raises(RuntimeError, match="interrupted"):
        scanner_solver.scan_collection(*options)
    assert not output.exists()
    with pytest.raises(ValueError, match="changed"):
        scanner_solver.scan_collection(collection, output, ["midpoints"], ["angles"], ["deduction"])
    scanner_solver.scan_collection(*options)
    result = json.loads(output.read_text())
    assert [r["domain"] for r in result["results"]] == ["midpoints", "altitudes", "altitudes", "midpoints",
                                                       "midpoints", "altitudes"]
    assert len(calls) == 5  # four valid combinations, one interrupted attempt, one recovered cached row
    assert [r["result"]["status"] for r in result["results"]][-2:] == ["invalid_input", "invalid_input"]
    assert all(r["entries"] == 3 and r["unrated"] == 3 for r in result["summary"])
    assert result["inputs"][0]["omitted_reference_points"] and result["inputs"][0]["source_input"] == good
    with pytest.raises(FileExistsError):
        scanner_solver.scan_collection(*options)


def test_ratio_replay_requires_the_actual_cited_length_chain_and_the_selected_algebra():
    # The midpoint of each radius is the same distance from the center. The
    # appendix must give the three premises that connect the two half-radii.
    setup = ("a b c = triangle a b c; o = circle o a b c; "
             "x = midpoint x o a; y = midpoint y o b ? cong o x o y")
    proof = """## Assumptions:
[C0] : O is the circumcenter of the circle ●ABC
[C1] : X is the midpoint of OA
[C2] : Y is the midpoint of OB
# Goals
OX = OY : Proved [3]
# Proof:
000. | O is the circumcenter of the circle ●ABC [C0] =(r72 Disassembling a circle)> OA = OB [0]
001. | X is the midpoint of OA [C1] =(r51 Midpoint splits in two)> OX:OA = 1/2 [1]
002. | Y is the midpoint of OB [C2] =(r51 Midpoint splits in two)> OB:OY = 2/1 [2]
003. | OA = OB [0], OX:OA = 1/2 [1], OB:OY = 2/1 [2] =(AR Deduction)> OX = OY [3]
# Appendix: AR deductions:
003. | Ratio Chasing to prove OX = OY:
| Premise OA = OB gives a linear equation with coefficients {}
| Premise OX:OA = 1/2 gives a linear equation with coefficients {}
| Premise OB:OY = 2/1 gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives OX = OY
End of proof."""
    rules = ["r51", "r72"]
    assert replay(setup, proof, rules, ratio_algebra=True)["status"] == "verified"
    assert replay(setup, proof, rules)["status"] == "unchecked"
    missing = proof.replace("OA = OB [0], ", "").replace(
        "| Premise OA = OB gives a linear equation with coefficients {}\n", "")
    assert replay(setup, missing, rules, ratio_algebra=True)["status"] == "unchecked"
    assert replay(setup, proof.replace("OB:OY = 2/1", "OB:OY = 3/1"), rules, ratio_algebra=True)["status"] == "unchecked"
    assert replay(setup, proof.replace("Ratio Chasing", "Angle Chasing"), rules, ratio_algebra=True)["status"] == "unchecked"


def test_saved_ratio_appendix_missing_a_midpoint_relation_remains_unconfirmed():
    examples = json.loads((ROOT / "results/scanner-live/browser-runs.json").read_text())
    row, = [r for r in examples if "H_u_bJ_e_t = H_u_bW_a_x : Proved" in (r["proof"] or "")]
    assert replay(row["input"], row["proof"], ["r51", "r72"], ratio_algebra=True)["status"] == "unchecked"


def test_hosted_coordinate_checker_bounds_and_reaps_an_unfinished_calculation(monkeypatch):
    import multiprocessing
    import os
    from pathlib import Path
    import time

    import pytest
    from bench import scanner_certificate

    if not Path("/proc/self/task").is_dir() or len(os.listdir("/proc/self/task")) != 1:
        pytest.skip("Hosted library reuse requires a single-threaded Linux process.")

    def delayed(problem, destination):
        time.sleep(3)

    before = {child.pid for child in multiprocessing.active_children()}
    monkeypatch.setattr(scanner_certificate, "HOSTED_WALL_LIMIT", 0.15)
    monkeypatch.setattr(scanner_certificate, "_save_certificate", delayed)
    result = scanner_certificate.goal_certificate("a b = segment a b; m = midpoint m a b ? cong a m m b",
                                                 reuse_imports=True)
    assert result["status"] == "limit"
    assert {child.pid for child in multiprocessing.active_children()} == before


def test_real_midpoint_labels_and_comma_separated_points_replay():
    setup = "p q = segment p q; m = midpoint m p q"
    header = "## Assumptions:\n[C0] : M is the midpoint of PQ\n# Goals\n"
    half = "000. | M is the midpoint of PQ [C0] =(r55 Properties of midpoint (cong))> MQ = MP [0]"
    line = "001. | M is the midpoint of PQ [C0] =(r56 Properties of midpoint (coll))> M, P, Q are collinear [1]"
    middle = ("002. | M, P, Q are collinear [1], MQ = MP [0] =(r54 Definition of midpoint)> "
              "M is the midpoint of PQ [2]")
    end = "\n# Appendix: AR deductions:\nEnd of proof."
    for target, label, rows, rules in [
        ("cong m p m q", "MQ = MP : Proved [0]", [half], ["r55"]),
        ("coll p q m", "M, P, Q are collinear : Proved [1]", [half, line], ["r55", "r56"]),
        ("midp m p q", "M is the midpoint of PQ : Proved [2]", [half, line, middle], ["r55", "r56", "r54"]),
    ]:
        proof = header + label + "\n# Proof:\n" + "\n".join(rows) + end
        assert replay(setup + " ? " + target, proof, rules)["status"] == "verified"
        assert replay(setup + " ? " + target, proof, rules[:-1])["status"] == "unchecked"
    altered = proof.replace("M is the midpoint of PQ [2]", "Q is the midpoint of MP [2]")
    assert replay(setup + " ? midp q m p", altered, rules)["status"] == "unchecked"


def test_reviewed_scans_keep_the_same_goal_blind_original_figure_in_both_policies():
    from hashlib import sha256

    problem = "a b c = triangle a b c; m = midpoint m b c ? cong b m m c"
    wrong_goal = "a b c = triangle a b c; m = midpoint m b c ? cong a b a c"

    def run(text, policy):
        review = {"draft_sha256": sha256(text.encode()).hexdigest(),
                  "checks": [["acute a b c", "ABC is acute."]]}
        return scanner_solver.scan_problem(text, policy, source_review=review)

    left, right = (run(problem, policy) for policy in ("deduction", "one_point"))
    assert left["source_reviewed"] and right["source_reviewed"]
    assert left["independently_verified"] and right["independently_verified"]
    assert left["original_figure"] == right["original_figure"]
    wrong = run(wrong_goal, "deduction")
    assert wrong["status"] == "construction_failed" and not wrong["independently_verified"]
    assert wrong["original_figure"] == left["original_figure"]


def test_coordinate_checker_accepts_native_line_intersections_and_between():
    perpendicular = ("a b c = triangle a b c; d e = segment d e; "
                     "x = intersection_lt x a b c d e ? perp c x d e")
    assert goal_certificate(perpendicular)["status"] == "verified"
    assert goal_certificate(perpendicular.replace("perp c", "para c"))["status"] == "unverified"
    between = "m a b = between m a b ? coll a m b"
    assert goal_certificate(between)["status"] == "verified"
    assert goal_certificate(between.replace("coll a m b", "cong a m m b"))["status"] == "unverified"


def test_circumcenter_goal_needs_two_equalities_covering_three_radii():
    problem = "a b c = triangle a b c; o = circumcenter o a b c ? circle o a b c"
    assert goal_certificate(problem)["status"] == "verified"
    proof = ("## Assumptions:\n[C0] : AO = BO\n[C1] : BO = CO\n"
             "# Goals\nO is the circumcenter of the circle ●ABC : Proved [0]\n# Proof:\n"
             "000. | AO = BO, BO = CO =(Direct consequence)> O is the circumcenter of the circle ●ABC [0]\n"
             "# Appendix: AR deductions:\nEnd of proof.")
    assert replay(problem, proof, [])["status"] == "verified"
    assert replay(problem, proof.replace("AO = BO, BO = CO", "AO = BO, AO = BO"), [])["status"] == "unchecked"
    assert goal_certificate(problem.replace("? circle o a b c", "? circle o a b a"))["status"] == "inapplicable"


def test_triangle_congruence_replay_checks_orientation_and_a_corresponding_side():
    from bench.scanner_replay import noncollinear_requests, orientation_requests

    problem = ("a b c d = quadrangle a b c d; e = parallelogram e a b d; "
               "f = on_pline f e b c, on_pline f a c d ? cong b c e f")
    proof = """## Assumptions:
[C0] : AE = BD
[C1] : AE ∥ BD
[C2] : AF ∥ CD
[C3] : BC ∥ EF
## Numerical checks
[N0] : B ≠ C
[N1] : A, E, F are not collinear
[N2] : ▲AEF has the same orientation as ▲BCD
# Goals
BC = EF : Proved [3]
# Proof:
000. | AE ∥ BD [C1], AF ∥ CD [C2] =(AR Deduction)> ∠(AE,AF) = ∠(BD,CD) [0]
001. | AF ∥ CD [C2], BC ∥ EF [C3] =(AR Deduction)> ∠(AF,EF) = ∠(CD,BC) [1]
002. | AE = BD [C0], B ≠ C [N0], ∠(AE,AF) = ∠(BD,CD) [0], ∠(AF,EF) = ∠(CD,BC) [1], A, E, F are not collinear [N1], ▲AEF has the same orientation as ▲BCD [N2] =(r36 ASA Congruence of triangles (Direct))> ▲AEF ≡ ▲DBC [2]
003. | ▲AEF ≡ ▲DBC [2] =(r77 Properties of congruent triangles (Direct))> BC = EF [3]
# Appendix: AR deductions:
000. | Angle Chasing to prove ∠(AE,AF) = ∠(BD,CD):
| Premise AE ∥ BD gives a linear equation with coefficients {}
| Premise AF ∥ CD gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives ∠(AE,AF) = ∠(BD,CD)
001. | Angle Chasing to prove ∠(AF,EF) = ∠(CD,BC):
| Premise AF ∥ CD gives a linear equation with coefficients {}
| Premise BC ∥ EF gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives ∠(AF,EF) = ∠(CD,BC)
End of proof."""

    def checked(text):
        certificate = goal_certificate(problem, noncollinear=noncollinear_requests(problem, text),
                                       orientations=orientation_requests(problem, text))
        assert certificate["status"] == "verified"
        return replay(problem, text, ["r36", "r77"], angle_algebra=True,
                      noncollinear=certificate["noncollinear"], orientations=certificate["orientations"])

    assert checked(proof)["status"] == "verified"
    assert checked(proof.replace("orientation as ▲BCD", "orientation as ▲BDC"))["status"] == "unchecked"
    assert checked(proof.replace("AE = BD [C0], ", ""))["status"] == "unchecked"


def test_native_circle_intersections_use_the_other_intersection():
    both_circles = "a b c = triangle a b c; x = intersection_cc x a b c ? cong a x a c"
    circle_and_line = "a b c = triangle a b c; x = intersection_lc x a b c ? coll c x a"
    both_result = goal_certificate(both_circles)
    assert both_result["status"] == "verified"
    assert "distinct from c" in " ".join(both_result["assumptions"])
    assert goal_certificate(circle_and_line)["status"] == "verified"
    assert goal_certificate(both_circles.replace("cong a x a c", "cong a x b c"))["status"] == "unverified"
    named_pair = "a b = segment a b; m = midpoint m a b; x = intersection_lc x a m b ? coll a b x"
    assert goal_certificate(named_pair)["status"] == "inapplicable"


@pytest.mark.parametrize("relation,other", [("simtri", "simtrir"), ("simtrir", "simtri")])
def test_triangle_goals_prove_orientation_at_symbolic_scale(relation, other):
    setup = f"a b c = triangle a b c; p q = segment p q; r = {relation} r a b c p q"
    assert goal_certificate(f"{setup} ? {relation} a b c p q r")["status"] == "verified"
    assert goal_certificate(f"{setup} ? {other} a b c p q r")["status"] == "unverified"
    assert goal_certificate(f"{setup} ? {relation} a b c p r q")["status"] == "unverified"


def test_thales_transcript_checks_a_triangle_goal_at_nonconstant_scale():
    problem = ("a b c = triangle a b c; d = on_line d a b; "
               "e = on_line e a c, on_pline e d b c ? simtri a d e a b c")
    result = scanner_solver.scan_problem(problem, budget=Budget(time_s=5))
    assert result["independently_verified"]
    assert result["transcript_check"]["steps"][0]["rule"] == "r07"
    proof = result["proof"]
    wrong = problem.replace("simtri a d e", "simtrir a d e")
    certificate = result["goal_certificate"]
    assert replay(wrong, proof, ["r07"], noncollinear=certificate["noncollinear"],
                  orientations=certificate["orientations"])["status"] == "unchecked"


def test_tangent_transcript_checks_the_nondegenerate_triangles():
    setup = "o b = segment o b; a = free a; x y = tangent x y a o b"
    result = scanner_solver.scan_problem(f"{setup} ? cong a x a y", budget=Budget(time_s=5))
    assert result["independently_verified"]
    certificate = result["goal_certificate"]
    assert {frozenset(row["points"]) for row in certificate["noncollinear"]} == {
        frozenset(("o", "x", "y")), frozenset(("a", "x", "y")),
    }
    assert goal_certificate(f"{setup} ? cong a x o y")["status"] == "outside_scope"


def test_length_ratio_replay_can_use_both_halves_of_the_same_midpoint():
    setup = ("p q k = triangle p q k; r = midpoint r p q; k1 = foot k1 k p q; "
             "l1 = on_line l1 p q; l = on_tline l l1 p q, eqdistance l l1 k k1")
    result = scanner_solver.scan_problem(f"{setup} ? eqratio k k1 l l1 r q r p", budget=Budget(time_s=5))
    assert result["independently_verified"]
    assert result["goal_certificate"]["method"] == "Construction-length ratios"
    assert goal_certificate(f"{setup} ? eqratio k k1 l l1 p q r p")["status"] == "outside_scope"


def test_general_angle_line_is_certified_and_replayed_with_its_angle_direction():
    setup = "a b c = triangle a b c; d = on_aline0 d a b a c a b b"
    problem = f"{setup} ? eqangle a b a c a b b d"
    assert scanner_solver.scan_problem(problem, budget=Budget(time_s=5))["independently_verified"]
    assert goal_certificate(f"{setup} ? eqangle a c a b a b b d")["status"] == "unverified"


def test_circle_secant_certificate_requires_the_right_corresponding_products():
    setup = ("o a = segment o a; b = on_circle b o a; c = on_circle c o a; "
             "d = on_circle d o a; p = intersection_ll p a b c d")
    certificate = goal_certificate(f"{setup} ? eqratio p a p c p d p b")
    assert certificate["status"] == "verified"
    assert certificate["method"] == "Circle secant product"
    from bench.scanner_certificate import secant_product_certificate

    assert secant_product_certificate(setup, "eqratio p a p c p b p d") is None
    assert secant_product_certificate(setup.replace("on_circle d o a", "on_circle d o b"), "eqratio p a p c p d p b") is None
