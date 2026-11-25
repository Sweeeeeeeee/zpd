import json
from collections import Counter
from types import SimpleNamespace

import pytest

import newclid.jgex.sketch as sketch
from newclid.jgex.errors import JGEXConstructionError

from bench.latvia.acute_conditioned import (
    AUDIT,
    COSINE_TOLERANCE,
    END,
    FIRST,
    MANIFEST,
    compare_case,
    conditioned_sampler,
    counts,
)
from bench.latvia.scan_plan import sha256


def triangle(top):
    return tuple(SimpleNamespace(x=z.real, y=z.imag) for z in (0j, 2 + 0j, top))


def test_sampler_rejects_obtuse_right_and_degenerate_candidates_with_same_rng():
    candidates = iter(triangle(z) for z in (1 + 0.5j, 1 + 1j, 0j, 1 + 2j))
    generator = object()
    used_rngs = []

    def sample(_, rng):
        used_rngs.append(rng)
        return next(candidates)

    stats = Counter()
    filtered = conditioned_sampler(sample, stats)
    assert filtered((), rng=generator) == triangle(1 + 2j)
    assert used_rngs == [generator] * 4
    assert stats == {"calls": 1, "candidates": 4, "rejected": 3}


def test_sampler_rejection_is_bounded():
    stats = Counter()
    filtered = conditioned_sampler(lambda args, rng: triangle(1 + 0.5j), stats, max_candidates=3)
    with pytest.raises(JGEXConstructionError, match="No acute triangle in 3 candidates"):
        filtered((), rng=object())
    assert stats == {"calls": 1, "candidates": 3, "rejected": 3, "exhausted": 1}


def test_diagnostic_patch_uses_actual_newclid_dispatch_and_restores_it():
    declaration = "a b c = acute_triangle a b c; m = midpoint m a b ? cong a m m b"
    sampler = sketch.sketch_acute_triangle
    before = compare_case(declaration, first=49, end=50)
    assert sketch.sketch_acute_triangle is sampler
    row, = before
    assert row["rejected"] > 0
    assert row["original"]["minimum_angle_cosine"] < -COSINE_TOLERANCE
    assert row["conditioned"]["minimum_angle_cosine"] > COSINE_TOLERANCE
    assert row["original"]["outcome"] == row["conditioned"]["outcome"] == "all_goals_hold"


def test_diagnostic_restores_newclid_after_unexpected_error(monkeypatch):
    from bench.latvia import acute_conditioned

    sampler = sketch.sketch_acute_triangle

    def draw(*args):
        if sketch.sketch_acute_triangle is sampler:
            return {"outcome": "unbuilt"}
        raise RuntimeError("injected diagnostic failure")

    monkeypatch.setattr(acute_conditioned, "draw", draw)
    declaration = "a b c = acute_triangle a b c ? perp a b a c"
    with pytest.raises(RuntimeError, match="injected diagnostic failure"):
        compare_case(declaration, first=49, end=50)
    assert sketch.sketch_acute_triangle is sampler


def test_conditioned_drawing_records_validate_pairs_and_unchanged_geometries():
    artifact = AUDIT.with_name("conditioned.json")
    result = json.loads(artifact.read_text())
    earlier = json.loads(AUDIT.read_text())
    assert result["prior_acute_audit_sha256"] == sha256(AUDIT)
    assert result["input_manifest_sha256"] == sha256(MANIFEST)
    assert result["newclid_jgex_sketch_sha256"] == earlier["newclid_jgex_sketch_sha256"]
    assert {case["name"]: case["formalization_sha256"] for case in result["cases"]} == {
        case["name"]: case["formalization_sha256"] for case in earlier["records"]
    }
    draws = []
    for case in result["cases"]:
        assert [row["seed"] for row in case["drawings"]] == list(range(FIRST, END))
        draws.extend(case["drawings"])
    tests = result["summary"]
    assert len(draws) == 384
    assert counts(draws, "original") == tests["original"]
    assert counts(draws, "conditioned") == tests["conditioned"]
    assert tests["original"]["nonacute"] > tests["conditioned"]["nonacute"] == 0
    assert tests["pairs_with_rejections"] == sum(row["rejected"] > 0 for row in draws)
    for row in draws:
        assert row["candidates"] <= row["sampler_calls"] * result["candidate_cap_per_call"]
        if not row["rejected"]:
            assert row["original"] == row["conditioned"]
