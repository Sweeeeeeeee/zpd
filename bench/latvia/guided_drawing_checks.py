"""Screen the remaining printed algebra targets on goal-free drawings of their inputs."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import math
import sys

from bench.latvia.context_geometry import construct
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write

SEEDS = 32


def residual(predicate, coords):
    op,*names = predicate.split()
    vec = [coords[b]-coords[a] for a,b in zip(names[::2],names[1::2],strict=True)]
    sizes = [abs(v) for v in vec]
    if min(sizes) == 0:
        raise ValueError("zero direction")
    if op in ("perp","para"):
        phase = vec[1]/sizes[1]*(vec[0]/sizes[0]).conjugate()
        return abs(phase.imag if op=="para" else phase.real)
    if op=="eqangle":
        a,b,c,d = [v/z for v,z in zip(vec,sizes)]
        return abs((b*a.conjugate()*c*d.conjugate()).imag)
    if op=="cong":
        a,b = sizes
    elif op=="eqratio":
        a,b,c,d = sizes
        a,b = a*d,b*c
    else:
        raise ValueError(op)
    return abs(a-b)/max(a,b)


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from native_rule_replay import selected_cases
    source=DOMAIN/"guided-incidence-repair/exact-steps.json"
    remaining=defaultdict(list)
    for step in read(source)["steps"]:
        if step["result"]["outcome"]!="identity":
            remaining[step["name"]].append(step)
    selected=selected_cases()
    cases={}
    for name,steps in sorted(remaining.items()):
        rows,failed=[],[]
        text=selected[name]["text"]
        for seed in range(SEEDS):
            try:
                _,diagram=construct(text,seed)
            except ValueError as error:
                failed.append(dict(seed=seed,kind=type(error).__name__))
                continue
            coords={str(p.name):complex(p.num.x,p.num.y) for p in diagram.points}
            distances=[abs(a-b) for a,b in combinations(coords.values(),2)]
            if not all(math.isfinite(x) for x in distances) or min(distances)<=1e-7*max(1,max(distances)):
                failed.append(dict(seed=seed,kind="degenerate"))
                continue
            values={str(step["step"]):residual(step["goal"],coords) for step in steps}
            rows.append(dict(seed=seed, residuals=values,
                             **({"coordinates":{p:[z.real,z.imag] for p,z in coords.items()}} if max(values.values())>1e-5 else {})))
        result=[]
        for step in steps:
            values=[r["residuals"][str(step["step"])] for r in rows]
            result.append(dict(step=step["step"],printed=step["printed"],predicate=step["goal"],
                               usable=len(values),max_residual=max(values,default=None),
                               disagreements=sum(v>1e-5 for v in values)))
        cases[name]=dict(steps=result,drawings=rows,failed=failed)
    result=dict(source_sha256=digest(source), method_sha256=digest(Path(__file__)),seed_count=SEEDS,
                threshold=1e-5, cases=cases)
    write(DOMAIN/"guided-incidence-repair/drawing-checks.json",result)
    print(Counter('disagreement' if x["disagreements"] else 'no_disagreement' if x["usable"] else 'no_drawings' for row in cases.values() for x in row["steps"]))


if __name__=="__main__":
    main()
