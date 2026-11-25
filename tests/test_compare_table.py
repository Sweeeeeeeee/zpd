import json

import pytest

from bench.compare_table import render


def record(name, proved=False):
    return dict(name=name, solved=proved, wall=3.0, load=1.0, mem=40,
                reason=None if proved else "DDAR saturated and no proposer tools are enabled")


def test_partial_comparison_counts_only_attempted_rows(tmp_path):
    folder = tmp_path / "full"
    folder.mkdir()
    (folder / "ddar.jsonl").write_text("\n".join(json.dumps(record(name)) for name in ("a", "b")))
    (folder / "heuristics.jsonl").write_text(json.dumps(record("a", True)))
    result = render(tmp_path, {"a", "b", "c"})
    assert "| Deduction | 2 / 3 | 0 | 0 | 0 | 2 |" in result
    assert "| heuristics | 1 / 2 | 1 | 0 | 0 | 0 |" in result
    (folder / "heuristics.jsonl").write_text(json.dumps(record("c", True)))
    with pytest.raises(ValueError, match="outside"):
        render(tmp_path, {"a", "b", "c"})
    (folder / "heuristics.jsonl").write_text("\n".join([json.dumps(record("a"))] * 2))
    with pytest.raises(ValueError, match="Duplicate"):
        render(tmp_path, {"a", "b", "c"})
