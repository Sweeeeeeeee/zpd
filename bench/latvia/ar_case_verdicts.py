"""Join every context-dependent historical AR step to an exact source or counterexample."""

from collections import Counter
from bench.latvia.python_midpoint_control import ARCHIVE, DOMAIN, digest, read, write
from bench.latvia.printed_ar_audit import OUTPUT


def main():
    baseline = read(OUTPUT / "historical.json")
    context = read(OUTPUT / "context.json")
    case_file = DOMAIN / "paired-ar/context-followup/construction-audit/results.json"
    prior = read(case_file)
    geometry = {(r["name"], r["goal"]): r for r in prior["cases"]}
    formal = read(ARCHIVE / "original-inputs.json")["problems"]
    reference = {(p["formalization_sha256"], p["proof_sha256"]): p for p in context["distinct_inputs"]}
    originals = {r["name"]: r for r in baseline["cases"]}
    by_case = {}
    for r in context["rows"]:
        root = r["name"].split("/", 1)[1]
        record = reference[r["formalization_sha256"], r["proof_sha256"]]
        outcomes = {}
        context_steps = {s["step"]: s for s in record["steps"]}
        for s in originals[r["name"]]["steps"]:
            if s["status"].startswith("certified"):
                status = "displayed_equations"
            else:
                extra = context_steps[s["step"]]
                if extra["status"].startswith("certified"):
                    status = "expanded_equations"
                elif (root, s["goal"]) in geometry:
                    source = geometry[root, s["goal"]]
                    if prior["formalization_sha256"][root] != formal[root] or (
                        source["outcome"] == "branch_only" and r["formalization_sha256"] != formal[root]
                    ):
                        raise ValueError(root)
                    status = {
                        "geometry_identity": "construction_identity",
                        "branch_only": "branch_counterexample",
                    }[source["outcome"]]
                elif root == "latvia/tst/2021_bw/p9" and s["goal"] == "FG ⟂ GQ":
                    path = DOMAIN / "positive-crosscheck/exact" / root / "root.json"
                    data = read(path)
                    if data["inputs"]["formalization_sha256"] != formal[root] or data["result"] != {
                        "outcome": "identity",
                        "branches": [
                            {
                                "equilateral_signs": [],
                                "parameters": 3,
                                "goals": [{"goal": "perp f g g q", "residuals": ["0"]}],
                            }
                        ],
                    }:
                        raise ValueError(root)
                    status = "construction_identity"
                else:
                    raise ValueError(f"Unresolved branch {root} {s}")
            outcomes[str(s["step"])] = status
        by_case[r["name"]] = dict(proof_sha256=r["proof_sha256"], outcomes=outcomes)
    if len(by_case) != 139 or sum(len(x["outcomes"]) for x in by_case.values()) != 318:
        raise ValueError("Expected all original and retry step occurrences")
    totals = Counter(v for c in by_case.values() for v in c["outcomes"].values())
    data = dict(
        context_sha256=digest(OUTPUT / "context.json"),
        geometry_review_sha256=digest(case_file),
        baltic_exact_sha256=digest(DOMAIN / "positive-crosscheck/exact/latvia/tst/2021_bw/p9/root.json"),
        counts=dict(totals),
        n_records=len(by_case),
        n_distinct_transcripts=len({proof for _, proof in reference}),
        records=by_case,
    )
    write(OUTPUT / "verdicts.json", data)
    print(data["counts"], data["n_distinct_transcripts"])


if __name__ == "__main__":
    main()
