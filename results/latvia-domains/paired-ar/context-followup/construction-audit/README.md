# Construction assumptions behind the remaining angle steps

This audit examines the 18 angle steps that remained after the [earlier context check](../README.md). Eleven follow from exact integer combinations of angle equations obtained by expanding the frozen constructions. One of those witnesses also uses two earlier midpoint deductions. Four more follow from the full geometric meaning of the constructors, including their specified internal or external angle bisectors. The final three hold on the original run's branches and have exact counterexamples on other branches admitted by the same constructions. [Case records, exact witnesses and branch observations](results.json)

| Source of the reconstruction | Steps |
|---|---:|
| Integer combinations of equations from construction facts | 10 |
| Integer combinations also using earlier midpoint deductions | 1 |
| Additional exact geometric identities | 4 |
| Conditional on a ray or equilateral orientation | 3 |
| **Total** | **18** |

The conclusions apply to individual implications in the formalized diagrams. Translation equivalence and the other derivations require separate checks. Direction equations assume the named lines have distinct endpoints. Geometry using a circle, a triangle or their intersections also assumes the corresponding objects exist and are nondegenerate. The initial 14 steps and 10 steps recovered with directly stated construction equations retain their earlier classifications. [Original study and historical construction equations](../../README.md)

## Integer combinations from expanded assumptions

The generator obtains primitive predicates from the Newclid constructors with all goals removed. It records the constructor and clause giving each `J` predicate. The geometry expansions use collinearity, inscribed angles, equal radii, isosceles base angles, triangle midsegments and perpendicular bisectors. Each certificate records the original predicate references, the equations derived from them, and the multipliers. Addition takes place modulo π with integer multipliers. Earlier numbered facts, where used, precede the target step. [Generator and exact arithmetic](../../../../../bench/latvia/context_geometry.py)

| Contest entry | Step | Construction facts that supply the missing equations |
|---|---:|---|
| National 1978–79, grade 10 extra, problem 5 | 4 | Both cited lines are triangle midsegments parallel to A₁C₂. |
| National 1993–94, grade 9, problem 2 | 4 | Three cyclic quadrilaterals ALMO, BMNO and CKNO, together with their shared lines, give the Miquel angle equality. |
| National 2001–02, grade 9, problem 2 | 3, 6 | Reflection in O makes BD a diameter. The resulting right angles at C and A give the reported parallels to the altitudes. |
| National 2015–16, grade 9, problem 2 | 2 | The omitted BF = BD gives the angles of isosceles triangle BFD. The stated incidences identify the remaining line directions. |
| National 2016–17, grade 11, problem 3 | 4 | The omitted cyclic quadrilateral AOPS links the inscribed angles of the other two circles through the stated incidences. |
| Open 1976–77, grade 10, problem 1 | 5 | A, O₂, O₃ and Q share a circle centered at O₁. Two inscribed angles, two base-angle relations and the reflection perpendicular give O₂P ∥ O₂Q. |
| Open 1999–2000, grade 10, problem 3 | 5 | ABCD is cyclic, BD = BE and CD = CE. The midpoint construction also gives MR ∥ BE. |
| Open 2002–03, grade 7, problem 4 | 10 | The distance chain AC = AD = BD = BE and AC = CE puts E on the perpendicular bisector through E₁. |
| Regional 1990–91, grade 8, problem 2 | 4 | K, M and P are collinear. Steps 2 and 3 give KM ∥ AD and NP ∥ AD by midsegments. |
| Preparatory 1987–88, grade 7, problem 2 | 4 | AB = BC and AD = CD put both B and D on the perpendicular bisector of AC. |

The national 2015–16 step 2 certificate supplies a missing antecedent of the earlier context reconstruction of step 8. That reconstruction still depends on the numerical orientation premise printed in the similarity step. [Earlier step 8 certificate](../results.json)

## Additional exact derivations

For a nonzero complex vector $z$, write $\phi(z)=z/\bar z$. Equal values of $\phi$ represent equal undirected line directions. If $u$ and $v$ are unit vectors, then $\phi(u+v)=uv$ and $\phi(u-v)=-uv$ wherever these vectors are nonzero. Rotation by 90° multiplies $\phi$ by −1. These identities retain the choice of internal or external bisector. They avoid dividing a congruence modulo π by 2.

**National 1976–77, grade 9, problem 1, step 12.** Let $a,b,c,d$ be the unit vectors along the directed edges AB, BC, CD and DA. At B the internal bisector points along $b-a$, and the perpendicular through B is the line WX. Its direction quotient is $ab$. The other external bisectors through C, A and D have quotients $bc,da,cd$ respectively. The two angles in step 12 have quotients $bc/(ab)$ and $cd/(da)$, which are both $c/a$. This uses the four internal incenters and four perpendiculars of the construction. It works whenever the relevant bisectors, intersections and lines exist. [Formalization](../../../../../problems/latvia/geometry_translated/national/1976-77_27/grade09/p1.txt)

**National 1982–83, grade 11, problem 5, step 3.** Use complex coordinates with P at the origin and the circle centers $w$ and $o$ real and nonzero. Let $a$ represent A. Since A lies on the circle centered at $w$ through P, $a\bar a=w(a+\bar a)$. The tangent at A contains B and C and has equation

$$
(\bar a-w)z+(a-w)\bar z=a\bar a.
$$

On the larger circle, $z\bar z=o(z+\bar z)$. Substituting $\bar z=oz/(z-o)$ into the tangent equation gives a quadratic with leading coefficient $\bar a-w$ and constant $o a\bar a$. Its roots are the distinct intersections $b,c$. Their product is $o a\bar a/(\bar a-w)=a^2 o/w$, using $a(\bar a-w)=w\bar a$. The ratio $bc/a^2$ is real and nonzero, so the directed line angles from AP to BP and from CP to AP agree modulo π. This allows the external as well as the internal bisector of the two rays from P. [Formalization](../../../../../problems/latvia/geometry_translated/national/1982-83_33/grade11/p5.txt)

**Regional 2021–22, grade 12, problem 3, step 3.** Write $u,v,w$ for the three consecutive unit vectors along AB, BC and CD, whose lengths agree. The line directions of AC and BD have quotients $uv$ and $vw$. If $t$ points from A to D, the internal bisectors AX and DX have quotients $ut$ and $(-t)(-w)=tw$. Thus both ratios $\phi(ED)/\phi(EA)$ and $\phi(DX)/\phi(AX)$ equal $w/u$. [Formalization](../../../../../problems/latvia/geometry_translated/regional/2021-22_72/grade12/p3.txt)

**Preparatory 1999–2000, grade 10, problem 4, step 5.** Set $A=(0,0)$, $B=(2,0)$ and $C=(x,y)$. The orthocenter is $H=(x,h)$ with $h=x(2-x)/y$. The circumcenter of ABC is $O_1=(1,s)$ with $2s=y-h$. The candidate $O_2=(1,-s)$ is equidistant from A and B. Its squared distance to H minus its squared distance to A is $x^2-2x+h^2+2sh=x^2-2x+hy=0$. Thus $O_2$ is the circumcenter of ABH. The vectors AO₁ and BO₂ have opposite signs and represent the same line direction. [Formalization](../../../../../problems/latvia/geometry_translated/school/1999-00_50/grade10/p4.txt)

## Branches with exact counterexamples

**Open 2001–02, grade 10, problem 4, steps 4 and 15.** The formalization prescribes the directed *line* angle from BM to BN as 60° modulo 180°. The ordinary ray angle MBN can therefore be 60° or 120°. The excenter E is on the internal ray bisector at B and the external bisectors at M and N. Reflection in an external bisector maps one unit ray to the negative of the other, so A lies past M on ray BM and C lies past N on ray BN.

Write $m=BM$, $n=BN$, $t=MN$ and let $u,v$ be the unit vectors along BM and BN. Taking B as origin gives $A=(m+t)u$, $C=(n+t)v$ and $E=mn(u+v)/(m+n-t)$. With the 60° ray angle, $t^2=m^2+n^2-mn$. The coefficient of the determinant of A−E and C−E in the $u,v$ basis vanishes by this identity. To check that O lies on AN, put $O=xu+yv$ and use the two equations $x+y/2=(m+t)/2$ and $x/2+y=(n+t)/2$ for equal distances to A, B and C. Substitution gives $n(x-m-t)+(m+t)y=0$ by the same identity. Interchanging A and C and M and N proves the other encoded collinearity.

For an exact 120° example, let $B=0$, $M=(1,0)$, $N=(-1/2,-\sqrt{3}/2)$ and $R=1+\sqrt{3}$. The prescribed directed line angle remains 60°. The excenter is $(2+\sqrt{3})(M+N)$, the reflected points are $A=RM$, $C=RN$, and the circumcenter of ABC is $O=A+C$. The recorded determinants for A,E,C, A,N,O and C,M,O are all nonzero. Goal-blind draws from seeds 0–59 found the alternate ray at seed 29. Both printed steps and both encoded goals failed on that draw. The other 59 drew the 60° branch and passed. The existing published drawing experiment used seeds 32–95 and keeps its recorded results. [Formalization](../../../../../problems/latvia/geometry_translated/open/2001-02_29/grade10/p4.txt) · [Earlier drawing experiment](../../../../latvia-audit/)

The original scan produced a transcript for this entry under all three full-rule and all three circle-rule policies with AR enabled. Setting aside this entry alone leaves 20 of 64 entries in the original union and 21 of 64 after the targeted reruns. The archived run counts represent the original measured outcomes. [Original benchmark and paired reruns](../../../completed/)

The following candidate uses equilateral marker rays to prescribe the ordinary 60° angle. For any pair of positive lengths BM and BN, a common marker length BU = BV greater than both makes M and N interior points of the two marker segments. The two markers introduce an auxiliary scale and change the starting point set, so a proof-search comparison would require a separate benchmark.

```text
b u = segment b u; v = eq_triangle v b u; m = between_bound m b u; n = between_bound n b v; e = excenter e b m n; a = reflect a n m e; c = reflect c m n e; o = circle o a b c ? coll a n o; coll c m o
```

We ran the candidate through `pipeline.check_figure.check_figure` with goals withheld and seeds 0–59. Fifty-eight attempts built without coincident points, and all 58 satisfied both goals. Seeds 27 and 49 failed during construction. Seed 29 built and passed, although adding the markers changes the drawing generated from the seed. A separate prospective full-rule deduction replay at seeds 0 and 29 reached the 60-second limit on both texts at both seeds. [Per-seed candidate measurements](guarded-rays-figure.json) · [Matched prospective solver runs](guarded-ray/)

**Preparatory 2001–02, grade 8, problem 2, step 0.** With $A=(0,0)$, $B=(t,0)$ and $C=(c,0)$, the equilateral vertices are $M=(t/2,\pm\sqrt{3}t/2)$ and $N=((t+c)/2,\pm\sqrt{3}(c-t)/2)$. Their signs are independent. The printed direction equality requires matching signs relative to the ordered bases AB and BC. For $t=1,c=3$ and opposite signs, the printed equality fails, while the lengths AN and CM both have squared length 7. In general both squared lengths equal $t^2-tc+c^2$ regardless of the signs. The original length theorem therefore holds on both branches. The goal-blind 60-draw sample contained 30 matching and 30 opposite orientations. All 60 satisfied the length goal. [Formalization](../../../../../problems/latvia/geometry_translated/school/2001-02_52/grade08/p2.txt)

## Why the archived engine omits equations

The original project engine fills in AR premises when the proof is extracted. Newclid's AR table first substitutes the existing equations into each new expression, then registers the changed row under the label of the new predicate. Traceback selects labels by solving against that changed matrix, leaving earlier substitutions out of the recorded support. The included example adds $x=y$ first. After eliminating one of them, it adds equality of the eliminated variable and $z$. The table reports only the second label when asked why the retained variable equals $z$. The original second equation alone leaves the retained variable free. [Original project engine](https://github.com/Sweeeeeeeee/zpd/blob/c5ae501/ddar/engine.py) · [Newclid AR table at ac6550732a95](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/deductors/sympy_ar/ar_table.py)

Newclid's proof justification also supplies empty coefficient dictionaries and a multiplier of 1 as placeholders. Its expression test checks for a constant residual, including nonzero constants. Its expected parallel, perpendicular and angle families use the numerical drawing. This explains why a label list or an empty coefficient block cannot verify an inference in undirected angles modulo π. The counterexamples establish which branches invalidate three specific archived steps. The exact certificates establish the other implications under their stated premises independently of the AR table. [Newclid justification and expression code](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/deductors/sympy_ar/algebraic_manipulator.py) · [Expected angle families](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/deductors/sympy_ar/table_angles.py)

## Reproduce

Run from the repository root with the project environment for the archived Newclid version. The code checks the frozen problem hashes, reproduces the integer certificates and exact symbolic algebra, replays the seeds without goals, and demonstrates the traceback example in isolation.

```sh
PYTHONHASHSEED=0 python -m bench.latvia.context_geometry --check
```
