"""Run ordinary deduction as a matched control for both reference-guided arms."""
import argparse
import json
import os
from pathlib import Path
import signal
import sys
from time import monotonic

from guided_rule_replay import CPUS, TRANSFER, selected_cases
from mapper_transfer import Expired, expire, measure
from python_midpoint_control import ARCHIVE, DOMAIN, digest, frozen_solver, read, sha, write

OUTPUT = DOMAIN / "unguided-controls"
DRIVER = Path(__file__).resolve()


def one(name, lane, role, checkout):
    case = selected_cases()[name]
    os.sched_setaffinity(0, {CPUS[lane]})
    os.setpriority(os.PRIO_PROCESS, 0, 10)
    frozen_solver(checkout, role, dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
    from ddar.engine import build_solver, complete_ar_traceback
    from ddar.rule_config import DDARConfig
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    cfg = DDARConfig.from_json(checkout/"ddar/configs/domains/full.json")
    problem = JGEXProblemBuilder(rng=0).with_problem_from_txt(case["text"]).build()
    solver = build_solver(problem, cfg, seed=0)
    signal.signal(signal.SIGALRM, expire)
    stage, error, goal, proof = "deduction", None, False, None
    started = monotonic()
    signal.setitimer(signal.ITIMER_REAL, 80)
    try:
        stage = "goal" if solver.run() else "exhausted"
    except Expired:
        stage = "deduction_limit"
    except Exception as exc:
        stage, error = "deduction_error", f"{type(exc).__name__}: {str(exc)[:180]}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    stopped = monotonic()
    extraction_error = None
    signal.setitimer(signal.ITIMER_REAL, 15)
    try:
        goal = solver.proof_state.check_goals()
        if goal:
            complete_ar_traceback(solver)
            proof = solver.proof()
    except Expired:
        extraction_error = "goal_check_or_extraction_limit"
    except Exception as exc:
        extraction_error = f"{type(exc).__name__}: {str(exc)[:180]}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return dict(outcome="transcript" if proof else "goal_only" if goal else "no_transcript",
                proof=proof, goal=goal, deduction=stage, error=error, extraction_error=extraction_error,
                deduction_s=round(stopped-started,3), extraction_s=round(monotonic()-stopped,3))


def run(args):
    if args.one:
        print(json.dumps(one(args.one,args.lane,args.role,args.checkout.resolve()),ensure_ascii=False))
        return
    pairs = read(DOMAIN/"guided-incidence-repair/pairs.json")["cases"]
    rows = {}
    for i,(name,case) in enumerate(sorted(selected_cases().items())):
        lane = i%len(CPUS)
        if args.lane is not None and lane!=args.lane:
            continue
        roles = ("original","revised") if (i//len(CPUS))%2==0 else ("revised","original")
        rows[name]=dict(augmented=case["augmented"])
        for role in roles:
            trials=[]
            for rep in (1,2):
                if rep==2 and not trials[0]["returned"]:
                    break
                path = OUTPUT/"records"/name/f"{role}-{rep}.json"
                inputs=dict(name=name, role=role, repeat=rep, cpu=CPUS[lane], input_sha256=sha(case["text"].encode()),
                            manifest_sha256=digest(ARCHIVE/f"{role}-inputs.json"), method_sha256=digest(DRIVER),
                            watchdog_sha256=digest(DRIVER.with_name("mapper_transfer.py")),protocol_sha256=digest(OUTPUT/"protocol.md"))
                if args.lane is not None and not path.exists():
                    checkout=getattr(args,role).resolve()
                    cmd=[sys.executable,str(DRIVER),"--one",name,"--lane",str(lane),"--role",role,"--checkout",str(checkout)]
                    result,peak=measure(cmd,checkout)
                    write(path,dict(inputs=inputs,result=result,peak_mib=round(peak/1024**2,2)))
                rec=read(path)
                if rec["inputs"]!=inputs:
                    raise ValueError(f"Unexpected control inputs at {path}")
                result=rec["result"]
                proof=result.get("proof")
                if proof and ("# Proof:" not in proof or " : Proved [" not in proof):
                    raise ValueError(f"Unrecognized transcript {path}")
                trials.append(dict(returned=bool(proof), proof_sha256=sha(proof.encode()) if proof else None,
                                   outcome=result["outcome"],stage=result.get("deduction"),error=result.get("error"),sha256=digest(path)))
            rows[name][role]=dict(runs=trials, guided=pairs[name]["before" if role=="original" else "after"],
                                  repeat_identical=len(trials)==2 and trials[0]["proof_sha256"]==trials[1]["proof_sha256"])
            print(name,role,trials[0]["outcome"],flush=True)
    if args.lane is None:
        write(OUTPUT/"summary.json",dict(cases=rows))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lane", type=int,choices=range(len(CPUS)))
    p.add_argument("--one")
    p.add_argument("--checkout",type=Path)
    p.add_argument("--role",choices=("original","revised"))
    p.add_argument("--original",type=Path)
    p.add_argument("--revised",type=Path)
    run(p.parse_args())
