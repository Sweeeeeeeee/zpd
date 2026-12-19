"""One-point results need independent existence and complete deduction checks."""
from bench import scanner_solver
from bench.difficulty_scanner_mix import check_proof
from bench.scanner_auxiliary import certify_construction
from bench.scanner_comparison import proof_checked
from pipeline.solve import SolveResult


PROBLEM = ("a b c = triangle a b c; p = midpoint p a c; q = midpoint q b c"
           " ? eqratio a p a c b q b c")
PROPOSAL = [{"clauses": ["x = midpoint x a b"], "source": "heuristics"}]
PROOF = """## Assumptions:
[C0] : X is the midpoint of AB
[C1] : P is the midpoint of AC
[C2] : Q is the midpoint of BC
# Goals
AP:AC = BQ:BC : Proved [3]
# Proof:
000. | X is the midpoint of AB [C0] =(r51 Midpoint splits in two)> AX:AB = 1/2 [0]
001. | P is the midpoint of AC [C1] =(r51 Midpoint splits in two)> AP:AC = 1/2 [1]
002. | Q is the midpoint of BC [C2] =(r51 Midpoint splits in two)> BQ:BC = 1/2 [2]
003. | AX:AB = 1/2 [0], AP:AC = 1/2 [1], BQ:BC = 1/2 [2] =(AR Deduction)> AP:AC = BQ:BC [3]
# Appendix: AR deductions:
003. | Ratio Chasing to prove AP:AC = BQ:BC:
| Premise AX:AB = 1/2 gives a linear equation with coefficients {}
| Premise AP:AC = 1/2 gives a linear equation with coefficients {}
| Premise BQ:BC = 1/2 gives a linear equation with coefficients {}
We are left with a linear equation with coefficients {} that gives AP:AC = BQ:BC
End of proof."""


def test_a_safe_proposed_midpoint_can_complete_a_fully_checked_ratio_transcript(monkeypatch):
    solution = SolveResult(solved=True, proof=PROOF, aux=PROPOSAL, depth=1, ddar_calls=2,
                           wall_time=4, peak_memory_mb=120, cpu_time=3,
                           rules_in_proof={"r51": 3, "AR:ratio": 1})
    monkeypatch.setattr(scanner_solver, "solve", lambda *args, **kwargs: solution)
    result = scanner_solver.scan_problem(PROBLEM, "one_point", "full", "ratios")
    assert result["trace_level"] == 2
    assert result["auxiliary_certificate"]["distinct_from"] == ["a", "b", "c", "p", "q"]
    assert result["goal_certificate"]["status"] == "verified"
    assert result["transcript_check"]["status"] == "verified"
    assert proof_checked(result)
    assert not proof_checked({**result, "within_easy_limits": False})
    assert not scanner_solver.scan_problem(PROBLEM, "deduction")["independently_verified"]
    solution.proof = PROOF.replace("AX:AB = 1/2 [0]", "CX:AB = 1/2 [0]", 1)
    assert not scanner_solver.scan_problem(PROBLEM, "one_point")["independently_verified"]


def test_auxiliary_existence_rejects_collinear_circle_and_existing_midpoint():
    problem = "a b c = triangle a b c; p = midpoint p a b ? cong a p b p"
    for clause in ("x = circle x a b p", "x = midpoint x a b", "a = midpoint a b c"):
        assert certify_construction(problem, [{"source": "heuristics", "clauses": [clause]}]) is None
    circle = certify_construction(problem, [{"source": "heuristics", "clauses": ["x = circle x a b c"]}])
    assert circle is not None
    assert circle.segment_is_defined("a", "x")
    assert not circle.segment_is_defined("p", "x")
    # The foot may coincide with B in a nondegenerate triangle right at B.
    foot = certify_construction(problem, [{"source": "heuristics", "clauses": ["x = foot x a b c"]}])
    assert foot is not None
    assert foot.segment_is_defined("a", "x")
    assert not foot.segment_is_defined("b", "x")


def test_decoded_midpoint_can_complete_a_checked_transcript():
    rules = scanner_solver.domain_config("full", "all")["enabled_rules"]
    proposals = [{"source": "cached", "clauses": ["x = on_bline x b a, on_line x a b"]}]
    solved = SolveResult(solved=True, proof=PROOF, aux=proposals, depth=1,
                         wall_time=4, peak_memory_mb=120, cpu_time=3)
    assert check_proof(PROBLEM, solved, rules)["status"] == "unchecked"
    assert check_proof(PROBLEM, solved, rules, decoded=True)["status"] == "verified"
    solved.proof = PROOF.replace("AX:AB = 1/2 [0]", "CX:AB = 1/2 [0]", 1)
    assert check_proof(PROBLEM, solved, rules, decoded=True)["status"] == "unchecked"


def test_decoded_intersections_require_the_right_loci_and_defined_parents():
    def certify(clause):
        return certify_construction(PROBLEM, [{"source": "cached", "clauses": [clause]}], decoded=True)

    circle = certify("x = on_bline x b c, on_bline x b a")
    assert (circle.construction, circle.parents) == ("circle", ("a", "b", "c"))
    foot = certify("x = on_tline x a b c, on_line x c b")
    assert foot.construction == "foot"
    assert not foot.segment_is_defined("b", "x")
    for unsupported in (
        "x = on_line x a b, on_bline x a c",
        "x = on_line x a c, on_bline x c a",  # p already is this midpoint
        "x = on_bline x a p, on_bline x p c",  # collinear parents
        "x = on_bline x a b, on_bline x b a",  # the same bisector twice
        "x = on_line x c b, on_tline y a b c",
        "x = on_line x c b, on_tline x p b c, on_bline x a b",
    ):
        assert certify(unsupported) is None


def test_real_circumcenter_exists_but_can_coincide_with_a_given_midpoint():
    import json

    from sympy import sqrt, simplify
    from bench.latvia.exact_coordinates import ROOT, det, point

    row = json.loads((ROOT / "results/scanner-live/paired-auxiliary.json").read_text())[1]
    construction = certify_construction(row["input"], row["aux"])
    assert construction is not None
    assert construction.parents == ("b", "c", "e")
    assert construction.segment_is_defined("f", "e")
    assert not construction.segment_is_defined("f", "e1")

    t = (sqrt(3) - 1) / 2
    a, b, c, d, e, m = point(0, -1), point(-1, 0), point(1, 0), point(t, t), point(0, 1), point(0, 0)
    assert all(simplify(delta.dot(delta)) == 2 for delta in (a - c, d - a, b - d, e - b, e - c))
    assert m == (b + c) / 2 and det(c - b, e - b) == 2
    assert (e - m).dot(c - b) == 0
    assert all((vertex - m).dot(vertex - m) == 1 for vertex in (b, c, e))
