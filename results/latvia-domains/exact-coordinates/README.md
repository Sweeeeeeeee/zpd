# Exact geometry checks on the 43 entries without a DD–AR proof

The historical runs and their selected repairs produced proofs for 22 of 65 Latvian contest entries. All **43 remaining entries** entered this independent check. A restricted coordinate verifier certified every encoded goal for **22 of those 43 entries**, representing **21 distinct strings**. Two editions used the same equilateral-triangle construction. The [per-entry index](case-index.md) also links a geometric analysis for each of the other 21 cases. The 32 goal occurrences across these 22 entries reduce to exact zero, including both possible orientations of equilateral constructions whenever present. The analysis runs outside DD–AR and adds no DD–AR proof records. [Exact residuals for all 43 entries](residuals.json) · [Historical per-entry outcomes](../failure-audit/problem-outcomes.jsonl)

| Restricted symbolic check | Contest entries | Interpretation |
|---|---:|---|
| Every goal is an identity | 22 | Exact equality on the nondegenerate domain of the parameterization |
| Unsupported construction or goal | 18 | The verifier identifies the unimplemented operations |
| Unsupported joint intersection | 3 | The verifier recognizes the primitives but does not solve these line–circle or circle–circle constraint pairs |
| Total | 43 | 42 distinct formalization texts |

## What the calculation establishes

A similarity normalizes the first two points of a free starting segment or triangle. The other free coordinates remain symbolic. Isosceles and right triangles and isosceles trapezoids use their defining symmetry or orthogonality. The height parameters admit either sign, and equilateral triangles branch explicitly over both signs of $\sqrt{3}$. For an acute triangle the coordinates range over all triangles, so an identity on that larger parameter space also holds on the acute subset. Each parameter on a line varies freely. For a circle centered at $O$ through $O+v$, a variable $t$ gives

$$O+\frac{1-t^2}{1+t^2}v+\frac{2t}{1+t^2}Jv,$$

where $J$ rotates a vector through $90^\circ$. This chart covers the circle except its antipode. Continuity supplies the antipode wherever all subsequent constructions and predicates remain defined.

Every dependent point follows its construction in order. For example, a second line–circle intersection reflects the known chord endpoint in the perpendicular foot of the center on the line. The verifier tests parallelism and collinearity by determinants, perpendicularity by dot products, congruence by squared lengths and concyclicity by the translated circle determinant. Directed line-angle equality uses the sine of the angle difference after clearing the positive direction norms. The residuals are exact rational or algebraic expressions, with no sampling or numerical tolerances used as proof. The scope assumes the named lines, circles, angle directions and intersections exist as specified. The expressions cannot certify the ordering of real points in a printed problem or the feasibility of every formal parameter value. [Verifier](../../../bench/latvia/exact_coordinates.py)

An independently rerun calculation reproduced the complete saved JSON byte for byte. The run compared every input SHA-256 with the historical outcome record. Two residuals for national 2001–02 grade 12 P4 initially printed as an unevaluated zero times $\sqrt3$. The saved values use their exact canonical value, zero. A separate hand calculation below checks the same two goals. [Problem](../../../problems/latvia/geometry_translated/national/2001-02_52/grade12/p4.txt)

## Five worked examples from the 22 entries

- **National 1988–89, grade 8 P3.** Set $A=0$, $B=b$, $C=c$, $D=d$, $X=x$. The defining perpendiculars give $(x-b/2)\cdot(d-c)=0$ and $(x-d/2)\cdot(c-b)=0$. Adding them yields $x\cdot(d-b)=c\cdot(d-b)/2=0$ since $AC\perp BD$. Thus $AX$ and $AC$ share the direction perpendicular to $BD$. The separate 180-second depth-two run reached its 20-call limit. This is a short argument for the same goal the bounded search missed. [Problem](../../../problems/latvia/geometry_translated/national/1988-89_39/grade08/p3.txt) · [Depth experiment](../depth-followup-180.json)
- **National 2017–18, grade 11 P2.** Set $H=0$. Isosceles symmetry gives $b=-c$ and $a\cdot c=0$. Since $E$ is the foot of $H$ on $AC$, $e\cdot a=e\cdot c=e\cdot e$. The midpoint $O=e/2$ now satisfies $2(o-a)\cdot(e-b)=(e-2a)\cdot(e+c)=0$. [Problem](../../../problems/latvia/geometry_translated/national/2017-18_68/grade11/p2.txt)
- **National 2017–18, grade 12 P2.** Affine coordinates $A=(0,0),B=(3,0),C=(0,3)$ preserve fractions along a single line. On $DF$ a point has coordinates $(1+t,t)$. The line $EH$ has equation $x+2y=2$, so $t(P)=1/3$. The line $EG$ has $2x+y=4$, so $t(R)=2/3$. The three consecutive segments on $DF$ have equal lengths. [Problem](../../../problems/latvia/geometry_translated/national/2017-18_68/grade12/p2.txt)
- **Open 2021–22, grade 11 P3.** Set $A=(0,0)$, $C=(1,0)$, $D=(u,v)$ with $u^2+v^2=1$. The reflected point is $E=(u,-v)$. Projection gives $B=(u^2,-uv)$ and $H=(u,0)$, while $M=((1+u)/2,v/2)$. The vector identity $B-H=-2u(M-H)$ proves collinearity. [Problem](../../../problems/latvia/geometry_translated/open/2021-22_47/grade11/p3.txt)
- **National 2001–02, grade 12 P4.** Set $A=(0,0), B=(1,0), C=(t,0)$, $h=\sqrt3$ and $q=t^2-t+1>0$. The directed lines construct $B_1=(t/2,ht/2), A_1=((1+t)/2,h(1-t)/2)$ and $C_1=(1/2,-h/2)$. Their prescribed intersection is $S=t(1+t,h(1-t))/(2q)$. Thus $S-C=-t(1-t)(C_1-C)/q$. For directions $u=(t-2,ht)$ of $BB_1$ and $v=(1+t,h(1-t))$ of $AA_1$, $\det(u,v)=-2hq$ and $u\cdot v=-2q$. The directed angle is $60^\circ$ modulo $180^\circ$, matching $AC,AB_1$. These calculations apply whenever the named points define the required lines. [Problem](../../../problems/latvia/geometry_translated/national/2001-02_52/grade12/p4.txt)

## Reproduction

Run from the repository root in the project Python environment with SymPy 1.14.0. The output includes all orientations and rejected operation names.

```sh
python -m bench.latvia.exact_coordinates /tmp/latvia-exact-residuals.json
cmp /tmp/latvia-exact-residuals.json results/latvia-domains/exact-coordinates/residuals.json
```

All 21 cases outside the symbolic implementation have case-specific hand analyses. These address the nondegenerate meanings of the constructions and explicitly identify branches that need extra source assumptions. The [43-entry index](case-index.md) links each argument and its measured stop reasons. It is regenerated with `python -m bench.latvia.exact_case_index /tmp/latvia-case-index.md`. The 1977–78 midpoint problem also illustrates a source correction: the organizer proves the result for arbitrary intersecting lines, beyond the perpendicular instance in the scan. [Verified correction](../../latvia-audit/national-1978-midpoints.md) · [Historical solver records](../failure-audit/README.md)
