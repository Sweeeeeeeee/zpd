import subprocess
import sys
from pathlib import Path

import pytest

from bench.dataset import read_problems


@pytest.mark.parametrize(("data", "message"), [
    ("case1\na ? b\ncase2\n", "missing problem text"),
    ("case1\na ? b\ncase1\nc ? d\n", "duplicate problem ID"),
])
def test_malformed_dataset_is_reported(tmp_path, data, message):
    file = tmp_path / "dataset.txt"
    file.write_text(data)
    with pytest.raises(ValueError, match=message):
        read_problems(file)


def test_unknown_filter_fails_before_creating_output(tmp_path):
    dataset = tmp_path / "dataset"
    dataset.write_text("case1\na ? b\n")
    keep = tmp_path / "ids"
    keep.write_text("case2\n")
    output = tmp_path / "run.jsonl"
    result = subprocess.run(
        [sys.executable, "bench/sweep.py", str(dataset), "pipeline/configs/ddar_only.json",
         str(output), "--only", str(keep)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
    )
    assert result.returncode != 0 and "case2" in result.stderr
    assert not output.exists()


def test_construction_depth_uses_only_goal_dependencies_and_original_points():
    from bench.construction_depth import goal_depth, score_pairs

    # Liekā konstrukcija un priekšā pateiktais palīgpunkts nedrīkst mainīt dziļumu.
    setup = ("a@0_0 b c = triangle a b c; m = midpoint m a b; n = midpoint n b m; "
             "k = midpoint k n c | z = midpoint z m n")
    assert goal_depth(setup + " ? cong n m n b") == 2
    assert goal_depth(setup + " ? diff a c") == 0
    with pytest.raises(ValueError, match="mērķī|Mērķī"):
        goal_depth(setup + " ? coll z a b")
    # Divi viena uzdevuma pieraksti atrodas katrs savā secības pusē.
    assert score_pairs([{"punktu_summa": 7, "dziļumi": [2, 4]},
                        {"punktu_summa": 5, "dziļumi": [3]}]) == {"neizšķirti": 1}
