"""The published drawing with a false intermediate angle must never earn verified steps."""

import json

import sympy as sp

from bench.latvia.exact_coordinates import Diagram, ROOT, point
from bench.latvia.guided_branch_witness import BASE, NAME, SETUP
from bench.latvia.guided_exact_steps import predicate
from bench.scanner_replay import replay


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
