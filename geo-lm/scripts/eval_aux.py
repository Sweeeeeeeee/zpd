"""Offline check of a geo_lm checkpoint on held-out GenesisGeo problems (task 8.2).

For each validation problem, beam search proposes auxiliary constructions.
Reported:
  finished      the hypothesis ended with <eos> within the token limit
  exact@1/@k    the top / any hypothesis equals the reference construction
  translatable  the proposal maps onto Newclid constructions (pipeline.translate)

    python geo-lm/scripts/eval_aux.py geo-lm/runs/mini/best.pt --n 100 --beam 4
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "geo-lm"))

import torch  # noqa: E402

from geo_lm import load_checkpoint  # noqa: E402
from geo_lm.model import pick_device  # noqa: E402
from pipeline.translate import UntranslatableAux, aux_to_clauses  # noqa: E402


def norm(s: str) -> str:
    return " ".join(s.replace(";", " ; ").replace(",", " , ").split())


def file_hash(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint")
    ap.add_argument("--val", default=str(ROOT / "data/genesisgeo/val.txt"))
    ap.add_argument("--n", type=int, default=100, help="first N rows, or 0 for all rows")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--max_new_tokens", type=int, default=64)
    ap.add_argument("--out", default=None, help="write the summary as JSON here")
    ap.add_argument("--rows", type=Path, help="save ranked candidates for each input as compressed JSON lines")
    ap.add_argument("--device", choices=("auto", "cuda", "cpu", "mps"), default="cpu")
    ap.add_argument("--threads", type=int, default=None)
    args = ap.parse_args()

    if args.n < 0 or args.beam < 1 or args.max_new_tokens < 1 or (args.threads is not None and args.threads < 1):
        ap.error("n must be nonnegative and beam, max_new_tokens and threads must be positive")
    torch.manual_seed(0)
    if args.threads is not None:
        torch.set_num_threads(args.threads)
    device = pick_device(args.device)
    model, tok, checkpoint_data = load_checkpoint(args.checkpoint, map_location="cpu")
    checkpoint_step = checkpoint_data.get("step")
    del checkpoint_data
    model.to(device).eval()
    if tok is None:
        ap.error("checkpoint has no tokenizer")
    lines = [l for l in Path(args.val).read_text().splitlines() if "<aux>" in l]
    if args.n:
        lines = lines[:args.n]
    if not lines:
        ap.error("no complete examples in the requested evaluation data")

    hyps_total = finished = translatable = 0
    exact1 = exactk = any_translatable = 0
    reasons: dict[str, int] = {}
    too_long = 0
    rows = []
    t0 = time.monotonic()
    for index, line in enumerate(lines):
        problem, _, target = line.partition("<aux>")
        problem, target = problem.strip(), norm(target)
        points = {name for clause in problem.split("?")[0].split(";")
                  for name in clause.partition(":")[0].split()}
        identity = {p: p for p in points if p}
        prompt = tok.encode_prompt(problem)
        room = model.cfg.context_length - len(prompt)
        if room < 1:
            too_long += 1
            if args.rows:
                rows.append({"i": index, "target": target, "candidates": [], "reason": "prompt_too_long"})
            continue
        with torch.no_grad():
            hyps = model.beam_search(prompt, beam_size=args.beam,
                                     max_new_tokens=min(room, args.max_new_tokens), eos_id=tok.eos_id)
        texts = []
        candidates = []
        ok_here = False
        for h in hyps:
            hyps_total += 1
            if not h.finished:
                reasons["unfinished"] = reasons.get("unfinished", 0) + 1
                texts.append(None)  # Keep original rank when the leading hypothesis is incomplete.
                if args.rows:
                    candidates.append({"text": tok.decode(h.tokens), "finished": False, "translatable": False})
                continue
            finished += 1
            raw = tok.decode(h.tokens)
            texts.append(norm(raw))
            translated = False
            try:
                aux_to_clauses(raw, identity)
                translatable += 1
                ok_here = True
                translated = True
            except UntranslatableAux as e:
                msg = str(e)
                key = next((k for k in ("unknown point", "already exists", "no construction for",
                                        "does not involve", "expected one new point", "empty construction",
                                        "degenerate", "no predicates") if k in msg), msg[:40])
                reasons[key] = reasons.get(key, 0) + 1
            if args.rows:
                candidates.append({"text": texts[-1], "finished": True, "translatable": translated})
        if args.rows:
            rows.append({"i": index, "target": target, "candidates": candidates})
        exact1 += bool(texts) and texts[0] == target
        exactk += target in texts
        any_translatable += ok_here

    n = len(lines)
    seconds = time.monotonic() - t0
    summary = {
        "checkpoint": args.checkpoint, "step": checkpoint_step, "checkpoint_sha256": file_hash(args.checkpoint),
        "data": str(args.val), "data_sha256": file_hash(args.val), "device": str(device), "threads": torch.get_num_threads(),
        "problems": n, "beam": args.beam, "max_new_tokens": args.max_new_tokens, "prompt_too_long": too_long,
        "hypotheses": hyps_total,
        "finished_rate": round(finished / max(hyps_total, 1), 3),
        "translatable_rate": round(translatable / max(hyps_total, 1), 3),
        "problems_with_translatable": round(any_translatable / max(n, 1), 3),
        "exact_at_1": round(exact1 / max(n, 1), 3),
        f"exact_at_{args.beam}": round(exactk / max(n, 1), 3),
        "top1_hits": exact1, "beam_hits": exactk, "with_translatable": any_translatable,
        "rejected": dict(sorted(reasons.items(), key=lambda kv: -kv[1])),
        "seconds": round(seconds, 1),
    }
    if args.rows:
        tmp = args.rows.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        os.replace(tmp, args.rows)
        summary["predictions_sha256"] = file_hash(args.rows)
    print(json.dumps(summary, indent=2))
    if args.out:
        out = Path(args.out)
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_text(json.dumps(summary, indent=2) + "\n")
        os.replace(tmp, out)


if __name__ == "__main__":
    main()
