"""Train a GeoTransformer on `PROBLEM <aux> AUX` text files.

    python -m geo_lm.train --config configs/train_tiny.json          # ~1 min CPU smoke run
    python -m geo_lm.train --config configs/train_small.json
    python -m geo_lm.train --config configs/train_small.json --lr 1e-3 --max_steps 5000

Every TrainConfig field can be set in the JSON file and overridden on the
command line. Relative paths in the JSON file are resolved against the file's
own directory.

Writes to out_dir:
    last.pt      latest checkpoint (model, tokenizer, optimizer, step); resumed automatically
    best.pt      checkpoint with the lowest validation loss
    step-NNNNNN.pt  optional numbered checkpoints for inference
    log.jsonl    one JSON line per log / eval event
    config.json  the resolved training config

Loss is computed only on the auxiliary construction and <eos>, not the problem.
Evaluation reports validation loss and greedy exact-match accuracy of the
predicted auxiliary construction on held-out examples.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import math
import platform
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import torch

from .checkpoint import load_checkpoint, save_checkpoint
from .config import ModelConfig
from .model import create_model, pick_device
from .tokenizer import AUX, GeoTokenizer, normalize


@dataclass
class TrainConfig:
    model_config: str = "model_small.json"
    train_data: str = "../../data/genesisgeo/train.txt"
    val_data: str = "../../data/genesisgeo/val.txt"
    out_dir: str = "../runs/small"
    lr: float = 3e-4
    min_lr: float = 3e-5
    warmup_steps: int = 200
    weight_decay: float = 0.1
    beta1: float = 0.9
    beta2: float = 0.95
    grad_clip: float = 1.0
    batch_size: int = 32
    grad_accum: int = 1
    max_steps: int = 20000
    log_every: int = 50
    eval_every: int = 1000
    ckpt_every: int = 1000
    eval_generate: int = 200  # val examples decoded greedily for exact-match (0 = skip)
    max_examples: int = 0  # use only the first N training examples (0 = all)
    device: str = "auto"
    num_threads: int = 0  # torch CPU threads (0 = torch default)
    seed: int = 0
    resume: bool = True
    precision: str = "auto"  # fp32, native CUDA bf16 or automatic selection
    token_weighted_accum: bool = False  # keep historical microbatch averaging as default
    inference_only_best: bool = False   # last.pt always includes optimizer and RNG
    snapshot_every: int = 0  # optimizer steps between weight snapshots (0 = disabled)
    snapshot_keep: int = 0   # retain this many numbered snapshots (0 = all)

    @classmethod
    def load(cls, path: str | None, overrides: dict) -> "TrainConfig":
        data: dict = {}
        base = Path.cwd()
        if path:
            data = json.loads(Path(path).read_text())
            data = {k: v for k, v in data.items() if not k.startswith("_")}
            base = Path(path).resolve().parent
        unknown = set(data) - {f.name for f in dataclasses.fields(cls)}
        if unknown:
            raise ValueError(f"unknown training config keys: {sorted(unknown)}")
        for key in ("model_config", "train_data", "val_data", "out_dir"):
            if key in data:
                data[key] = str((base / data[key]).resolve())
        data.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**data)


def read_pairs(path: str | Path, limit: int = 0) -> list[tuple[str, str]]:
    """Lines of `PROBLEM <aux> AUX` -> [(problem, aux)]."""
    pairs = []
    with open(path) as f:
        for line in f:
            problem, sep, aux = line.strip().partition(AUX)
            if sep and problem.strip() and aux.strip():
                pairs.append((problem.strip(), aux.strip()))
                if limit and len(pairs) >= limit:
                    break
    return pairs


def encode_all(tok: GeoTokenizer, pairs, context: int) -> tuple[list[tuple[list[int], int]], int]:
    """Encode examples; drop those longer than context + 1 (input is seq[:-1])."""
    out, dropped = [], 0
    for problem, aux in pairs:
        seq, start = tok.encode_example(problem, aux)
        if len(seq) - 1 > context:
            dropped += 1
            continue
        out.append((seq, start))
    return out, dropped


def make_batch(examples, pad_id: int, device) -> tuple[torch.Tensor, torch.Tensor]:
    T = max(len(s) for s, _ in examples) - 1
    x = torch.full((len(examples), T), pad_id, dtype=torch.long)
    y = torch.full((len(examples), T), -100, dtype=torch.long)
    for i, (seq, start) in enumerate(examples):
        s = torch.tensor(seq)
        x[i, : len(s) - 1] = s[:-1]
        target = s[1:].clone()
        target[: start - 1] = -100  # loss only on the auxiliary construction + <eos>
        y[i, : len(s) - 1] = target
    return x.to(device), y.to(device)


def batches(examples, batch_size: int, rng: random.Random):
    """Endless length-bucketed batches: shuffle, sort chunks by length, shuffle batches."""
    while True:
        order = list(range(len(examples)))
        rng.shuffle(order)
        chunk = batch_size * 50
        out = []
        for i in range(0, len(order), chunk):
            part = sorted(order[i : i + chunk], key=lambda j: len(examples[j][0]))
            out.extend(part[k : k + batch_size] for k in range(0, len(part), batch_size))
        rng.shuffle(out)
        for b in out:
            yield [examples[j] for j in b]


def lr_at(step: int, cfg: TrainConfig) -> float:
    if step < cfg.warmup_steps:
        return cfg.lr * (step + 1) / cfg.warmup_steps
    progress = min(1.0, (step - cfg.warmup_steps) / max(1, cfg.max_steps - cfg.warmup_steps))
    return cfg.min_lr + 0.5 * (cfg.lr - cfg.min_lr) * (1 + math.cos(math.pi * progress))


def training_precision(device, requested: str) -> str:
    if requested not in ("auto", "fp32", "bf16"):
        raise ValueError("precision must be auto, fp32 or bf16")
    if requested == "fp32":
        return "fp32"
    native = False
    if device.type == "cuda":
        try:
            native = torch.cuda.is_bf16_supported(including_emulation=False)
        except TypeError:  # Older NVIDIA PyTorch builds lack the argument.
            native = torch.cuda.get_device_capability(device)[0] >= 8 and torch.cuda.is_bf16_supported()
    if requested == "bf16" and not native:
        raise ValueError("bf16 requires a CUDA device with native bfloat16 support")
    return "bf16" if native else "fp32"


def recover_log(path, step, *, pending_eval=False):
    """Keep only complete measurements from updates included in last.pt."""
    if not path.exists():
        return
    with path.open("rb+") as stream:
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line:
                break
            event = json.loads(line) if line.endswith(b"\n") else None
            if (event is None or event.get("step", 0) > step
                    or (pending_eval and event.get("step") == step and event.get("event") == "eval")):
                stream.truncate(offset)
                break


def recover_best(out, best_step):
    """Publish a staged best only after the checkpoint containing that decision committed."""
    for path in out.glob("best.*.pending.pt"):
        if path.name == f"best.{best_step}.pending.pt":
            path.replace(out / "best.pt")
        else:
            path.unlink()  # last.pt predates this interrupted evaluation


def _deadline_reached(deadline: float | None) -> bool:
    return deadline is not None and time.monotonic() >= deadline


@torch.no_grad()
def evaluate(model, tok, val_examples, val_pairs, cfg: TrainConfig, device,
             *, deadline: float | None = None) -> dict | None:
    model.eval()
    try:
        total, count = 0.0, 0
        for i in range(0, len(val_examples), cfg.batch_size):
            if _deadline_reached(deadline):
                return None
            x, y = make_batch(val_examples[i : i + cfg.batch_size], tok.pad_id, device)
            _, loss = model(x, y)
            n = int((y != -100).sum())
            total += loss.item() * n
            count += n
        result = {"val_loss": total / max(count, 1)}
        if cfg.eval_generate and val_pairs:
            hits = 0
            sample = val_pairs[: cfg.eval_generate]
            for problem, aux in sample:
                if _deadline_reached(deadline):
                    return None
                prompt = torch.tensor(tok.encode_prompt(problem))
                room = model.cfg.context_length - len(prompt)
                if room <= 0:
                    continue
                out = model.generate(prompt, max_new_tokens=min(room, 128), eos_id=tok.eos_id)
                pred = tok.decode(out[0, len(prompt) :].tolist())
                hits += pred == normalize(aux)
            result["exact_match"] = hits / len(sample)
        return result
    finally:
        model.train()


def train(cfg: TrainConfig, *, deadline: float | None = None) -> dict:
    """Train until completion or checkpoint at a monotonic time deadline."""
    if cfg.snapshot_every < 0 or cfg.snapshot_keep < 0:
        raise ValueError("snapshot interval and retention must be nonnegative")
    session_start = time.monotonic()
    cpu_start = time.process_time()
    random.seed(cfg.seed)
    torch.manual_seed(cfg.seed)
    if cfg.num_threads:
        torch.set_num_threads(cfg.num_threads)
    device = pick_device(cfg.device)
    if device.type == "cpu":
        _limit_malloc_growth()
    precision = training_precision(device, cfg.precision)
    out = Path(cfg.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(dataclasses.asdict(cfg), indent=2) + "\n")

    train_pairs = read_pairs(cfg.train_data, cfg.max_examples)
    val_pairs = read_pairs(cfg.val_data)
    model_cfg = ModelConfig.from_json(cfg.model_config)

    step, best, best_step = 0, float("inf"), None
    ckpt_path = out / "last.pt"
    if cfg.resume and ckpt_path.exists():
        model, tok, ckpt = load_checkpoint(ckpt_path, map_location="cpu")
        # The model now owns a copy. Do not retain duplicate weights on the host.
        del ckpt["model_state"]
        model.to(device).train()
        step = ckpt["step"] or 0
        best = ckpt["extra"].get("best_val_loss", best)
        best_step = ckpt["extra"].get("best_step")
        print(f"resumed from {ckpt_path} at step {step}")
    else:
        tok = GeoTokenizer.build(p + " " + a for p, a in train_pairs)
        model = create_model(model_cfg, tok).to(device)
        ckpt = None

    saved = ckpt["extra"] if ckpt else {}
    pending_eval = saved.get("pending_eval", False)
    stage_best = cfg.inference_only_best or deadline is not None or saved.get("stage_best", False)
    if stage_best and ckpt is not None:
        recover_best(out, best_step)
        recover_log(out / "log.jsonl", step, pending_eval=pending_eval)

    def log(event: dict) -> None:
        with (out / "log.jsonl").open("a") as log_file:
            log_file.write(json.dumps(event) + "\n")
        print(" ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in event.items()), flush=True)

    def resources() -> dict:
        usage = {"session_seconds": time.monotonic() - session_start, "session_cpu_s": time.process_time() - cpu_start}
        if sys.platform in ("linux", "darwin"):
            import resource
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            usage["process_peak_rss_mib"] = rss / (2**20 if sys.platform == "darwin" else 1024)
        if device.type == "cuda":
            usage["peak_cuda_allocated_mib"] = torch.cuda.max_memory_allocated(device) / 2**20
            usage["peak_cuda_reserved_mib"] = torch.cuda.max_memory_reserved(device) / 2**20
        return usage

    train_ex, dropped = encode_all(tok, train_pairs, model.cfg.context_length)
    val_ex, val_dropped = encode_all(tok, val_pairs, model.cfg.context_length)
    if not train_ex or not val_ex:
        raise ValueError("training and validation must each contain examples that fit the context length")
    unk = sum(s.count(tok.unk_id) for s, _ in val_ex)
    decay = [p for p in model.parameters() if p.dim() >= 2]
    no_decay = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW(
        [{"params": decay, "weight_decay": cfg.weight_decay},
         {"params": no_decay, "weight_decay": 0.0}],
        lr=cfg.lr, betas=(cfg.beta1, cfg.beta2),
    )
    has_optimizer = ckpt is not None and "optimizer_state" in ckpt
    if has_optimizer:
        opt.load_state_dict(ckpt.pop("optimizer_state"))

    use_amp = precision == "bf16"
    # Older checkpoints started a new shuffle at seed + step on resume.
    batch_seed = saved.get("batch_seed", cfg.seed + step)
    consumed = saved.get("batches_consumed", 0)
    stream = batches(train_ex, cfg.batch_size, random.Random(batch_seed))
    for _ in range(consumed):
        next(stream)
    if "torch_rng" in saved:
        torch.set_rng_state(saved["torch_rng"].cpu())
    if device.type == "cuda" and "cuda_rng" in saved:
        torch.cuda.set_rng_state(saved["cuda_rng"].cpu(), device)
    if device.type == "mps" and "mps_rng" in saved:
        torch.mps.set_rng_state(saved["mps_rng"].cpu())
    model.train()
    running = saved.get("loss_avg")

    def checkpoint(path: Path) -> None:
        state = {
            "best_val_loss": best, "best_step": best_step, "train_config": dataclasses.asdict(cfg),
            "batch_seed": batch_seed, "batches_consumed": consumed,
            "torch_rng": torch.get_rng_state(), "loss_avg": running,
        }
        if stage_best:
            state["stage_best"] = True
        if pending_eval:
            state["pending_eval"] = True
        if device.type == "cuda":
            state["cuda_rng"] = torch.cuda.get_rng_state(device)
        if device.type == "mps":
            state["mps_rng"] = torch.mps.get_rng_state()
        save_checkpoint(path, model, tok, opt, step=step, extra=state)

    last_saved = (step, pending_eval) if has_optimizer and "torch_rng" in saved else None

    def save_last() -> None:
        nonlocal last_saved
        checkpoint(ckpt_path)
        last_saved = step, pending_eval

    def pause() -> dict:
        if last_saved != (step, pending_eval):
            save_last()
        log({"event": "pause", "step": step, **resources()})
        return {"paused": True, "step": step}

    def snapshot_due() -> bool:
        return cfg.snapshot_every > 0 and step > 0 and (step % cfg.snapshot_every == 0 or step == cfg.max_steps)

    def snapshot(*, replace: bool = True) -> None:
        path = out / f"step-{step:06d}.pt"
        if replace or not path.is_file():
            save_checkpoint(path, model, tok, step=step)
        if cfg.snapshot_keep:
            snapshots = sorted(
                (int(p.stem[5:]), p) for p in out.glob("step-*.pt") if p.stem[5:].isdecimal()
            )
            for _, old in snapshots[:-cfg.snapshot_keep]:
                old.unlink()

    def finish_step() -> bool:
        nonlocal best, best_step, pending_eval
        pending_best = None
        if pending_eval:
            result = evaluate(model, tok, val_ex, val_pairs, cfg, device, deadline=deadline)
            if result is None:
                return False
            pending_eval = False
            if not math.isfinite(result["val_loss"]):
                raise FloatingPointError(f"non-finite validation loss at step {step}")
            if result["val_loss"] < best:
                best, best_step = result["val_loss"], step
                best_path = out / "best.pt"
                if stage_best:
                    pending_best = best_path = out / f"best.{step}.pending.pt"
                if cfg.inference_only_best:
                    save_checkpoint(best_path, model, tok, step=step, extra={"best_val_loss": best})
                else:
                    checkpoint(best_path)
            log({"event": "eval", "step": step, **result, "best_val_loss": best, **resources()})
        make_snapshot = snapshot_due()
        if (pending_best or make_snapshot or last_saved == (step, True)
                or step % cfg.ckpt_every == 0 or step == cfg.max_steps):
            save_last()
        if pending_best:
            pending_best.replace(out / "best.pt")
        if make_snapshot:
            snapshot()
        return True

    # Leave an atomic resume point before the first update in a scheduled run.
    if stage_best and ckpt is None:
        save_last()
    log({"event": "start", "device": str(device), "precision": precision,
         "torch_version": str(torch.__version__), "python_version": platform.python_version(),
         "threads": torch.get_num_threads(), "params": model.num_parameters(),
         "vocab": len(tok), "train": len(train_ex), "val": len(val_ex),
         "dropped_too_long": dropped + val_dropped, "val_unk_tokens": unk, "step": step})
    t0, seen_tokens = time.monotonic(), 0

    if pending_eval:
        if not finish_step():
            return pause()
    elif snapshot_due():
        # A previous interruption may have landed between the two atomic writes.
        if step < cfg.max_steps and _deadline_reached(deadline):
            return pause()
        snapshot(replace=False)

    while step < cfg.max_steps:
        if _deadline_reached(deadline):
            return pause()
        for group in opt.param_groups:
            group["lr"] = lr_at(step, cfg)
        loss_sum = 0.0
        microbatches = [next(stream) for _ in range(cfg.grad_accum)]
        consumed += len(microbatches)
        targets = [sum(len(seq) - start for seq, start in batch) for batch in microbatches]
        total_targets = sum(targets)
        for batch, target_count in zip(microbatches, targets):
            x, y = make_batch(batch, tok.pad_id, device)
            with torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_amp):
                _, loss = model(x, y)
            weight = target_count / total_targets if cfg.token_weighted_accum else 1 / cfg.grad_accum
            (loss * weight).backward()
            loss_sum += loss.item() * weight
        seen_tokens += total_targets
        if not math.isfinite(loss_sum):
            raise FloatingPointError(f"non-finite training loss before optimizer step {step + 1}")
        if cfg.grad_clip:
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.grad_clip, error_if_nonfinite=True)
        opt.step()
        opt.zero_grad(set_to_none=True)
        step += 1
        running = loss_sum if running is None else 0.9 * running + 0.1 * loss_sum

        if step % cfg.log_every == 0 or step == cfg.max_steps:
            dt = time.monotonic() - t0
            log({"event": "train", "step": step, "loss": loss_sum, "loss_avg": running,
                 "lr": lr_at(step, cfg), "lr_applied": opt.param_groups[0]["lr"],
                 "target_tok_per_s": seen_tokens / max(dt, 1e-9)})
            t0, seen_tokens = time.monotonic(), 0
        pending_eval = step % cfg.eval_every == 0 or step == cfg.max_steps
        if not finish_step():
            return pause()

    log({"event": "finish", "step": step, **resources()})
    return {"step": step, "best_val_loss": best}


def _limit_malloc_growth() -> None:
    """On CPU, glibc keeps freed tensor buffers of changing sizes, so RSS grows
    for the whole run (mid model: 1.9 -> 2.5 GB in 10 min on 2026-11-10, then the
    process was killed). Large buffers via mmap go back to the OS when freed."""
    try:
        import ctypes
        libc = ctypes.CDLL("libc.so.6")
        libc.mallopt(-3, 4 * 1024 * 1024)  # M_MMAP_THRESHOLD: activation buffers (~16 MB) via mmap
        libc.mallopt(-1, 4 * 1024 * 1024)  # M_TRIM_THRESHOLD
    except OSError:
        pass  # not glibc


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="training config JSON")
    for f in dataclasses.fields(TrainConfig):
        kind = {"bool": lambda s: s.lower() in ("1", "true", "yes")}.get(f.type, None)
        kind = kind or {"int": int, "float": float, "str": str}[f.type]
        ap.add_argument(f"--{f.name}", type=kind, default=None)
    args = vars(ap.parse_args())
    config = args.pop("config")
    cfg = TrainConfig.load(config, args)
    print(json.dumps(train(cfg)))


if __name__ == "__main__":
    main()
