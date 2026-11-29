"""Check a rational quadrilateral where all six printed premises hold but step 23 fails."""
from pathlib import Path

import sympy as sp

from bench.latvia.exact_coordinates import Diagram, det, point
from bench.latvia.guided_exact_steps import predicate
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write

NAME="latvia/national/2021-22_72/grade11/p2"
BASE=DOMAIN/"guided-incidence-repair"
SETUP=("a b = segment a b; m = midpoint m a b; o = free o; d = on_circle d o a; "
       "e = midpoint e o d; f = midpoint f d b; n = on_circle n o m, on_circle n e f; "
       "c = mirror c d n; g = midpoint g a o ? cong a b c d")


def main():
    source=BASE/"records"/NAME/"run-1.json"
    proof=read(source)["result"]["proof"]
    audit=read(BASE/"transcript-audit.json")["cases"]
    case,=[r for r in audit if r["name"]==NAME]
    step,=[s for s in case["algebra"] if s["step"]==23]
    screening=read(BASE/"drawing-checks.json")["cases"][NAME]["steps"]
    observed,=[s for s in screening if s["step"]==23]
    if step["goal"]!=observed["printed"] or not observed["disagreements"] or len(step["premises"])!=6:
        raise ValueError("Changed drawing or printed evidence")
    from hashlib import sha256
    if sha256(SETUP.encode()).hexdigest()!=case["formalization_sha256"] or step["goal"] not in proof:
        raise ValueError("Changed audited formalization")
    a,b,c,d,o=point(3,0),point(5,-1),point(1,5),point(0,3),point(0,0)
    m,n,e,f,g=(a+b)/2,(c+d)/2,(o+d)/2,(d+b)/2,(a+o)/2
    pts=dict(a=a,b=b,c=c,d=d,o=o,m=m,n=n,e=e,f=f,g=g)
    if len(set(pts.values()))!=len(pts):
        raise ValueError("Repeated point in exact diagram")
    def sq(u,v):
        return (u-v).dot(u-v)
    hypotheses=[sq(d,o)-sq(a,o), sq(n,o)-sq(m,o), sq(n,e)-sq(f,e)]
    if any(hypotheses) or c!=2*n-d:
        raise ValueError("Failed construction")
    cycle=[a,b,c,d,a,b]
    turns=[det(cycle[i+1]-cycle[i],cycle[i+2]-cycle[i+1]) for i in range(4)]
    if min(turns)<=0:
        raise ValueError("Nonconvex example")
    diagram=Diagram(())
    diagram.points=pts
    def residual(x):
        value,=diagram.residuals(predicate(x).split())
        return value
    premises={p:str(residual(p)) for p in step["premises"]}
    bad=residual(step["goal"])
    if set(premises.values())!={"0"} or not bad or sq(a,b)!=sq(c,d):
        raise ValueError("Expected six exact premises, a failed angle and a true final goal")
    u=sp.Matrix(sp.symbols("u1 u2"))
    v=sp.Matrix(sp.symbols("v1 v2"))
    general=sp.expand((u-v).dot(u-v) - (2*u.dot(u)+2*v.dot(v)-(u+v).dot(u+v)))
    if general:
        raise ValueError("Invalid squared-length identity")
    write(BASE/"branch-witness.json", dict(name=NAME, step=23, record_sha256=digest(source), source_sha256=digest(Path(__file__)),
          coordinates={k:[str(x) for x in p] for k,p in pts.items()},signed_turns=list(map(str,turns)),
          circle_residuals=list(map(str,hypotheses)),printed_premises=premises,target=step["goal"],
          directed_angle_residual=str(bad),squared_goal_lengths=[str(sq(a,b)),str(sq(c,d))],
          midpoint_identity_residual=str(general)))
    print("Exact convex example, zero residual for each of six cited premises, angle residual",bad,"and squared lengths",sq(a,b))


if __name__=="__main__":
    main()
