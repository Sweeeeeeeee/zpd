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
from pipeline.translate import UntranslatableAux, aux_to_clauses, first_translatable_opening  # noqa: E402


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
    ap.add_argument("--kv-cache", action="store_true", help="reuse attention keys and values during beam search")
    prefix_mode = ap.add_mutually_exclusive_group()
    prefix_mode.add_argument("--given-first-clause", action="store_true",
                             help="condition on the reference opening of each multi-clause target")
    prefix_mode.add_argument("--continue-from", type=Path,
                             help="condition on the first translatable opening from a saved ranked beam")
    ap.add_argument("--progress-every", type=int, default=0, help="print progress every N inputs, or 0 for none")
    args = ap.parse_args()

    if (args.n < 0 or args.beam < 1 or args.max_new_tokens < 1 or args.progress_every < 0
            or (args.threads is not None and args.threads < 1)):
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
    previous = None
    if args.continue_from:
        with gzip.open(args.continue_from, "rt", encoding="utf-8") as file:
            previous = [json.loads(line) for line in file]
        if len(previous) != len(lines):
            ap.error("--continue-from must cover the same input rows")
    hyps_total = finished = translatable = 0
    exact1 = exactk = any_translatable = 0
    reasons: dict[str, int] = {}
    too_long = inapplicable = 0
    with_opening = 0
    rows = []
    t0 = time.monotonic()
    for index, line in enumerate(lines):
        if args.progress_every and index and index % args.progress_every == 0:
            print(f"{index}/{len(lines)} inputs in {time.monotonic() - t0:.0f} s", file=sys.stderr, flush=True)
        problem, _, target = line.partition("<aux>")
        problem, target = problem.strip(), norm(target)
        if args.given_first_clause and not target.partition(";")[2].strip():
            inapplicable += 1
            if args.rows:
                rows.append({"i": index, "target": target, "candidates": [], "reason": "one_clause_target"})
            continue
        points = {name for clause in problem.split("?")[0].split(";")
                  for name in clause.partition(":")[0].split()}
        identity = {p: p for p in points if p}
        prompt = tok.encode_prompt(problem)
        opening = target.split(";", 1)[0].strip() if args.given_first_clause else None
        if previous is not None:
            row = previous[index]
            if row["i"] != index or row["target"] != target:
                ap.error(f"--continue-from disagrees with input row {index}")
            opening = first_translatable_opening(row["candidates"], identity)
            if opening is None:
                if args.rows:
                    rows.append({"i": index, "target": target, "candidates": [], "reason": "no_opening"})
                continue
            with_opening += 1
        prefix = tok.encode(opening + ";") if opening is not None else []
        room = min(model.cfg.context_length - len(prompt) - len(prefix), args.max_new_tokens - len(prefix))
        if room < 1:
            too_long += 1
            if args.rows:
                rows.append({"i": index, "target": target, "candidates": [], "reason": "prompt_too_long"})
            continue
        with torch.no_grad():
            hyps = model.beam_search(prompt + prefix, beam_size=args.beam,
                                     max_new_tokens=room, eos_id=tok.eos_id,
                                     use_cache=args.kv_cache)
        texts = []
        candidates = []
        ok_here = False
        for h in hyps:
            hyps_total += 1
            if not h.finished:
                reasons["unfinished"] = reasons.get("unfinished", 0) + 1
                texts.append(None)  # Keep original rank when the leading hypothesis is incomplete.
                if args.rows:
                    candidates.append({"text": tok.decode(prefix + h.tokens), "finished": False,
                                       "translatable": False})
                continue
            finished += 1
            raw = tok.decode(prefix + h.tokens)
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
            evidence = {"i": index, "target": target, "candidates": candidates}
            if previous is not None:
                evidence["opening"] = opening
            rows.append(evidence)
        exact1 += bool(texts) and texts[0] == target
        exactk += target in texts
        any_translatable += ok_here

    n = len(lines)
    applicable = n - inapplicable
    if not applicable:
        ap.error("--given-first-clause requires at least one multi-clause target")
    seconds = time.monotonic() - t0
    summary = {
        "checkpoint": args.checkpoint, "step": checkpoint_step, "checkpoint_sha256": file_hash(args.checkpoint),
        "data": str(args.val), "data_sha256": file_hash(args.val), "device": str(device), "threads": torch.get_num_threads(),
        "problems": n, "beam": args.beam, "max_new_tokens": args.max_new_tokens, "prompt_too_long": too_long,
        "hypotheses": hyps_total, "kv_cache": args.kv_cache,
        "finished_rate": round(finished / max(hyps_total, 1), 3),
        "translatable_rate": round(translatable / max(hyps_total, 1), 3),
        "problems_with_translatable": round(any_translatable / applicable, 3),
        "exact_at_1": round(exact1 / applicable, 3),
        f"exact_at_{args.beam}": round(exactk / applicable, 3),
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
    if args.given_first_clause:
        summary["given_first_clause"] = True
        summary["one_clause_targets_skipped"] = inapplicable
    if args.continue_from:
        summary["opening_source_sha256"] = file_hash(args.continue_from)
        summary["rows_with_opening"] = with_opening
    print(json.dumps(summary, indent=2))
    if args.out:
        out = Path(args.out)
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_text(json.dumps(summary, indent=2) + "\n")
        os.replace(tmp, out)


if __name__ == "__main__":
    main()
