"""Test the source-motivated point on the persistent figure without a sampled numbered rule."""
import argparse
from copy import deepcopy
import os
from pathlib import Path

import historical_stage_timing
from native_rule_replay import TRANSFER
from original_input_stages import cases, classify, run_one
from persistent_timeouts import OUTPUT as SHORT
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, sha, write

OUTPUT = DOMAIN / "orthocenter-control"
NAME = "latvia/national/1992-93_43/grade10/p4"
CONSTRUCTION = "h = on_line h b b1, on_line h c c1"


def run(checkout):
    source=SHORT/"summary.json"
    no_rule={n for n,v in read(source)["cases"].items() if v["target"] is None}
    if no_rule != {NAME}:
        raise ValueError("The preselected profile no longer matches")
    original=next(text for name,text,_ in cases() if name==NAME)
    setup, goal=original.split(" ? ")
    if "h" in setup.replace(";", " ").split() or goal!="cyclic p q m n":
        raise ValueError("The encoded point labels or goal changed")
    figures={"original":original,"orthocenter":setup+"; "+CONSTRUCTION+" ? "+goal}
    observer=Path(historical_stage_timing.__file__).resolve()
    inputs=dict(profile_sha256=digest(source),driver_sha256=digest(Path(__file__)),protocol_sha256=digest(OUTPUT/"protocol.md"),
                proof_source_sha256=digest(DOMAIN/"exact-coordinates/extra-proofs.md"), observer_sha256=digest(observer),
                original_stage_driver_sha256=digest(Path(__file__).with_name("original_input_stages.py")),plan_sha256=digest(TRANSFER))
    if checkout:
        os.sched_setaffinity(0,{7})
        os.setpriority(os.PRIO_PROCESS,0,10)
        baseline,solve=frozen_solver(checkout,"original",dict(read(TRANSFER),cpu_affinity=[7]))
    drawing_file=OUTPUT/"drawing.json"
    draw_inputs=dict(**inputs,figure_sha256={k:sha(v.encode()) for k,v in figures.items()})
    if checkout and not drawing_file.exists():
        from newclid.jgex.problem_builder import JGEXProblemBuilder
        positions={}
        for label, fig in figures.items():
            problem=JGEXProblemBuilder(rng=0).with_problem_from_txt(fig).build()
            points=problem.points
            positions[label]={str(p.name):[float(p.num.x),float(p.num.y)] for p in points}
        write(drawing_file,dict(inputs=draw_inputs,positions=positions))
    drawing=read(drawing_file)
    if drawing["inputs"]!=draw_inputs:raise ValueError("Changed drawing fixture")
    positions=drawing["positions"]
    if set(positions["orthocenter"])!=set(positions["original"])|{"h"}:raise ValueError("Unexpected named points")
    paired=all(positions["orthocenter"][k]==v for k,v in positions["original"].items())
    if not paired:raise ValueError("The original named points moved after supplying the intersection")
    arms={}
    for seconds in (60,600):
        order=["original","orthocenter"] if seconds==60 else ["orthocenter","original"]
        for repetition in (1,2):
            if repetition==2:
                if arms[f"{seconds}-1-original"]["solved"] or not arms[f"{seconds}-1-orthocenter"]["solved"]:break
                order.reverse()
            for label in order:
                key=f"{seconds}-{repetition}-{label}"
                text=figures[label]
                expected=dict(**inputs,name=NAME,cpu=7,arm=label,seconds=seconds,repetition=repetition,figure_sha256=sha(text.encode()),
                              drawing_file_sha256=digest(drawing_file))
                path=OUTPUT/"records"/(key+".json")
                if checkout and not path.exists():
                    cfg=deepcopy(baseline);cfg["budget"]["time_s"]=seconds
                    result,events=run_one(checkout,text,cfg,solve,observer)
                    write(path,dict(inputs=expected,problem=text,result=result,events=events))
                rec=read(path)
                if rec["inputs"]!=expected or rec["problem"]!=text or rec["result"]["solved"]!=bool(rec["result"]["proof"]):
                    raise ValueError(f"Changed orthocenter trial {key}")
                stop,stage=classify(rec)
                arms[key]=dict(solved=rec["result"]["solved"],outcome=stop,stage=stage,sha256=digest(path),
                               goal_reached=any(e.get("goal_check") for e in rec["events"]))
                print(key,arms[key],flush=True)
    write(OUTPUT/"summary.json",dict(inputs=inputs,name=NAME,original_coordinates_identical=paired,arms=arms))
    lines=["# Naming the orthocenter in the 1992–93 concyclicity problem","",
           "The source argument compares directed products on the two altitudes through their intersection. The experiment added that intersection to the original input and retained the same concyclicity goal. The seed-zero coordinates of every original named point agreed exactly. [Design](protocol.md) · [Checked drawings](drawing.json) · [Source argument](../exact-coordinates/extra-proofs.md)","",
           "| Budget | Repetition | Figure | Stopping reason | Stage | Reached goal |","|---:|---:|---|---|---|---|"]
    for key,r in arms.items():
        seconds,rep,label=key.split("-")
        lines.append(f"| {seconds} s | {rep} | [{label}](records/{key}.json) | {r['outcome']} | {r['stage']} | {'yes' if r['goal_reached'] else 'no'} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",type=Path)
    args=parser.parse_args()
    run(args.checkout.resolve() if args.checkout else None)
