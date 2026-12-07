"""Exercise the overnight scheduler and handoff without importing PyTorch or training."""
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import overnight


@pytest.fixture
def queue(tmp_path, monkeypatch):
    root = tmp_path / "overnight"
    root.mkdir()
    monkeypatch.setattr(overnight, "OUT", root)
    config = overnight.palaist.read_json(overnight.palaist.PRESETS)
    args = SimpleNamespace(threads=2, data_dir=tmp_path)
    facts = {"device": "cpu"}
    budget = SimpleNamespace(deadline=float("inf"))
    state = {"version": overnight.STATE_VERSION, "runs": {}}
    return root, config, args, facts, budget, state


def test_pilots_precede_seed_matched_full_runs(queue):
    _, config, *_ = queue
    rounds = overnight.job_rounds(config)
    pilots, full, repeat = next(rounds), next(rounds), next(rounds)
    assert [job.profile for job in pilots] == ["small", "medium-gated", "medium", "large"]
    assert [job.profile for job in pilots] == [job.profile for job in full]
    assert {(j.steps, j.snapshot_every, j.snapshot_keep) for j in pilots} == {(1000, 250, 4)}
    assert {(j.steps, j.snapshot_every, j.snapshot_keep) for j in full} == {(10000, 1000, 5)}
    assert {j.seed for j in pilots} == {0}
    assert {j.seed for j in full} == {1}
    assert {j.seed for j in repeat} == {2}


def test_restart_after_early_interrupt_and_build_shareable_results(queue, monkeypatch):
    root, config, args, facts, budget, state = queue
    job = next(overnight.job_rounds(config))[0]
    attempts = []

    def fake_train(options, preset, model, source_sha, hardware, microbatch, *, deadline):
        run = options.out
        run.mkdir()
        attempts.append(run)
        manifest = {"profile": options.profile, "train": dict(preset["train"], seed=options.seed)}
        (run / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
        if len(attempts) == 1:
            (run / "log.jsonl").write_text('{"event":"start","step":0}\n', encoding="utf-8")
            raise KeyboardInterrupt
        (run / "best.pt").write_bytes(b"fixture weights")
        (run / "last.pt").write_bytes(b"fixture checkpoint")
        (run / "log.jsonl").write_text(
            '{"event":"eval","step":1000,"val_loss":0.5}\n{"event":"finish","step":1000}\n',
            encoding="utf-8",
        )
        return {"step": 1000}

    monkeypatch.setattr(overnight.palaist, "run_experiment", fake_train)
    monkeypatch.setattr(overnight.shutil, "disk_usage", lambda _: SimpleNamespace(free=100 * 1024**3))
    inputs = (job, args, config, "fixture", facts, budget, state)
    with pytest.raises(KeyboardInterrupt):
        overnight.run_job(*inputs)
    assert overnight.run_job(*inputs) == "complete"
    assert overnight.run_job(*inputs) == "complete"
    assert len(attempts) == 2
    assert attempts[0] != attempts[1] and (attempts[0] / "log.jsonl").exists()
    with zipfile.ZipFile(root / "SEND-RESULTS.zip") as archive:
        assert not any(name.endswith(".pt") for name in archive.namelist())
        assert (attempts[1] / "best.pt").relative_to(root).as_posix() in archive.read("WEIGHTS.txt").decode()
        assert "False" in archive.read("runs.csv").decode()
        assert "True" in archive.read("runs.csv").decode()


def test_closed_time_is_excluded_from_saved_budget(tmp_path, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(overnight.time, "monotonic", lambda: clock[0])
    path = tmp_path / "budget.json"
    previous = overnight.Budget(path)
    clock[0] += 300
    previous.save()
    clock[0] += 7200
    reopened = overnight.Budget(path)
    assert reopened.prior == 300
    assert reopened.deadline - clock[0] == 12 * 3600 - 300
