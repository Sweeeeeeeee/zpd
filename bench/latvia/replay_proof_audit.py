"""Audit the algebra steps of each distinct Python transcript in the matched replay studies."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import sys

from bench.latvia.printed_ar_audit import audit
from bench.latvia.printed_ar_context import result_for
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write


def main():
    # The original replay runners are executable scripts and import their adjacent helpers.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from native_rule_replay import selected_cases

    selected = selected_cases()
    sources = defaultdict(list)
    data = {}
    for study in ("native-rule-replay", "native-rule-followup", "mapper-transfer"):
        read(DOMAIN / study / "summary.json")
        for path in sorted((DOMAIN / study / "records").rglob("*.json")):
            row = read(path)
            proof = row["result"].get("proof")
            if not proof:
                continue
            name = row["inputs"].get("name") or row["inputs"]["case"]
            if name not in selected:
                raise ValueError(name)
            key = (name, sha256(proof.encode()).hexdigest())
            data[key] = proof
            sources[key].append(
                dict(path=str(path.relative_to(DOMAIN)), sha256=digest(path))
            )
    cases = []
    for (name, key), proof in sorted(data.items()):
        checks = audit(proof)
        text = selected[name]["text"]
        context = result_for(text, proof, checks)
        counts = Counter(row["status"] for row in checks)
        cases.append(
            dict(
                name=name,
                proof_sha256=key,
                copies=sources[name, key],
                text_sha256=sha256(text.encode()).hexdigest(),
                direct_counts=dict(counts),
                algebra=checks,
                context=context,
            )
        )
    write(DOMAIN / "mapper-transfer/transcript-audit.json", dict(cases=cases))
    for c in cases:
        print(
            c["name"],
            len(c["copies"]),
            c["direct_counts"],
            dict(Counter(s["status"] for s in c["context"]["steps"])),
        )


if __name__ == "__main__":
    main()
