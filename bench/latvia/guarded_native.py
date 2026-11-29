"""Recheck the ordinary-angle correction with the native depth-zero engine."""

from dataclasses import asdict

from bench.latvia.printed_ar_audit import audit
from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, sha, write
from bench.latvia.translation_status import problem_line
from bench.latvia.yuclid_followup import BUDGET, CONFIG, RULES, runtime, solve

BASE = DOMAIN / "paired-ar/context-followup/construction-audit/guarded-ray"
OUTPUT = DOMAIN / "guarded-native"


def main():
    engine = runtime()
    texts = {
        "frozen_text": problem_line(
            REPO / "problems/latvia/geometry_translated/open/2001-02_29/grade10/p4.txt"
        ),
        "guarded_rays": (BASE / "guarded-formalization.txt").read_text().strip(),
    }
    for seed in (0, 29):
        cfg = read(CONFIG)
        cfg["tools"]["ddar"]["options"]["seed"] = seed
        for label, text in texts.items():
            preflight = BASE / f"seed-{seed}/{label}-preflight.json"
            path = OUTPUT / f"seed-{seed}/{label}.json"
            inputs = dict(
                seed=seed,
                text=text,
                text_sha256=sha(text.encode()),
                config=cfg,
                rules_sha256=digest(RULES),
                runtime=engine,
                budget=asdict(BUDGET),
                first_drawing_sha256=digest(preflight),
            )
            if path.exists():
                stored = read(path)
                if stored["inputs"] != inputs:
                    raise ValueError(path)
                continue
            result = asdict(solve(text, cfg, BUDGET))
            if result["solved"] != bool(result["proof"]):
                raise ValueError("Inconsistent result")
            steps = audit(result["proof"]) if result["proof"] else []
            write(path, dict(inputs=inputs, result=result, ar_steps=steps))
            print(seed, label, result["failure_reason"] or "proved", flush=True)


if __name__ == "__main__":
    main()
