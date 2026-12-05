"""Portable experiment setup checks. These tests never allocate or execute a model."""
import gzip
import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "geo-lm/scripts/palaist.py"
spec = importlib.util.spec_from_file_location("geo_training_wizard", SCRIPT)
wizard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wizard)


def test_larger_swiglu_and_gelu_configs_are_parameter_matched_without_torch(tmp_path):
    catalog = wizard.read_json(wizard.PRESETS)
    models = {k: wizard.ModelConfig.from_dict(catalog["model_defaults"] | v)
              for k, v in catalog["models"].items()}
    assert models["small"].parameter_count() == 11_211_648
    assert models["medium"].parameter_count() == models["medium-gated"].parameter_count() == 32_745_024
    assert models["medium"].hidden_width == 2304 and models["medium-gated"].hidden_width == 1536
    assert models["large"].parameter_count() == 86_133_504
    run = subprocess.run([sys.executable, "-S", str(SCRIPT), "--profile", "medium-gated",
                          "--plan", "--microbatch", "8", "--out", str(tmp_path / "run")],
                         capture_output=True, text=True, check=True)
    assert "8 × 8" in run.stdout
    assert not (tmp_path / "run").exists()


def test_heldout_groups_are_stable_across_renaming_and_cache_corruption_is_detected(tmp_path):
    a = "a :; b :; c : coll a b c, cong a c b c ? cong a c b c <aux> d : coll a d b"
    b = "z :; x :; y : cong z y x y, coll z x y ? coll z x y <aux> k : coll x k y"
    assert wizard.figure_split(a) == wizard.figure_split(b)
    rows = {k: [] for k in wizard.SPLITS}
    for size in range(1, 200):
        # Distinct figure structures, independent of how their points are spelled.
        row = "; ".join(f"p{i} :" for i in range(size)) + " ? test p0 <aux> x : coll p0 x x\n"
        rows[wizard.figure_split(row)].append(row)
        if all(rows.values()):
            break
    hashes = {k: hashlib.sha256("".join(v).encode()).hexdigest() for k, v in rows.items()}
    archive = tmp_path / "source.gz"
    with gzip.open(archive, "wt", encoding="utf-8") as stream:
        stream.writelines(row for rs in rows.values() for row in rs)
    root = tmp_path / "cache"
    sha = wizard.digest(archive)
    out, split = wizard.prepare_split(archive, root, sha, hashes)
    assert split["rows"] == {k: len(v) for k, v in rows.items()}
    assert wizard.prepare_split(archive, root, sha, hashes)[1] == split
    (out / "test.txt").write_text("changed")
    with pytest.raises(ValueError, match="kontrolsummām|atšķiras"):
        wizard.prepare_split(archive, root, sha, hashes)


def test_resource_selection_keeps_effective_batch_and_never_resizes_below_one():
    model = wizard.ModelConfig(n_embd=768, n_head=12, n_layer=12)
    for free in (2, 8, 24, 80):
        micro = wizard.microbatch_for(model, {"device": "cuda", "free_gib": free}, None, 64)
        assert micro >= 1 and 64 % micro == 0
    with pytest.raises(ValueError):
        wizard.microbatch_for(model, {"device": "cpu"}, 3, 64)


def test_recovery_keeps_only_committed_measurements_and_best(tmp_path):
    from geo_lm.train import recover_best, recover_log

    best = tmp_path / "best.pt"
    best.write_bytes(b"old marker")
    committed = tmp_path / "best.250.pending.pt"
    committed.write_bytes(b"committed marker")
    speculative = tmp_path / "best.500.pending.pt"
    speculative.write_bytes(b"uncommitted marker")
    recover_best(tmp_path, 250)
    assert best.read_bytes() == b"committed marker"
    assert not committed.exists() and not speculative.exists()
    log = tmp_path / "log.jsonl"
    log.write_bytes(b'{"step":250}\n{"step":300}\n{"step"')
    recover_log(log, 250)
    assert log.read_bytes() == b'{"step":250}\n'
    log.write_bytes(b'{"step":250}\n{"step"')
    recover_log(log, 250)
    assert log.read_bytes() == b'{"step":250}\n'


def test_private_runtime_is_reused_and_cpu_setup_uses_the_cpu_index(tmp_path, monkeypatch):
    import os
    import venv

    runtime = tmp_path / "private"
    scripts = runtime / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    installed = False
    commands = []

    def make_env(builder, directory):
        assert Path(directory) == runtime
        scripts.mkdir()
        python.touch()

    def run(command, **kwargs):
        nonlocal installed
        commands.append(command)
        if "import numpy, torch" in command:
            return subprocess.CompletedProcess(command, 0 if installed else 1)
        if "--torch-backend" in command:
            assert command[-3:] == ["cpu", "torch", "numpy"]
            installed = True
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(wizard, "RUNTIME_ENV", runtime)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(venv.EnvBuilder, "create", make_env)
    monkeypatch.setattr(subprocess, "run", run)
    assert wizard.managed_python("cpu", install=False) is None
    assert not runtime.exists()
    assert wizard.managed_python("cpu", install=True) == python
    before = len(commands)
    assert wizard.managed_python("auto", install=False) == python
    assert len(commands) == before + 1
    assert commands[-1][-1] == "import numpy, torch"
