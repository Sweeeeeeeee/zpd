import json
import math

import pytest

from bench.latvia.acute_drawings import COSINE_TOLERANCE, DRAWINGS, MANIFEST, angle_cosines
from bench.latvia.scan_plan import sha256


@pytest.mark.parametrize(("vertex", "sign"), [(1 + 2j, 1), (1 + 1j, 0), (1 + 0.5j, -1)])
def test_angle_cosines_respect_geometry_and_similarity(vertex, sign):
    coords = [0j, 2 + 0j, vertex]
    expected = (abs(vertex) ** 2 - 2) / abs(vertex) ** 2
    cosines = angle_cosines(coords)
    assert cosines[-1] == pytest.approx(expected, abs=1e-12)
    assert cosines[0] > 0 and cosines[1] > 0
    observed_sign = (cosines[-1] > COSINE_TOLERANCE) - (cosines[-1] < -COSINE_TOLERANCE)
    assert observed_sign == sign
    assert angle_cosines([3j * z.conjugate() + 1 + 2j for z in coords]) == pytest.approx(cosines)


def test_acute_audit_keeps_source_conditions_distinct_from_encoded_goal_outcomes():
    artifact = DRAWINGS.parent / "acute-drawings" / "drawings.json"
    output = json.loads(artifact.read_text())
    assert output["input_manifest_sha256"] == sha256(MANIFEST)
    assert output["archived_drawings_sha256"] == sha256(DRAWINGS)
    baseline = {r["name"]: r for r in json.loads(DRAWINGS.read_text())["records"]}
    observed = output["records"]
    assert len(observed) == 6
    assert sum(r["all_goals_hold"] for r in observed) == 372
    assert sum(len(r["unbuilt"]) for r in observed) == 12
    assert sum(len(r["violations"]) for r in observed) == 20
    for row in observed:
        assert {key: value for key, value in row.items() if key != "violations"} == baseline[row["name"]]
        for witness in row["violations"]:
            assert witness["seed"] in {49, 78, 79, 84}
            assert witness["seed"] not in row["unbuilt"]
            assert witness["classification"] == "obtuse"
            assert witness["all_encoded_goals_hold"]
            assert min(witness["cosines"]) < -COSINE_TOLERANCE
            assert max(witness["angles_degrees"]) > 92
            assert sum(witness["angles_degrees"]) == pytest.approx(180)
            for cosine, angle in zip(witness["cosines"], witness["angles_degrees"]):
                assert math.degrees(math.acos(cosine)) == pytest.approx(angle)
