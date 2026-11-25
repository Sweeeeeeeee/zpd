import importlib
import json
import os
import signal
from pathlib import Path
from types import SimpleNamespace

import pytest

from bench.compare_configs import config
from pipeline.solve import SolveResult


@pytest.fixture
def runner(monkeypatch):
    # The launcher includes this directory without shadowing the Kaggle API package.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "kaggle"))
    return importlib.import_module("zpd_accel.comparison")


def test_explicit_hf_and_geo_lm_device_policy(runner, tmp_path, monkeypatch):
    configs = tmp_path / "configs"
    (configs / "circles").mkdir(parents=True)
    for name in ("mid", "qwen25_1_5b", "ag1"):
        (configs / "circles" / f"{name}.json").write_text(json.dumps(config("circles", name)))
    rules = tmp_path / "ddar/configs/domains/circles.json"
    rules.parent.mkdir(parents=True)
    rules.write_text('{"ar": true}')
    checkpoint = tmp_path / "geo-lm/runs/mid/best.pt"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_bytes(b"test checkpoint")
    model = "models/hf/Qwen2.5-1.5B-Instruct"
    snapshot = tmp_path / model
    snapshot.mkdir(parents=True)
    for name in ("config.json", "tokenizer.json", "model.safetensors"):
        (snapshot / name).write_text("{}")
    training = tmp_path / "train"
    training.write_text("training")
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "CONFIG_ROOT", configs)
    monkeypatch.setattr(runner, "TRAINING", training)
    monkeypatch.setattr(runner, "ag1_inputs", lambda _: ([], {"python": "3.10.9"}))
    args = SimpleNamespace(device="cuda", hf_dtype=None, memory_mib=4096,
                           search_seconds=None, load_seconds=None)
    cuda = {"native_bfloat16": False}
    geo_cfg, geo_files, geo_placement = runner.policy_config("circles", "mid", {"kind": "geo-lm"}, args, cuda)
    assert geo_cfg["tools"]["transformer"]["class"] == runner.CUDA_GEO_ADAPTER
    assert geo_placement["device"] == "cuda:0" and checkpoint in geo_files and rules in geo_files
    assert geo_cfg["budget"]["memory_mb"] == 4096
    metadata = {"kind": "hf", "path": model}
    with pytest.raises(ValueError, match="lacks native bfloat16"):
        runner.policy_config("circles", "qwen25_1_5b", metadata, args, cuda)
    args.hf_dtype = "float16"
    hf_cfg, hf_files, placement = runner.policy_config("circles", "qwen25_1_5b", metadata, args, cuda)
    tool = hf_cfg["tools"]["qwen25_1_5b"]
    assert tool["class"] == runner.CUDA_HF_ADAPTER and tool["options"]["dtype"] == "float16"
    assert snapshot / "model.safetensors" in hf_files and training in hf_files
    assert placement == {"device": "cuda:0", "dtype": "float16"}
    ag1_cfg, _, ag1_placement = runner.policy_config("circles", "ag1", {"kind": "ag1"}, args, cuda)
    assert ag1_cfg["tools"]["ag1"]["class"] == "pipeline.ag1_tool:AG1Tool"
    assert ag1_placement == {"device": "cpu", "runtime": {"python": "3.10.9"}}
    args.device, args.hf_dtype = "cpu", None
    hf_cpu, _, placement = runner.policy_config("circles", "qwen25_1_5b", metadata, args, None)
    assert hf_cpu["tools"]["qwen25_1_5b"]["class"] == runner.HF_ADAPTER
    assert placement == {"device": "cpu", "dtype": "bfloat16"}


def test_changed_deduction_rules_reject_resume(runner, tmp_path, monkeypatch):
    config_folder = tmp_path / "configs/full"
    config_folder.mkdir(parents=True)
    (config_folder / "ddar.json").write_text(json.dumps(config("full", "ddar")))
    rule_file = tmp_path / "ddar/configs/domains/full.json"
    rule_file.parent.mkdir(parents=True)
    rule_file.write_text('{"ar": true}')
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "CONFIG_ROOT", config_folder.parent)
    monkeypatch.setattr(runner, "solve", lambda *_: SolveResult(False, None, 2, 3, 4, 0, failure_reason="exhausted"))
    args = SimpleNamespace(device="cpu", memory_mib=None, search_seconds=None, load_seconds=None)
    config_data, files, _ = runner.policy_config("full", "ddar", {}, args, None)
    run_args = (tmp_path / "output", {"one": "a", "two": "b"}, {"full": {"ddar": config_data}}, {"full": {}}, {})
    first_inputs = {path.name: runner.sha256(path) for path in files}
    assert runner.run(*run_args, first_inputs, 1) == 0
    rule_file.write_text('{"ar": false}')
    changed_inputs = {path.name: runner.sha256(path) for path in files}
    with pytest.raises(ValueError, match="saved inputs.*changed"):
        runner.run(*run_args, changed_inputs, None)


def test_incomplete_hf_snapshot_requires_every_shard(runner, tmp_path):
    for name in ("config.json", "tokenizer.json", "model-01.safetensors"):
        (tmp_path / name).write_text("{}")
    index = tmp_path / "model.safetensors.index.json"
    index.write_text(json.dumps({"weight_map": {"a": "model-01.safetensors", "b": "model-02.safetensors"}}))
    with pytest.raises(FileNotFoundError, match="model-02.safetensors"):
        runner.hf_files(tmp_path)
    (tmp_path / "model-02.safetensors").write_text("{}")
    assert {p.name for p in runner.hf_files(tmp_path)} == {p.name for p in tmp_path.iterdir()}


def test_cuda_detection_requires_usable_runtime(runner):
    cpu_torch = SimpleNamespace(version=SimpleNamespace(cuda=None))
    with pytest.raises(RuntimeError, match="No CUDA device"):
        runner.cuda_details(cpu_torch)
    properties = SimpleNamespace(name="T4 mock", major=7, minor=5, total_memory=16 * 1024**3)
    cuda = SimpleNamespace(is_available=lambda: True, get_device_properties=lambda _: properties,
                           is_bf16_supported=lambda *, including_emulation: including_emulation)
    gpu_torch = SimpleNamespace(version=SimpleNamespace(cuda="12.4"), cuda=cuda)
    assert runner.cuda_details(gpu_torch) == {
        "torch_cuda": "12.4", "device": "cuda:0", "gpu": "T4 mock", "compute_capability": [7, 5],
        "device_memory_mib": 16384, "native_bfloat16": False,
    }


def test_cuda_model_and_hf_prompt_tensor_placement(runner, monkeypatch):
    devices = importlib.import_module("zpd_accel.devices")

    class Model:
        def to(self, device):
            self.device = device
            return self

        def generate(self, input_ids, **kwargs):
            assert input_ids.device == self.device == "cuda:0"
            assert kwargs["tokenizer"].pad_token_id == 1
            return SimpleNamespace(sequences_scores=None, sequences=[[1, 2]])

    class Encoding(dict):
        def to(self, device):
            self["input_ids"].device = device
            return self

    class Tokenizer:
        pad_token_id = 1

        def __call__(self, _prompt, return_tensors=None, **_):
            if return_tensors == "pt":
                return Encoding(input_ids=SimpleNamespace(shape=(1, 1), device="cpu"))
            return {"input_ids": [1]}

        def decode(self, _tokens, **_):
            return "coll a b x ;"

    def geo_init(self, device, **_):
        assert device == "cpu"
        self.model = Model()

    def hf_init(self, **_):
        from contextlib import nullcontext

        self.model = Model()
        self.tok = Tokenizer()
        self.torch = SimpleNamespace(no_grad=nullcontext)
        self.beam_size = self.max_new_tokens = 4
        self.prompt_style = "genesisgeo"

    monkeypatch.setattr(devices.TransformerTool, "__init__", geo_init)
    monkeypatch.setattr(devices.HFLMTool, "__init__", hf_init)
    assert devices.CUDATransformerTool(checkpoint="mock").model.device == "cuda:0"
    hf = devices.CUDAHFLMTool(model="mock")
    assert hf.propose_raw("test problem", "x") == [("x : coll a b x", 0.0)]
    assert hf.tok("text") == {"input_ids": [1]}


def test_comparison_resumes_and_checks_identity(runner, tmp_path, monkeypatch):
    calls = []

    def solve(problem, policy):
        calls.append((problem, policy["name"]))
        proved = problem == "easy statement" or policy["name"] == "heuristics"
        aux = [{"clauses": ["x = midpoint x a b"]}] if policy["name"] == "heuristics" else []
        return SolveResult(proved, "proof" if proved else None, 2, 3, 4, len(aux), aux=aux,
                           failure_reason=None if proved else "exhausted")

    monkeypatch.setattr(runner, "solve", solve)
    policies = {"ddar": {"name": "ddar"}, "heuristics": {"name": "heuristics"}}
    cases = {"easy": "easy statement", "hard": "hard statement"}
    args = (tmp_path, cases, {"circles": policies}, {"circles": {}}, {})
    assert runner.run(*args, {"config": "v1"}, 1) == 0
    assert calls == [("easy statement", "ddar")]
    assert (tmp_path / "circles.partial.json").is_file()
    with pytest.raises(ValueError, match="saved inputs.*changed"):
        runner.run(*args, {"config": "v2"}, None)
    assert runner.run(*args, {"config": "v1"}, None) == 0
    assert calls == [("easy statement", "ddar"), ("hard statement", "ddar"), ("hard statement", "heuristics")]
    output = tmp_path / "circles.json"
    report = json.loads(output.read_text())
    assert report["summary"]["heuristics"] == {"measured": 1, "proved": 1,
                                               "with_auxiliary_construction": 1, "failure_reasons": {}}
    assert not (tmp_path / "circles.partial.json").exists()
    assert runner.run(*args, {"config": "v1"}, None) == 0
    assert len(calls) == 3
    output.write_text(json.dumps({**report, "measurements": report["measurements"][:-1]}))
    with pytest.raises(ValueError, match="does not cover"):
        runner.run(*args, {"config": "v1"}, None)
    report["summary"]["heuristics"]["proved"] = 10
    output.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="Summary disagrees"):
        runner.run(*args, {"config": "v1"}, None)


def test_signal_saves_current_cell_before_stop(runner, tmp_path, monkeypatch):
    previous = signal.getsignal(signal.SIGTERM)

    def solve(*_):
        os.kill(os.getpid(), signal.SIGTERM)
        return SolveResult(False, None, 2, 3, 4, 0, failure_reason="exhausted")

    monkeypatch.setattr(runner, "solve", solve)
    cases = {"first": "a", "second": "b"}
    assert runner.run(tmp_path, cases, {"circles": {"ddar": {}}}, {"circles": {}}, {}, {}, None) == 143
    assert signal.getsignal(signal.SIGTERM) == previous
    partial = json.loads((tmp_path / "circles.partial.json").read_text())
    assert list(partial["rows"]) == [json.dumps(["first", "ddar"])]
    assert not (tmp_path / "circles.json").exists()
