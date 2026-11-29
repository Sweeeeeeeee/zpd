"""Verify the pedal-distance identity and two circular perpendicular dependencies."""

import json
from pathlib import Path

from sympy import expand, symbols
from bench.latvia.scan_plan import ROOT, sha256

BASE = ROOT / "results/latvia-domains/matched-mapper-omissions"
CASE = "latvia/regional/1975-76_26/grade09/p3"
RECORDS = BASE / "records" / CASE


def verify():
    ancestry = RECORDS / "ancestry.json"
    graph = json.loads(ancestry.read_text())["result"]
    hypotheses = set(graph["assumptions"])
    substitutions = {
        "AD ⟂ DP": ["A, B, D are collinear", "AB ⟂ DP"],
        "BF ⟂ FP": ["B, C, F are collinear", "BC ⟂ FP"],
    }
    if sorted(graph["cycles"]) != sorted([k] for k in substitutions):
        raise ValueError("Unexpected proof dependency cycle")
    for fact, parents in substitutions.items():
        if fact not in graph["nodes"][fact]["parents"] or not set(parents) <= hypotheses:
            raise ValueError(f"Missing the circular fact or its construction assumptions: {fact}")
    goals = [graph["nodes"][g]["expression"] for g in graph["goals"]]
    if goals != ["eqratio d p e p f p d p"]:
        raise ValueError("Different final goal")
    r, u, v, x, y = symbols("R u v x y", real=True)
    difference = r**2 * (x-u)**2 - (r**2-u*x-v*y) * (r**2-u*x+v*y)
    from_constraints = v**2 * (x**2+y**2-r**2) + (r**2-u**2-v**2) * (x**2-r**2)
    identity = expand(difference - from_constraints)
    outside = difference.subs({r:5, u:3, v:4, x:0, y:0})
    if identity != 0 or outside != -400:
        raise ValueError("Full-parameter identity or off-circle control failed")
    output = dict(case=CASE, formalization_sha256=sha256(ROOT / "problems/latvia/geometry_translated/regional/1975-76_26/grade09/p3.txt"),
                  ancestry_sha256=sha256(ancestry), original_goals=goals, restored_perpendiculars=substitutions,
                  coordinates={"O":["0","0"],"A":["u","v"],"B":["u","-v"],"P":["x","y"]},
                  scaled_residual=str(difference), circle_constraints_decomposition=str(from_constraints),
                  identity_remainder=str(identity), off_circle_scaled_residual=str(outside))
    (RECORDS / "certificate.json").write_text(json.dumps(output, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    verify()
