# Intersections supplied from the published solutions

At the point of selection, four of the 13 native deduction saturations had no known successful construction in the preceding studies. The official solutions to three of those four problems explicitly introduce intersections. Supplying those constructions recovered a proof on **all three**. Every unchanged root saturated again. Each successful intervention also worked on a drawing satisfying the printed position constraints. The published pentagon solution uses an area argument, documented separately below. [Selection and source references](protocol.md) · [Raw-record hashes, outcomes and repeat comparisons](summary.json)

| Problem | Interventions on a fixed drawing | First source-compatible positive seed | Result on that seed |
| --- | --- | ---: | --- |
| [2007–08 school, grade 11, problem 3](latvia/school/2007-08_58/grade11/p3/) | Root or M at the intersection of CE and AD | 4 | M alone recovered AH = AD |
| [2023 IMO selection, day 3, problem 3](latvia/tst/2023_imo/day3/p3/) | Two choices for adding Z crossed with four choices for adding T | 2 | Only the three variants with both Z and T recovered concyclicity |
| [2024 IMO selection, day 2, problem 1](latvia/tst/2024_imo/day2/p1/) | Root, KF intersected with BC, or LE intersected with BC | 2 | Either intersection alone recovered the directed-angle goal |

The same outcomes occurred at seed zero. The initial 2023 drawing failed a source-position check. The 2023 and 2024 positive-seed screens included the open segments in the statements. For 2024 they also checked all four half-plane and all four ordinary angle conditions, which matter for turning the solver's directed result into the source's supplementary-angle conclusion. There were 26 root/variant runs plus 12 winning-input repeats across the six drawings. All repeats returned the identical transcript on their own drawing.

For the 2007–08 trapezoid, extending CE and AD locates the midpoint of the hypotenuse of triangle MHD. On the seed-zero root, the ordinary heuristic's 21 midpoint, 31 circumcenter and 58 foot candidates had all exhausted deduction when supplied singly. The successful line intersection is outside those three construction families. [Organizer, solution 11.3, p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/SOL/2000-2010/so58_atr.pdf#page=5) · [First-family results](../yuclid-midpoint-sweep/) · [Other two families](../yuclid-remaining-families/)

For the 2023 selection, Z is the second intersection of circles ABD and ACE. T is defined independently as BX meeting AF, CY meeting AF, or the reflection of A across F. The three definitions express the point that the official solution proves is common to the three lines. No trial gives the solver their concurrence as an additional premise. On the same seed-zero root, deduction saturated with every one of 55 midpoint, 143 circumcenter and 376 foot constructions supplied singly. The 2 × 4 design distinguishes each point alone from their joint sufficiency for this fixed engine. [Organizer, p. 11](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2023_atlase_atr.pdf#page=11)

For the 2024 problem, deduction saturated on all 28 midpoint, 53 circumcenter and 129 foot constructions supplied singly on the seed-zero root. The solver proved the original directed-angle equality with either construction of the published common point. A separate geometric derivation covers the coincidence case and the half-plane restrictions that give the ordinary supplementary-angle statement. [Organizer, p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2024_atlases_uzd_atr.pdf#page=5) · [Directed and ordinary goals](../exact-coordinates/imo-selection-2024-day2.md)

The fourth problem has a short exact symbolic proof. All eight stock-engine trials on two convex drawings saturated when the two omitted source midpoints were named, alone or together. A signed-area identity gives the original goal as an explicit linear combination of the four given incidences. [Pentagon certificate and measured midpoint subsets](pentagon/)

## Reproduce

Use the primary study's versions and a single CPU. Each record contains the selected seed, all source-position screens, the exact formalizations and every raw solver return. Each search gets eight seconds after loading.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 10 nice -n 10 python -m bench.latvia.yuclid_source_intersections "$out"
python -m bench.latvia.yuclid_source_intersections "$out" --check
```
