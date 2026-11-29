"""Apply precisely the same guided checker using the fingerprinted post-repair engine."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
import guided_rule_replay as guided
from python_midpoint_control import ARCHIVE, DOMAIN, digest, frozen_solver, read, write

OUTPUT=DOMAIN/"guided-incidence-repair"
DRIVER=Path(__file__).resolve()


def repaired(checkout, role, plan):
    if role!="original":
        raise ValueError("The guided baseline no longer uses the original engine")
    return frozen_solver(checkout,"revised",plan)


def main(args):
    original=guided.OUTPUT
    source=read(original/"summary.json")
    if digest(guided.DRIVER)!=source["inputs"]["driver_sha256"]:
        raise ValueError("The guided checking algorithm changed")
    checkout=args.checkout.resolve() if args.checkout else None
    if args.one:
        with patch.object(guided,"frozen_solver",repaired):
            print(json.dumps(guided.one(args.one,args.lane,checkout),ensure_ascii=False))
        return
    with patch.object(guided,"OUTPUT",OUTPUT),patch.object(guided,"DRIVER",DRIVER):
        guided.run(args.lane,checkout)
    if args.lane is not None:return
    edited=read(OUTPUT/"summary.json")
    if source["cases"].keys()!=edited["cases"].keys():raise ValueError("Changed paired cohort")
    pair={}
    for name, row in source["cases"].items():
        other=edited["cases"][name]
        a=read(original/"records"/name/"run-1.json")["inputs"]
        b=read(OUTPUT/"records"/name/"run-1.json")["inputs"]
        if any(a[k]!=b[k] for k in ("name","cpu","augmented","input_sha256","native_record_sha256","native_proof_sha256")):
            raise ValueError(f"Unmatched source or CPU for {name}")
        pair[name]=dict(augmented=row["augmented"],before=row["runs"][0]["returned"],after=other["runs"][0]["returned"],
                        before_repeat=row["identical"],after_repeat=other["identical"])
    write(OUTPUT/"pairs.json",dict(original_summary_sha256=digest(original/"summary.json"),revised_summary_sha256=digest(OUTPUT/"summary.json"),
                                  original_source_sha256=digest(ARCHIVE/"original-inputs.json"),repaired_source_sha256=digest(ARCHIVE/"revised-inputs.json"),
                                  guided_checker_sha256=digest(guided.DRIVER),cases=pair))
    lines=["# Paired reference-guided results across historical revisions","",
           "Both arms used the same reference targets and checked substitutions on the same original or supplied-auxiliary input. Every returned transcript was attempted again. [Protocol](protocol.md) · [Baseline study](../guided-rule-replay/) · [Paired fingerprints](pairs.json)","",
           "| Input | Entries | Original transcripts | Repaired transcripts | Gains | Losses | Repaired identical repeats |","|---|---:|---:|---:|---:|---:|---:|"]
    for aug in (False,True):
        v=[r for r in pair.values() if r["augmented"]==aug]
        lines.append(f"| {'With selected auxiliary' if aug else 'Unchanged figure'} | {len(v)} | {sum(r['before'] for r in v)} | {sum(r['after'] for r in v)} | {sum(r['after'] and not r['before'] for r in v)} | {sum(r['before'] and not r['after'] for r in v)} | {sum(r['after_repeat'] for r in v)} |")
    lines+=["","[Per-case records](records/) · [Checked step counts](summary.json)"]
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path);p.add_argument("--lane",type=int,choices=range(len(guided.CPUS)));p.add_argument("--one")
    args=p.parse_args()
    if args.checkout and args.lane is None:p.error("--checkout requires --lane")
    main(args)
