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
from bench.scanner_replay import replay
from pipeline.solve import SolveResult


def verified_circle_run():
    rows = json.loads((ROOT / "results/scanner-live/browser-runs.json").read_text())
    row, = [r for r in rows if r["independently_verified"]]
    return row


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
