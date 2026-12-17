"""Independent checks of the cited evidence in scanner algebra transcripts."""

from fractions import Fraction

from bench.latvia.ar_audit import angle_implication
from bench.scanner_replay import replay


def angle_proof(assumptions, goal, premises):
    references = ", ".join(f"{fact} [C{i}]" for i, fact in enumerate(premises))
    return "\n".join([
        "## Assumptions:",
        *(f"[C{i}] : {fact}" for i, fact in enumerate(assumptions)),
        "# Goals", f"{goal} : Proved [0]", "# Proof:",
        f"000. | {references} =(AR Deduction)> {goal} [0]",
        "# Appendix: AR deductions:",
        f"000. | Angle Chasing to prove {goal}:",
        *(f"| Premise {fact} gives a linear equation with coefficients {{}}" for fact in premises),
        f"We are left with a linear equation with coefficients {{}} that gives {goal}",
        "End of proof.",
    ])


def test_parallel_feet_replay_requires_both_grounded_perpendiculars_and_angle_mode():
    # This is the live trace for the two perpendicular feet.
    problem = ("a b c = triangle a b c; p = foot p a b c; d = free d; "
               "q = foot q d b c ? para a p d q")
    premises = ["AP ⟂ BC", "BC ⟂ DQ"]
    proof = angle_proof(premises, "AP ∥ DQ", premises)
    result = replay(problem, proof, [], angle_algebra=True)
    assert result == {"status": "verified", "goal_reference": "[0]", "steps": [
        {"step": 0, "rule": "AR:angle", "premises": ["C0", "C1"], "conclusion": "AP ∥ DQ"},
    ]}
    assert replay(problem, proof, [], ratio_algebra=True)["status"] == "unchecked"

    missing = angle_proof(premises, "AP ∥ DQ", premises[:1])
    assert replay(problem, missing, [], angle_algebra=True)["status"] == "unchecked"

    unsupported_premise = proof.replace("BC ⟂ DQ", "BC ∥ DQ")
    assert replay(problem, unsupported_premise, [], angle_algebra=True)["status"] == "unchecked"

    mismatched_appendix = proof.replace("Premise BC ⟂ DQ", "Premise AP ⟂ BC")
    assert replay(problem, mismatched_appendix, [], angle_algebra=True)["status"] == "unchecked"


def test_midsegment_parallel_proof_checks_each_named_theorem_before_the_angle_step():
    problem = ("a b c = triangle a b c; x = midpoint x a b; y = midpoint y a c; d = free d; "
               "p = midpoint p d b; q = midpoint q d c ? para x y p q")
    proof = """## Assumptions:
[C0] : P is the midpoint of BD
[C1] : Q is the midpoint of CD
[C2] : X is the midpoint of AB
[C3] : Y is the midpoint of AC
# Goals
XY ∥ PQ : Proved [2]
# Proof:
000. | P is the midpoint of BD [C0], Q is the midpoint of CD [C1] =(r06 Base of half triangle)> BC ∥ PQ [0]
001. | X is the midpoint of AB [C2], Y is the midpoint of AC [C3] =(r06 Base of half triangle)> XY ∥ BC [1]
002. | BC ∥ PQ [0], XY ∥ BC [1] =(AR Deduction)> XY ∥ PQ [2]
# Appendix: AR deductions:
002. | Angle Chasing to prove XY ∥ PQ:
| Premise BC ∥ PQ gives a linear equation with coefficients {}
| Premise XY ∥ BC gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives XY ∥ PQ
End of proof."""
    assert replay(problem, proof, ["r06"], angle_algebra=True)["status"] == "verified"
    assert replay(problem, proof, [], angle_algebra=True)["status"] == "unchecked"
    incorrect_middle_line = proof.replace("BC ∥ PQ", "AB ∥ PQ")
    assert replay(problem, incorrect_middle_line, ["r06"], angle_algebra=True)["status"] == "unchecked"


def test_exact_angle_constants_and_suffixed_point_identifiers():
    problem = ("a b2 = segment a b2; p = s_angle a b2 p 60o; "
               "q_r = s_angle a b2 q_r 5pi/6 ? perp b2 p b2 q_r")
    premises = ["∠(AB₂,B₂P) = 1pi/3", "∠(AB₂,B₂Q___r) = 5pi/6"]
    proof = angle_proof(premises, "B₂P ⟂ B₂Q___r", premises)
    assert replay(problem, proof, [], angle_algebra=True)["status"] == "verified"
    assert replay(problem, proof.replace("5pi/6", "1pi/6"), [], angle_algebra=True)["status"] == "unchecked"


def test_direct_circle_merge_requires_earlier_circles_with_three_shared_points():
    problem = ("a b c = triangle a b c; d = on_circum d a b c; "
               "e = on_circum e a b c ? cyclic a b d e")
    proof = ("## Assumptions:\n[C0] : ABCD are cyclic\n[C1] : ABCE are cyclic\n"
             "# Goals\nABDE are cyclic : Proved [0]\n# Proof:\n"
             "000. | ABCD are cyclic, ABCE are cyclic =(Direct consequence)> ABDE are cyclic [0]\n"
             "# Appendix: AR deductions:\nEnd of proof.")
    assert replay(problem, proof, [])["status"] == "verified"
    assert replay(problem, proof.replace("ABCD are cyclic, ", ""), [])["status"] == "unchecked"
    assert replay(problem, proof.replace("ABCD are cyclic, ", "ABDE are cyclic, "), [])["status"] == "unchecked"
    overlap = problem.replace("e = on_circum e a b c", "f = free f; e = on_circum e a b f")
    assert replay(overlap, proof.replace("ABCE are cyclic", "ABEF are cyclic"), [])["status"] == "unchecked"


def test_angle_lattice_detects_inconsistency_with_a_large_denominator():
    turn = Fraction(1, 999983)
    direction = {"AB": -1, "BC": 1}
    unrelated = {"DE": -1, "EF": 1}
    assert angle_implication([(direction, turn), (unrelated, Fraction(0))]) == "needs_context"
    assert angle_implication([(direction, turn), (direction, Fraction(0)),
                              (unrelated, Fraction(0))]) == "inconsistent_premises"


def test_four_segment_ratio_needs_the_explicit_scale_premise():
    problem = ("a b c = triangle a b c; o = circle o a b c; p = midpoint p o a; "
               "q = midpoint q o b ? cong o p o q")
    proof = """## Assumptions:
[C0] : O is the circumcenter of the circle ●ABC
[C1] : P is the midpoint of OA
[C2] : Q is the midpoint of OB
# Goals
OP = OQ : Proved [2]
# Proof:
000. | P is the midpoint of OA [C1], Q is the midpoint of OB [C2] =(r29 Midpoint is an eqratio)> OP:OA = OQ:OB [0]
001. | O is the circumcenter of the circle ●ABC [C0] =(r72 Disassembling a circle)> OA = OB [1]
002. | OP:OA = OQ:OB [0], OA = OB [1] =(AR Deduction)> OP = OQ [2]
# Appendix: AR deductions:
002. | Ratio Chasing to prove OP = OQ:
| Premise OP:OA = OQ:OB gives a linear equation with coefficients {}
| Premise OA = OB gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives OP = OQ
End of proof."""
    rules = ["r29", "r72"]
    assert replay(problem, proof, rules, ratio_algebra=True)["status"] == "verified"
    assert replay(problem, proof, rules, angle_algebra=True)["status"] == "unchecked"
    assert replay(problem, proof, ["r72"], ratio_algebra=True)["status"] == "unchecked"
    unstated_scale = proof.replace(", OA = OB [1]", "").replace(
        "| Premise OA = OB gives a linear equation with coefficients {}\n", "")
    assert replay(problem, unstated_scale, rules, ratio_algebra=True)["status"] == "unchecked"


def test_thales_step_checks_the_parallel_cuts_and_segment_correspondence():
    setup = ("a b c = triangle a b c; p = on_line p a b; "
             "q = on_line q a c, on_pline q p b c")
    problem = setup + " ? eqratio a p p b a q q c"
    proof = """## Assumptions:
[C0] : A, B, P are collinear
[C1] : A, C, Q are collinear
[C2] : PQ ∥ BC
## Numerical checks
[N0] : A, B, C are not collinear
# Goals
AP:BP = AQ:CQ : Proved [0]
# Proof:
000. | A, B, P are collinear [C0], A, C, Q are collinear [C1], PQ ∥ BC [C2], A, B, C are not collinear [N0] =(r07 Thales Theorem I)> AP:BP = AQ:CQ [0]
# Appendix: AR deductions:
End of proof."""
    noncollinear = [{"points": ["a", "b", "c"]}]
    assert replay(problem, proof, ["r07"], noncollinear=noncollinear)["status"] == "verified"
    assert replay(problem, proof, ["r07"])["status"] == "unchecked"
    assert replay(problem, proof, [], noncollinear=noncollinear)["status"] == "unchecked"

    reversed_right_ratio = setup + " ? eqratio a p p b q c a q"
    assert replay(reversed_right_ratio, proof.replace("AQ:CQ", "CQ:AQ"), ["r07"],
                  noncollinear=noncollinear)["status"] == "unchecked"
    unrelated_parallel = setup.replace("on_pline q p b c", "on_pline q p a b")
    assert replay(unrelated_parallel + " ? eqratio a p p b a q q c", proof.replace("PQ ∥ BC", "PQ ∥ AB"),
                  ["r07"], noncollinear=noncollinear)["status"] == "unchecked"


def test_zero_premise_ratio_replay_requires_an_identity():
    setup = "a b c d = quadrangle a b c d"
    proof = angle_proof([], "AB = AB", []).replace("Angle Chasing", "Ratio Chasing")
    result = replay(setup + " ? cong a b b a", proof, [], ratio_algebra=True)
    assert result == {"status": "verified", "goal_reference": "[0]", "steps": [
        {"step": 0, "rule": "AR:ratio", "premises": [], "conclusion": "AB = AB"},
    ]}
    assert replay(setup + " ? cong a b b a", proof, [], angle_algebra=True)["status"] == "unchecked"
    forged = proof.replace("AB = AB", "AB = AC")
    assert replay(setup + " ? cong a b a c", forged, [], ratio_algebra=True)["status"] == "unchecked"
