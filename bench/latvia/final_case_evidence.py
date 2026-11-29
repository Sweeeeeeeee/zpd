"""Join each historical stopping record to its paired replay or pentagon certificate."""
from collections import Counter
from fractions import Fraction

from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write


def collect(domain, controls_required=True):
    files = {
        "historical":"original-input-stages/summary.json", "old":"guided-rule-replay/summary.json",
        "repaired":"guided-incidence-repair/summary.json", "pairs":"guided-incidence-repair/pairs.json",
        "printed":"guided-incidence-repair/transcript-audit.json", "exact":"guided-incidence-repair/exact-steps.json",
        "drawings":"guided-incidence-repair/drawing-checks.json","witness":"guided-incidence-repair/branch-witness.json",
        "pentagon":"affine-incidence/certificate.json", "full":"native-rule-replay/summary.json",
    }
    if controls_required or (domain/"unguided-controls/summary.json").is_file():
        files["control"]="unguided-controls/summary.json"
    data={key:read(domain/value) for key,value in files.items()}
    pentagon=data["pentagon"]["name"]
    pairs=data["pairs"]["cases"]
    old,repaired=(data[key]["cases"] for key in ("old","repaired"))
    baseline={row["name"]:row for row in data["full"]["rows"]}
    audit={row["name"]:row for row in data["printed"]["cases"]}
    controls=data.get("control",{}).get("cases",{})
    if (len(pairs)!=42 or set(pairs)|{pentagon}!=data["historical"]["cases"].keys()
        or any(rows.keys()!=pairs.keys() for rows in [old,repaired,baseline,audit])
        or (controls_required and controls.keys()!=pairs.keys())):
        raise ValueError("The sources do not cover the same historical cases")
    witness = data["witness"]
    sampled = data["drawings"]["cases"][witness["name"]]["steps"]
    flagged = [step for step in sampled if step["step"] == witness["step"] and step["disagreements"]]
    if (len(flagged) != 1 or flagged[0]["printed"] != witness["target"]
            or any(Fraction(v) for v in witness["printed_premises"].values())
            or len(witness["printed_premises"]) != 6 or Fraction(witness["directed_angle_residual"]) == 0
            or len(set(witness["squared_goal_lengths"])) != 1 or min(map(Fraction, witness["signed_turns"])) <= 0):
        raise ValueError("The convex witness does not reproduce the flagged printed inference")
    grouped=Counter()
    for row in data["exact"]["steps"]:
        grouped[row["name"],row["result"]["outcome"]]+=1
    cases={}
    for name,history in sorted(data["historical"]["cases"].items()):
        if digest(domain/"original-input-stages/records"/(name+".json"))!=history["sha256"]:
            raise ValueError(f"Changed archived stage {name}")
        if name==pentagon:
            if (data["pentagon"]["name"]!=name or data["pentagon"]["certificate"]["residual"]!="0"
                or data["pentagon"]["altered_goal"]["in_span"] or any(v["in_span"] for v in data["pentagon"]["omissions"].values())):
                raise ValueError("Missing pentagon certificate or control")
            cases[name]=dict(historical=history, route="affine", certificate=files["pentagon"])
            continue
        pair=pairs[name]
        if not pair["after"] or not pair["after_repeat"] or pair["before"]!=pair["before_repeat"]:
            raise ValueError(f"Unreplicated measured gain {name}")
        if not baseline[name]["outcomes"]["full"] or baseline[name]["outcomes"]["full"] == "proved":
            raise ValueError(f"The standard 60-second baseline changed for {name}")
        before=old[name]["runs"][0]
        after=repaired[name]["runs"][0]
        if before["returned"]!=pair["before"] or after["proof_sha256"]!=audit[name]["proof_sha256"]:
            raise ValueError(f"Wrong paired transcript for {name}")
        errors=Counter()
        oldfile=domain/"guided-rule-replay/records"/name/"run-1.json"
        for trials in read(oldfile)["result"].get("steps",{}).values():
            errors.update(x["detail"] for x in trials if x["status"]=="engine_error")
        if not before["returned"] and "unhashable type: 'LineMerge'" not in errors:
            raise ValueError(f"Original failed case had no recorded line merge {name}")
        audited=audit[name]["counts"]
        supported=sum(v for k,v in audited.items() if k.startswith("certified"))
        identities=grouped[name,"identity"]
        cases[name]=dict(historical=history,route="guided",augmented=pair["augmented"],
            full_60s=baseline[name]["outcomes"]["full"], original_guided=before["returned"], repaired_guided=after["returned"],
            repeats=[pair["before_repeat"],pair["after_repeat"]],original_guided_errors=dict(errors),
            original_record=str(oldfile.relative_to(domain)),
            revised_record=f"guided-incidence-repair/records/{name}/run-1.json",
            algebra_steps=sum(audited.values()), equation_support=supported, additional_exact=identities,
            algebra_unverified=sum(audited.values())-supported-identities,
            **({"automatic":controls[name]} if name in controls else {}))
    exact=data["exact"]["counts"]
    counts=dict(entries=len(cases),guided=len(pairs),root=sum(not v["augmented"] for v in pairs.values()),
                aux=sum(v["augmented"] for v in pairs.values()),before=sum(v["before"] for v in pairs.values()),
                after=sum(v["after"] for v in pairs.values()), repeated=sum(v["after_repeat"] for v in pairs.values()),
                steps=sum(data["printed"]["direct_counts"].values()),
                printed=sum(v for k,v in data["printed"]["direct_counts"].items() if k.startswith("certified")),
                with_context=sum(v for k,v in data["printed"]["counts_with_context"].items() if k.startswith("certified")),
                exact=exact.get("identity",0),
                drawing_flags=sum(bool(step["disagreements"]) for row in data["drawings"]["cases"].values() for step in row["steps"]),
                unchecked=sum(v["algebra_unverified"] for v in cases.values() if v["route"]=="guided"))
    # Count a second contest appearance separately in the main table and once here.
    seen=set()
    unique=Counter()
    for row in data["printed"]["cases"]:
        key=(row["formalization_sha256"],row["proof_sha256"])
        if key in seen:
            continue
        seen.add(key)
        record=cases[row["name"]]
        unique.update({k:record[k] for k in ("algebra_steps","equation_support","additional_exact","algebra_unverified")})
    counts["unique_transcripts"]=len(seen)
    counts["unique_algebra"]=dict(unique)
    if counts["steps"]!=counts["with_context"]+counts["exact"]+counts["unchecked"]:
        raise ValueError("Unreconciled printed steps")
    if controls:
        counts["automatic_outcomes"] = {
            role: dict(Counter(row[role]["runs"][0]["outcome"] for row in controls.values()))
            for role in ("original", "revised")
        }
        counts["automatic"]={role:sum(r[role]["runs"][0]["returned"] for r in controls.values()) for role in ("original","revised")}
    return dict(sources={value:digest(domain/value) for value in files.values()}, counts=counts,cases=cases)


def main():
    data=collect(DOMAIN)
    base=DOMAIN/"final-case-evidence"
    write(base/"summary.json",data)
    c=data["counts"]
    lines=["# Why the historical scanner stopped on 43 contest entries","",
           "The original domain scan left 43 contest entries without a returned Python proof transcript. The table follows each unchanged input from its observed stop to a later method that could check the encoded claim. Thirty reference traces use the unchanged figure. Twelve start from a figure with a previously selected auxiliary construction. Two contest entries repeat one formalization. A separate signed-area calculation applies to the pentagon.","",
           f"The reference-guided runs supply intermediate targets, point bindings and search order from an existing Yuclid proof. The Python engine must check the steps with its own rules and drawing conditions. Under the original revision it returned a transcript on {c['before']} of {c['guided']} entries. The other {c['guided']-c['before']} all encountered the same line-merge exception during guided checking. Changing only the archived engine revision under that guidance raised the count to {c['after']}. All {c['repeated']} returned byte-identical transcripts on a second run.","",
           f"With ordinary search on exactly the same 42 inputs, the original revision returned {c['automatic']['original']} transcripts and the repaired revision returned {c['automatic']['revised']}. Each arm had up to 80 seconds for search and 15 for goal checking and extraction. An earlier 60-second full-rule run returned none. A timeout records where that run stopped. These comparisons identify sufficient interventions at the tested budgets. They leave open whether simpler automatic searches could achieve the same results.","",
           "## What the printed algebra supports","",
           f"Counting each contest entry once, the 42 transcripts contain {c['steps']} algebra steps. The listed equations justify {c['printed']}. Adding construction facts and earlier displayed results brings that count to {c['with_context']}. Independent coordinates establish {c['exact']} more on all represented branches. Of the remaining {c['unchecked']}, one has an exact counterexample to the printed inference on a strictly convex quadrilateral. The original contest goal holds on both branches. No universal justification was established here for the other "+str(c['unchecked']-1)+" steps. Justification of one step can depend on preceding facts. Removing the duplicate contest appearance leaves "+str(c["unique_transcripts"])+" different transcripts and "+str(c["unique_algebra"]["algebra_steps"])+" algebra steps.","",
           "[Guided protocol](../guided-rule-replay/protocol.md) · [Revision comparison](../guided-incidence-repair/) · [Automatic control protocol](../unguided-controls/protocol.md) · [Algebra audit and counts](../guided-incidence-repair/algebra.md) · [Equation witnesses](../guided-incidence-repair/transcript-audit.json) · [Coordinate checks](../guided-incidence-repair/exact-steps.json) · [Exact counterexample](../guided-incidence-repair/branch-witness.md)","",
           "## Evidence by contest entry","",
           "Automatic and guided columns report a returned transcript. A dash means that the method did not apply. In the last column, the numerator counts algebra steps supported by the equation or coordinate checks described above.","",
           "| Contest entry and historical stop | Input | Automatic, original / repaired | Guided, original / repaired | Algebra steps supported |",
           "|---|---|---|---|---:|"]
    yn=lambda value:"yes" if value else "no"
    for n,r in data["cases"].items():
        title=n.removeprefix("latvia/")
        h=r["historical"]
        label=f"[{title}](../original-input-stages/records/{n}.json) · {h['replay']} / {h['stage']}"
        if r["route"]=="affine":
            lines.append(f"| {label} | Original | — | [Exact signed-area certificate](../affine-incidence/) | — |")
            continue
        ar=r["automatic"]
        ctl=" / ".join(yn(ar[v]["runs"][0]["returned"]) for v in ("original","revised"))
        guided=f"[{yn(r['original_guided'])}](../{r['original_record']}) / [{yn(r['repaired_guided'])}](../{r['revised_record']})"
        lines.append(f"| {label} | {'Supplied auxiliary' if r['augmented'] else 'Original'} | [{ctl}](../unguided-controls/records/{n}/) | {guided} | {r['equation_support']+r['additional_exact']} / {r['algebra_steps']} |")
    lines.extend(["", "## Automatic control terminations", "",
                  "A goal-only run reached the goal in its own proof state and stopped before returning a transcript. "
                  "An outer cutoff during a control leaves its internal state unobserved.", "",
                  "| Engine | Transcript | Goal only | No transcript or established goal | Outer wall cutoff | Outer memory cutoff |",
                  "|---|---:|---:|---:|---:|---:|"])
    known = ("transcript", "goal_only", "no_transcript", "watchdog_wall", "watchdog_memory")
    for role, outcomes in c["automatic_outcomes"].items():
        if set(outcomes)-set(known) or sum(outcomes.values())!=c["guided"]:
            raise ValueError(f"Unexpected control termination in {role}")
        lines.append("| " + " | ".join([role.capitalize(), *(str(outcomes.get(kind,0)) for kind in known)]) + " |")
    lines.extend(["","[Original stage and time-budget evidence](../original-input-stages/followups.md) · [Machine-readable cases and source hashes](summary.json)"])
    (base/"README.md").write_text("\n".join(lines)+"\n")
    print(c)


if __name__=="__main__":
    main()
