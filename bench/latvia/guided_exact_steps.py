"""Check algebra targets outside the printed-equation audit on the same encoded figure."""
from collections import Counter
from pathlib import Path
import re
import sys
import unicodedata

from bench.latvia.exact_coordinates import check
from bench.latvia.printed_ar_audit import SEG
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write


def predicate(spelling):
    s = unicodedata.normalize("NFKC", spelling)
    patterns = [
        (rf"∠\(({SEG}),({SEG})\) = ∠\(({SEG}),({SEG})\)", "eqangle"),
        (rf"({SEG}):({SEG}) = ({SEG}):({SEG})", "eqratio"),
        (rf"({SEG}) = ({SEG})", "cong"),
        (rf"({SEG}) ∥ ({SEG})", "para"),
        (rf"({SEG}) ⟂ ({SEG})", "perp"),
    ]
    for expression, op in patterns:
        match = re.fullmatch(expression, s)
        if match:
            labels = [re.findall(r"[A-Z][0-9]*", x) for x in match.groups()]
            if any(len(v)!=2 for v in labels):
                raise ValueError(s)
            return " ".join([op, *(p.lower() for pair in labels for p in pair)])
    raise ValueError(f"Unsupported target {spelling}")


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from native_rule_replay import selected_cases

    source = DOMAIN/"guided-incidence-repair/transcript-audit.json"
    cases = selected_cases()
    results = []
    lookup = {}
    for row in read(source)["cases"]:
        name = row["name"]
        setup = cases[name]["text"].split("?")[0]
        for step in row["context"]["steps"]:
            if step["status"].startswith("certified"):
                continue
            goal = predicate(step["goal"])
            text = setup+"? "+goal
            if text not in lookup:
                lookup[text] = check(text)
            result = lookup[text]
            results.append(dict(name=name, step=step["step"], printed=step["goal"], goal=goal,
                                text_sha256=row["formalization_sha256"], previous=step["status"], result=result))
            print(name,step["step"],result["outcome"],flush=True)
    data = dict(transcript_audit_sha256=digest(source), checker_sha256=digest(Path(__file__)),
                coordinates_sha256=digest(Path(__file__).with_name("exact_coordinates.py")),
                counts=dict(Counter(r["result"]["outcome"] for r in results)), steps=results)
    write(DOMAIN/"guided-incidence-repair/exact-steps.json",data)
    print(data["counts"])


if __name__ == "__main__":
    main()
