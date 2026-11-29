# Did the historical matcher enumerate the disputed assignment?

Both cases with an earlier omission and compatible premise indices were replayed twice. At the end of each run we forked the same state three ways to inspect the premise indices, run the ordinary matcher, and supply the disputed assignment. The ordinary matcher enumerated the exact assignment on all four captures. Every checked premise index included a compatible tuple. The intermediate target was already stored before any of the three checks began. [Selection and procedure](protocol.md) · [Four matched results and record hashes](summary.json)

| Contest input | Final goal in the two initial searches | Facts at capture | Candidate assignments inspected by the ordinary checker | Intermediate target |
|---|---|---:|---:|---|
| 1975–76 regional, grade 9, problem 3, original points | Reached in 48.57 and 53.64 s | 1,264 both times | 24 both times | Triangle similarity stored in both captures |
| 2007–08 school, grade 11, problem 3, supplied construction | 60 s limit both times | 1,708 and 1,734 | 2 both times | Midpoint stored in both captures |

On the 1975–76 problem the two captures contained the same set of printed facts. On the 2007–08 problem that set differed between captures. In each arm, the historical checker returned zero fresh copies of the selected intermediate target. The original omission cannot be inferred to persist across timed replays. The earlier captures and their outcomes remain available. [Regional records](records/latvia/regional/1975-76_26/grade09/p3/) · [School records](records/latvia/school/2007-08_58/grade11/p3/) · [Earlier rule checks](../explicit-rule-witnesses/)

Run `python bench/latvia/matched_mapper_omissions.py` with the research environment active to regenerate the four-replay summary from the recorded captures. Fresh captures require the frozen checkout, its original 60-second configuration and logical CPUs 7 and 11.

## Where did the full 1975–76 pipeline stop?

The ordinary historical worker twice finished deduction and began extracting proof dependencies at 50.50 and 49.91 seconds. Its 60-second watchdog stopped both attempts during extraction. A separate run reached the goal in 49.22 seconds, and a traversal visiting each ancestor once finished in 0.022 seconds. Two justifications cited their own conclusion. [Two-run protocol](export-protocol.md) · [First pipeline trace](records/latvia/regional/1975-76_26/grade09/p3/pipeline-1.json) · [Second trace](records/latvia/regional/1975-76_26/grade09/p3/pipeline-2.json) · [Complete dependency graph](records/latvia/regional/1975-76_26/grade09/p3/ancestry.json)

The perpendicular at D follows from D lying on AB and PD being perpendicular to AB. The perpendicular at F follows from F lying on BC and PF being perpendicular to BC. Each can replace the corresponding circular dependency on the nondegenerate figure. A separate source-level argument proves the goal. Let R be the circle radius. The area of triangle APB equals both AB·PD/2 and AP·BP·AB/(4R), so PD = AP·BP/(2R). The distance from P to the tangent at A is PE = AP²/(2R), since OP = OA = R. Likewise PF = BP²/(2R). Multiplication gives PD² = PE·PF. The polynomial identity extends to endpoints where the ratio encoding is undefined.

The symbolic check writes the endpoints of the chord as (u,v) and (u,−v) about the circle center. For P = (x,y), the scaled difference R²(PD² − PE·PF) equals v²(x²+y²−R²) + (R²−u²−v²)(x²−R²), which vanishes by the two circle equations. With R = 5, (u,v) = (3,4) and P moved to the center, the residual is −400. This control checks the dependence on P lying on the circle. The geometric argument and symbolic check are separate from the solver transcript. [Exact certificate](records/latvia/regional/1975-76_26/grade09/p3/certificate.json) · [Original problem](../../../problems/latvia/geometry/regional/1975-76_26/grade09/p3.md)

To verify the derived identity run `python -m bench.latvia.tangent_chord_certificate`. The recorded dependency graph came from `historical_trace_cycles.py --lane 0 --one latvia/regional/1975-76_26/grade09/p3` on logical CPU 5. The two full pipeline repetitions used `matched_mapper_export.py --repeat 1` and `--repeat 2` on logical CPU 7, with the archived checkout specified by `--checkout`.
