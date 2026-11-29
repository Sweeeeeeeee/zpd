"""Collect SS2 measurements and track first coverage of the local eligibility grid."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

from bench.report_external_sixty import CLOUD, DOMAINS, LOCAL, ROOT, local_rows, read, report_rows, sha256
from bench.ss2_split_worker import save
BASE = LOCAL.parent / "ss2-split"


def fetch(folder, planned, base, output):
    if not re.fullmatch(r"/tmp/zpd-arm-grid-[A-Za-z0-9]+",folder):
        raise ValueError("Unexpected SS2 directory")
    # Only accept the exact JSON filenames permitted by the preassigned local plan.
    allowed = {"environment.json"}
    allowed.update(f"records/{d}/{q}/{n}.json" for d,n,q in planned)
    command = f"cd {folder}/{output} && find . -type f -name '*.json' -print0 | tar czf - --null -T -"
    out = subprocess.check_output(["ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=8","ss2",command],timeout=35)
    with tarfile.open(fileobj=io.BytesIO(out),mode="r:gz") as archive:
        for member in archive:
            rel = member.name.removeprefix("./")
            if not member.isfile() or rel not in allowed or member.size > 4_000_000:
                raise ValueError(f"Unexpected remote result member {rel}")
            contents=archive.extractfile(member).read()
            json.loads(contents)
            dst=base/"ss2"/rel
            if dst.exists():
                if dst.read_bytes()!=contents: raise ValueError(f"Completed record changed: {rel}")
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                tmp=dst.with_suffix(".tmp")
                tmp.write_bytes(contents)
                tmp.replace(dst)


def main(folder=None):
    batches = []
    for base, label, output in [(BASE, "first", "output"), (BASE/"second", "second", "output2")]:
        plan_path = base/"plan.json"
        plan = read(plan_path)
        if sha256(LOCAL/"inputs.json") != plan["manifest_sha256"]:
            raise ValueError("Local manifest changed")
        if folder:
            fetch(folder, plan["lanes"]["ss2"]["items"], base, output)
        batches.append((base,label,plan_path,plan))
    rows=local_rows()
    local={k for k in rows if k[2]!="ddar"}
    models=read_manifest_models()
    matrix={(d,n,q) for (d,n,m),r in rows.items() if m=="ddar" and not r["solved"]
            for q in models}
    if len(matrix)!=978: raise ValueError("Changed eligibility grid")
    origins={k:"original local" for k in local}
    for tag in ("cpu-sixty","cpu-large-sixty"):
        base=CLOUD/tag
        for rel,checksum in read(base/"verification.json")["member_sha256"].items():
            if rel.split(".")[0] not in DOMAINS: continue
            p=base/rel
            if sha256(p)!=checksum: raise ValueError(f"Hosted archive changed: {p}")
            for r in report_rows(p):
                k=(rel.split(".")[0],r["name"],r["policy"])
                if k in matrix: origins.setdefault(k,tag)
    lanes={}
    for base,label,plan_path,plan in batches:
        for lane,spec in plan["lanes"].items():
            folder=base/lane
            expected={tuple(t) for t in spec["items"]}; observed={}
            for path in (folder/"records").rglob("*.json"):
                r=read(path); k=(r["domain"],r["name"],r["policy"]); value=r["result"]
                if (k not in expected or r["lane"]!=lane or r["worker_sha256"]!=sha256(ROOT/"bench/ss2_split_worker.py")
                        or r["plan_sha256"]!=sha256(plan_path) or r["manifest_sha256"]!=plan["manifest_sha256"]
                        or r["environment_sha256"]!=sha256(folder/"environment.json")
                        or path!=folder/"records"/k[0]/k[2]/(k[1]+".json")
                        or value["solved"]!=bool(value["proof"]) or value["solved"]==bool(value["failure_reason"])):
                    raise ValueError(f"Invalid lane record: {path}")
                observed[k]=r
            for k,r in observed.items():
                if k[2]=="ddar":continue
                if (*k[:2],"ddar") not in observed:raise ValueError("Missing same-host control")
                if k not in matrix:raise ValueError("Unexpected model condition")
                origins.setdefault(k,label+"-"+lane)
            lanes[label+"-"+lane]=dict(controls=sum(k[2]=="ddar" for k in observed),models=sum(k[2]!="ddar" for k in observed),
                             planned_models=sum(k[2]!="ddar" for k in expected),
                             model_outcomes=dict(Counter((r["result"]["failure_reason"] or "proved") for k,r in observed.items() if k[2]!="ddar")))
    now=datetime.now(timezone.utc).isoformat()
    summary=dict(utc=now,eligible=len(matrix),unique_measured=len(origins),local_measured=len(local),
                 source_counts=dict(Counter(origins.values())),lanes=lanes)
    save(BASE/"progress.json",summary)
    if len(origins)==len(matrix) and not (BASE/"first-full.json").exists():
        save(BASE/"first-full.json",dict(summary=summary,cells=[[*k,src] for k,src in sorted(origins.items())]))
    first=BASE/"first-full.json"
    note=""
    if first.exists():
        if not (BASE/"first-outcomes.md").is_file():
            from bench.ss2_first_results import main as first_results
            first_results()
        saved=read(first)["summary"]
        note=f" The first complete combined snapshot was saved at {saved['utc']}, with {saved['local_measured']} of 978 original local attempts complete. [First complete snapshot](first-full.json) · [Outcomes by source](first-outcomes.md)"
    md=["# Combined CPU coverage of the 60-problem model comparison","",
        f"At {now}, {len(origins)} of {len(matrix)} eligible model conditions have a recorded measurement on at least one CPU host. The original local run has {len(local)} measurements.{note} [Machine-readable progress](progress.json) · [First allocation](plan.json) · [Second allocation](second/plan.json) · [Original protocol](../jgex-sixty/protocol.md)","",
        "SS2 evaluates previously uncovered Arm-compatible model conditions in five problems near the end of the local queue. A separate x86 lane measures AlphaGeometry on those same problems. Both collect their own deduction controls. Eligibility follows the frozen local reference grid. The same problem texts, rules, model weights and per-case budgets are used. Wall times and auxiliary gains must be interpreted on their respective hosts. A measured timeout counts toward coverage.","",
        "| Additional lane | Controls | Model attempts | Planned model attempts |","|---|---:|---:|---:|"]
    for lane,v in lanes.items():md.append(f"| {lane} | {v['controls']} | {v['models']} | {v['planned_models']} |")
    (BASE/"README.md").write_text("\n".join(md)+"\n")
    print(json.dumps(summary))


def read_manifest_models():
    return set(read(LOCAL/"inputs.json")["configs"]["full"])-{"ddar"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pull",metavar="SS2_DIRECTORY")
    main(parser.parse_args().pull)
