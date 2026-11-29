"""Audit the printed algebra in every distinct reference-guided Python transcript."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import sys

from bench.latvia.printed_ar_audit import audit
from bench.latvia.printed_ar_context import result_for
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from native_rule_replay import selected_cases

    selected = selected_cases()
    copies = defaultdict(list)
    objects = {}
    studies = ("guided-rule-replay", "guided-incidence-repair")
    for study in studies:
        summary = read(DOMAIN / study / "summary.json")["cases"]
        if summary.keys() != selected.keys():
            raise ValueError("Changed guided population")
        for name, row in summary.items():
            for i, recorded in enumerate(row["runs"], start=1):
                path = DOMAIN / study / "records" / name / f"run-{i}.json"
                if recorded["sha256"] != digest(path):
                    raise ValueError(f"Changed trial {path}")
                trial = read(path)
                text = selected[name]["text"]
                if trial["inputs"]["input_sha256"] != sha256(text.encode()).hexdigest():
                    raise ValueError(f"Changed formalization {name}")
                proof = trial["result"].get("proof")
                if not proof:
                    if recorded["returned"]:
                        raise ValueError(f"Missing recorded transcript {path}")
                    continue
                key = (name, sha256(proof.encode()).hexdigest())
                if recorded["proof_sha256"] != key[1] or not recorded["goal"]:
                    raise ValueError(f"Incorrect transcript hash or goal flag {path}")
                goals = proof.split("# Goals", 1)[1].split("# Proof:", 1)[0].strip().splitlines()
                if not goals or any(" : Proved [" not in line for line in goals if line.strip()):
                    raise ValueError(f"Malformed printed goals for {name}: {goals}")
                copies[key].append(dict(path=str(path.relative_to(DOMAIN)), sha256=digest(path)))
                objects[key] = (text, proof)
    cases = []
    for (name, key), (text, proof) in sorted(objects.items()):
        checks = audit(proof)
        context = result_for(text, proof, checks)
        final = {step["step"]: step["status"] for step in checks}
        final.update({step["step"]: step["status"] for step in context["steps"]})
        cases.append(dict(name=name, proof_sha256=key, copies=copies[name, key],
                          formalization_sha256=sha256(text.encode()).hexdigest(), algebra=checks,
                          context=context, counts=dict(Counter(final.values()))))
    counts = Counter()
    direct = Counter()
    for row in cases:
        counts.update(row["counts"])
        direct.update(r["status"] for r in row["algebra"])
    result = dict(cases=cases, entries=len({x["name"] for x in cases}),
                  distinct_entry_transcripts=len(cases), copies=sum(len(row["copies"]) for row in cases),
                  direct_counts=dict(direct), counts_with_context=dict(counts))
    write(DOMAIN / "guided-incidence-repair/transcript-audit.json", result)
    print({k: v for k, v in result.items() if k != "cases"})


if __name__ == "__main__":
    main()
