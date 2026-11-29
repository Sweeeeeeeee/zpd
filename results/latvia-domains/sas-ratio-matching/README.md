# Why the Python solver missed a side–angle–side similarity

National olympiad 2017–18, grade 11, problem 2 asks for $AO\perp BE$ in an isosceles triangle. $H$ is the midpoint of $BC$, $E$ is the projection of $H$ onto $AC$, and $O$ is the midpoint of $HE$. The published solution uses the additional midpoint of $BH$. The archived native solver transcript instead uses the six given points and derives the direct similarity $\triangle AHO\sim\triangle BCE$ by rule r62. The previous Python diagnostic had restored the midpoint ratios from r51. It derived the required angle and ratio, then saturated without the similarity in its nine-rule setting. [Olympiad solution, p. 6, problem 11.2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2010-2020/vol_68_uzd_atr.pdf#page=6) · [Archived native transcript](../yuclid-followup/records/latvia/national/2017-18_68/grade11/p2.json) · [Previous Python diagnostic](../python-proof-requirements/)

## The missing substitution

For positive lengths, an equal ratio $x/y=u/v$ is equivalent to $x/u=y/v$ by cross-multiplication, a rearrangement called *alternendo*. Newclid canonicalizes both $HA:HO=CB:CE$ and $AH:BC=HO:CE$ as the second spelling. Its Python matcher enumerates exchanges of the two ratios, simultaneous inversion, and segment endpoint swaps. From the stored spelling, each ratio still has two disjoint segments after those permutations. Rule r62 needs two adjacent sides of each triangle, so the shared vertices $H$ and $C$ cannot be assigned under that eight-slot pattern. [Newclid ratio canonicalization](https://github.com/Newclid/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/predicates/equal_ratios.py#L23) · [Matcher permutations](https://github.com/Newclid/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/rule_matching/efficient_statement.py#L362) · [Rule r62](https://github.com/Newclid/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/all_rules.py#L704)

The diagnostic mapper indexes both the original r62 premise and its alternendo spelling. It passes every candidate assignment to the unchanged r62 checks. This changes the index used to find substitutions. The expected assignment for $(A,B,C,P,Q,R)$ is $(a,h,o,b,c,e)$. On the same completed seed-0 control graph, the original mapper missed that assignment and the diagnostic mapper found it. Both the ratio and angle were already stored. [Matched control and terminal probes](trace-0-control.json)

## Matched measures

All original-goal trials use the archived construction, algebraic reasoning and no proposer. The compact experiment uses the nine rule labels from the native proof and geometry seeds 0, 1 and 2. Its four main conditions cross the original or diagnostic r62 matcher with r51 enabled or omitted. The positive control also supplies the exact similarity as an extra premise to the original matcher. A second pair uses the full Python rule list at seed 0. The compact and full runs cap deduction at 60 and 120 seconds, respectively. A separate 15-second traceback check detects cycles before starting the usual writer.

The one-rule fixture supplies the required angle and ratio as assumptions to test r62 independently of algebraic reasoning. It uses the same six points at seed 0 and asks only for the similarity. The original matcher saturated. The alternate index produced a one-step r62 transcript. [Fixture control](fixture-0-control.json) · [Fixture transcript](fixture-0-alternendo.json)

| Setting | Goal checks succeed, original matcher | Goal checks succeed, alternate index |
|---|---:|---:|
| Nine rules with r51, three seeds | 0/3 | 3/3 |
| Same rules with r51 omitted, three seeds | 0/3 | 0/3 |
| Full Python rules, seed 0 | 0/1 | 1/1 |

The seven original-matcher trials in the table and the three alternate-index trials without r51 exhausted deduction. The four original-goal successes with the alternate index used r62 to infer the target similarity. With r51 omitted, the angle and ratio were absent from the terminal graph at all three seeds under both matchers. The three supplied-similarity controls succeeded and printed proofs. These trials diagnose the recorded route for one problem under the listed rules and budgets. They use a diagnostic matcher confined to r62. [Compact factorial at seed 0](trace-0-alternendo-without-r51.json) · [Alternate index at seed 1](trace-1-alternendo.json) · [Alternate index at seed 2](trace-2-alternendo.json) · [Full-rule control](full-0-control.json) · [Full-rule alternate index](full-0-alternendo.json)

The four successful original-goal records with the alternate index report a self-reference in the algebraic justification for $CE\perp EH$. A separate seed-0 replay confirmed that both $CE\perp EH$ and $AE\perp EH$ had circular justifications. It replaced those two reasons during traceback using the original facts $A,C,E$ collinear and $AC\perp EH$, with the corresponding point distinctness checks. This produced a 25-step transcript including r62, transfer of the corresponding angle by r52, and the final algebraic step. The replay applied the two justification replacements after deduction and retained the measured traceback error and both replacement records. [Reconstructed seed-0 transcript](reconstructed-trace-0.json)

## Independent exact check

Normalize $H=(0,0)$, $B=(-1,0)$, $C=(1,0)$ and $A=(0,t)$ for $t>0$. Let $u=1+t^2$. Orthogonal projection gives $E=(t^2,t)/u$ and $O=E/2$. The rotation $R(x,y)=(-y,x)$ followed by scaling by $2/t$ sends $\overrightarrow{HA}$ to $\overrightarrow{CB}$ and $\overrightarrow{HO}$ to $\overrightarrow{CE}$. Both pairs have positive lengths and form noncollinear triangles for $t>0$. This proves the similarity in the required correspondence and also sends $\overrightarrow{AO}$ to $\overrightarrow{BE}$. A quarter-turn makes these two vectors perpendicular. A reflection of the initial drawing preserves the angle and similarity statements.

The separate audit of the 25-step reconstruction found eight algebraic steps. Two follow from the equations on the printed line, five are outside their linear span, and one needs an additional angle-branch condition. The corrected traceback therefore gives an acyclic transcript with outstanding justification requirements. [Step-by-step audit](../printed-ar-audit/reconstructed.json)

## Reproduce

Run with the matched Python dependencies described in the archived records. Each command saves individual measurements, including the source hashes, affinity, niceness and thread limits. Supply logical CPUs appropriate for the host.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice -n 10 taskset -c 9 python -m bench.latvia.sas_ratio_matching /tmp/zpd-sas-study fixture
nice -n 10 taskset -c 10 python -m bench.latvia.sas_ratio_matching /tmp/zpd-sas-study trace
nice -n 10 taskset -c 8 python -m bench.latvia.sas_ratio_matching /tmp/zpd-sas-study full
nice -n 10 taskset -c 10 python -m bench.latvia.sas_ratio_traceback \
    /tmp/zpd-sas-study/trace-0-alternendo.json /tmp/zpd-sas-study/reconstructed-trace-0.json
```
