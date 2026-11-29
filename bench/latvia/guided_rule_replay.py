"""Check reference-selected inference targets using only historical Python justifications."""
import argparse
from itertools import chain, permutations, product
import json
import os
from pathlib import Path
import signal
import sys
from time import monotonic

from frontier_rule_check import step_points
from mapper_transfer import Expired, expire, measure
from native_rule_replay import TRANSFER, selected_cases
from native_trace_frontier import native_result, transcript
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, sha, write

OUTPUT = DOMAIN / "guided-rule-replay"
CPUS = (1, 3, 8, 10)
DRIVER = Path(__file__).resolve()


def apply_reference_rule(state, target, rule, step, points):
    from newclid.predicate_types import PredicateArgument
    from newclid.predicates import predicate_from_construction
    from newclid.predicates._index import PredicateType
    from newclid.problem import PredicateConstruction
    from newclid.rule_matching.mapping_matcher import MappingMatcher

    target_op, *target_args = step["expression"].split()
    values = tuple(x for x in target_args if x[0].isalpha())
    variables = {v for part in rule.premises + rule.conclusions for v in part.variables}
    constants = {v: PredicateArgument(v) for v in variables if not v[0].isalpha()}
    free_points = tuple(PredicateArgument(p) for p in points)
    checked = 0

    class OneBinding:
        def __init__(self, assignment):
            self.assignment = assignment

        def mappings(self, *args, **kwargs):
            yield self.assignment

    for conclusion in rule.conclusions:
        slots = [v for v in conclusion.variables if v[0].isalpha()]
        if str(conclusion.name) != target_op or len(slots) != len(values):
            continue
        seen = set()
        for ordering in chain((values,), permutations(values)):
            if ordering in seen:
                continue
            seen.add(ordering)
            bound = dict(constants)
            bound.update({v:PredicateArgument(a) for v, a in zip(slots, ordering)})
            if any(bound[v] != a for v, a in zip(slots, ordering)):
                continue
            try:
                candidate = PredicateConstruction.from_predicate_type_and_args(
                    PredicateType(conclusion.name), tuple(bound[v] for v in conclusion.variables))
                if predicate_from_construction(candidate, state.symbols.points) != target:
                    continue
            except (KeyError, ValueError):
                continue
            free = sorted(variables - bound.keys())
            for extra in product(free_points, repeat=len(free)):
                assignment = bound | dict(zip(free, extra))
                checked += 1
                try:
                    matches = MappingMatcher(OneBinding(assignment)).match_theorem(rule, state)
                except (KeyError, ValueError):
                    continue
                for why in matches:
                    if why.predicate != target:
                        continue
                    state.apply(why)
                    if target in state.graph.hyper_graph:
                        return dict(status="checked_rule", binding=assignment, candidates=checked,
                                    premises=sorted(map(str, why.premises)))
    return dict(status="no_checked_binding", candidates=checked)


def one(name, lane, checkout):
    case = selected_cases()[name]
    plan = dict(read(TRANSFER), cpu_affinity=[CPUS[lane]])
    os.sched_setaffinity(0, {CPUS[lane]})
    os.setpriority(os.PRIO_PROCESS,0,10)
    frozen_solver(checkout, "original", plan)
    from ddar.engine import build_solver, complete_ar_traceback, prepare_rule
    from ddar.rule_config import DDARConfig
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicates import predicate_from_construction
    from newclid.problem import PredicateConstruction

    src = native_result(name, case)
    steps = transcript(src)
    cfg = DDARConfig.from_json(checkout/"ddar/configs/domains/full.json")
    rules = {r.id: prepare_rule(r) for r in cfg.rules()}
    solver = build_solver(JGEXProblemBuilder(rng=0).with_problem_from_txt(case["text"]).build(), cfg, seed=0)
    state=solver.proof_state
    original_size=len(state.graph.hyper_graph)
    signal.signal(signal.SIGALRM, expire)
    start=monotonic()
    tried={};accepted=set()
    for sweep in (1,2):
        before=len(accepted)
        for i,step in enumerate(steps):
            if i in accepted or monotonic()-start>=80:
                continue
            seconds=min(3, 80-(monotonic()-start))
            if seconds<=0:break
            signal.setitimer(signal.ITIMER_REAL,seconds)
            try:
                target=predicate_from_construction(PredicateConstruction(string=step["expression"]),state.symbols.points)
                if target is None:
                    result=dict(status="invalid_predicate")
                elif not target.check_numerical():
                    result=dict(status="drawing_disagreement")
                elif state.check(target):
                    result=dict(status="state_check")
                else:
                    rid=step["rule"].split()[0]
                    result=(apply_reference_rule(state,target,rules[rid],step,step_points(src,step))
                            if rid in rules else dict(status="no_named_rule_or_algebra_check"))
            except Expired:
                result=dict(status="step_limit")
            except Exception as exc:
                result=dict(status="engine_error",error=type(exc).__name__,detail=str(exc)[:180])
            finally:
                signal.setitimer(signal.ITIMER_REAL,0)
            tried.setdefault(str(i),[]).append(dict(sweep=sweep, expression=step["expression"], native_rule=step["rule"],**result))
            if result["status"] in ("state_check","checked_rule"):
                accepted.add(i)
        if before==len(accepted) or len(accepted)==len(steps):break
    at_end=monotonic()
    goal=False;proof=None;failure=None
    signal.setitimer(signal.ITIMER_REAL,15)
    try:
        goal=state.check_goals()
        if goal:
            complete_ar_traceback(solver)
            proof=solver.proof()
    except Expired:
        failure="goal_check_or_extraction_limit"
    except Exception as exc:
        failure=f"{type(exc).__name__}: {str(exc)[:160]}"
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
    if proof and "# Proof" not in proof:
        raise ValueError("Returned body has no proof section")
    return dict(outcome="transcript" if proof else "goal_only" if goal else "no_transcript", native_steps=len(steps),
                checked_steps=len(accepted), checked_rule_steps=sum(any(q["status"]=="checked_rule" for q in row) for row in tried.values()),
                guidance_s=round(at_end-start,3), extraction_s=round(monotonic()-at_end,3),
                initial_facts=original_size, final_facts=len(state.graph.hyper_graph), goal=goal, proof=proof,
                extraction_error=failure, steps=tried)


def run(lane, checkout):
    population=selected_cases()
    inputs=dict(driver_sha256=digest(DRIVER), protocol_sha256=digest(OUTPUT/"protocol.md"), transfer_sha256=digest(TRANSFER),
                trace_parser_sha256=digest(DRIVER.with_name("native_trace_frontier.py")),
                reference_points_sha256=digest(DRIVER.with_name("frontier_rule_check.py")),
                watchdog_sha256=digest(DRIVER.with_name("mapper_transfer.py")))
    rows={}
    for index,(name,case) in enumerate(sorted(population.items())):
        assigned=index%len(CPUS)
        if lane is not None and lane!=assigned:continue
        trials=[]
        for rep in (1,2):
            if rep==2 and not trials[0]["returned"]:break
            path=OUTPUT/"records"/name/f"run-{rep}.json"
            expected=dict(**inputs,name=name, cpu=CPUS[assigned], repeat=rep, augmented=case["augmented"],
                          input_sha256=sha(case["text"].encode()),native_record_sha256=case["native_record_sha256"],
                          native_proof_sha256=sha(native_result(name,case).encode()))
            if checkout and not path.exists():
                command=[sys.executable,str(DRIVER),"--lane",str(assigned),"--checkout",str(checkout),"--one",name]
                result,peak=measure(command,checkout)
                write(path,dict(inputs=expected,result=result,peak_mib=round(peak/1024**2,2)))
            rec=read(path)
            if rec["inputs"]!=expected:raise ValueError(f"Changed inputs at {path}")
            result=rec["result"]
            returned=bool(result.get("proof"))
            if returned != (result["outcome"]=="transcript"):raise ValueError(f"Transcript mismatch at {path}")
            trials.append(dict(returned=returned, proof_sha256=sha(result["proof"].encode()) if returned else None,
                               outcome=result["outcome"], goal=result.get("goal",False),checked_steps=result.get("checked_steps"),
                               checked_rule_steps=result.get("checked_rule_steps"), sha256=digest(path)))
        rows[name]=dict(augmented=case["augmented"], runs=trials,
                        repeated=len(trials)==2 and trials[1]["returned"],
                        identical=len(trials)==2 and trials[1]["proof_sha256"]==trials[0]["proof_sha256"])
        print(name, rows[name]["runs"][0]["outcome"],rows[name]["repeated"],flush=True)
    if lane is not None:return
    write(OUTPUT/"summary.json",dict(inputs=inputs,cases=rows))
    lines=["# Reference-guided rule checking on 42 historical inputs","",
           "Each requested target came from an existing native proof. The archived Python checker had to establish its own premises and justifications before storing the conclusion. Earlier automatic-search measurements used the same 30 original and 12 augmented inputs. [Protocol](protocol.md) · [Automatic search](../native-rule-replay/) · [Summary and hashes](summary.json)","",
           "| Contest entry | Input | Checked reference steps | New rule applications | First run | Identical repeated transcript |","|---|---|---:|---:|---|---|"]
    for name,r in rows.items():
        first=r["runs"][0]
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}/) | {'augmented' if r['augmented'] else 'original'} | {first['checked_steps']} | {first['checked_rule_steps']} | {first['outcome']} | {'yes' if r['identical'] else '—'} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path);p.add_argument("--lane",type=int,choices=range(len(CPUS)));p.add_argument("--one")
    args=p.parse_args()
    if args.one:
        print(json.dumps(one(args.one,args.lane,args.checkout.resolve()),ensure_ascii=False))
    else:
        if args.checkout and args.lane is None:p.error("--checkout requires --lane")
        run(args.lane,args.checkout.resolve() if args.checkout else None)
