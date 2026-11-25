import pytest

from bench.measurement_cache import measurements


def test_resume_uses_measured_rows_and_preserves_completed_report(tmp_path):
    report = tmp_path / "run.json"
    inputs = {"seed": 1}
    with pytest.raises(InterruptedError), measurements(report, inputs) as get:
        assert get("a", 1, lambda: 42) == 42
        raise InterruptedError
    with pytest.raises(ValueError, match="changed"), measurements(report, {"seed": 9}):
        pass
    with measurements(report, inputs) as get:
        assert get("a", 1, lambda: pytest.fail("repeated measurement")) == 42
        report.write_text("complete")
    assert not report.with_suffix(".partial.json").exists()
    with pytest.raises(FileExistsError), measurements(report, inputs):
        pass
