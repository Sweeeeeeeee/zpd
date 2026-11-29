# Latvian geometry benchmark

The completed scan ran 65 contest entries in 18 configurations. The original solver returned transcripts for 21 entries. Retrying 190 failed runs added one entry in three configurations, bringing recorded coverage to 22/65. One originally successful formalization allows a 120° ray angle at which both goals fail. Excluding this entry gives 20/64 original and 21/64 combined successes by contest ID. [Original runs and retries](completed/) · [Exact counterexample](paired-ar/context-followup/construction-audit/)

All 43 entries without a solver transcript built at the original drawing seed. A separate exact-coordinate method established 32 goal occurrences on 22 of them. The case audit also gives hand arguments, branch restrictions and source corrections. [Exact analysis](exact-coordinates/) · [Drawing-seed experiment](followup_drawing_seeds/)

In a separate 8-second deduction-only run on those 43 entries, stock Yuclid returned proofs on 30 entries (29 distinct texts) and saturated on 13. It used its own rule set and algebraic reasoning. Two repeated runs reproduced the saved transcripts. [Native solver records, settings and replays](yuclid-followup/) · [Limits of two printed proofs](yuclid-followup/proof-audit.md)

On these same 13 roots, the four-branch, depth-one Geo-LM and heuristic searches recovered three different entries. Geo-LM proposed two midpoints and the heuristic found a perpendicular foot. All three points reproduced their transcripts when supplied directly and were rediscovered on drawings satisfying the source's position conditions. A second search level recovered none of the remaining ten entries within the matched call limit. Restricting the heuristic by construction family exposed a sufficient midpoint at mixed rank 33 and a circumcenter in a different problem. [Matched searches, search depth and source-position checks](yuclid-proposers/)

Testing all 603 distinct literal midpoints offered at these roots yielded 16 successful constructions on seven problems. The first successful midpoint fell outside the first four positions in six of the seven. Seven roots had midpoint solutions, one further root had a circumcenter solution, and another had a three-midpoint solution. Subsequent source-guided intersections recovered three of the other four, bringing the total with a measured construction to 12 of the 13. The pentagon has a directly checked signed-area certificate. [Published intersections and pentagon](yuclid-source-intersections/) [All candidates, ranks and matched replays](yuclid-midpoint-sweep/)

Two of the 13 saturated cases yielded proofs when a single human-chosen point was supplied. Supplying the midpoint of AC and completing a parallelogram were tested on separate problems. Each unchanged input saturated again under the same stock Yuclid settings. [National grade 8 midpoint experiment](yuclid-saturation-control/) · [Baltic Way parallelogram experiment](yuclid-saturation-control/bw2022/)

A third study tried all eight subsets of three midpoints for the 2008–09 open grade 11 problem. All seven proper subsets exhausted deduction. The three-midpoint run proved the same goal and cited all three supplied midpoints. [Statements, method and results](yuclid-saturation-control/open2009/)

With algebraic reasoning enabled, the three circle-rule policies proved 10, 11 and 12 problems. The heuristic introduced the circumcenter of BCE on the 2002–03 open grade 7 problem. Geo-LM mid proposed the midpoint of AB on the 1999–2000 school grade 10 problem. Both also have proofs with no new point under the full rules. Supplying each recorded point to frozen circle-rule deduction reproduced its complete original transcript. The circumcenter was used by both search policies. Each replay made one deduction call with both proposers disabled. [Two replays with their proofs](circle-replays.json)

In the Python engine, a matched 2017–18 national problem isolated an unrecognized rearrangement in the side–angle–side similarity rule. Indexing the equivalent ratio reached the goal in four runs over two rule sets. Recovering a noncircular 25-step proof required a separate correction of two geometric justifications. [SAS rule diagnosis and proof](sas-ratio-matching/)

To reproduce the two replays, use the original `c5ae501` checkout and environment from the [domain guide](../../docs/domains.md), with the reporting checkout in `ZPD_REPORT`. From the original checkout run:

```sh
PYTHONPATH="$PWD:$PWD/geo-lm" PYTHONHASHSEED=0 python "$ZPD_REPORT/bench/latvia/replay_circle_gains.py" "$ZPD_REPORT/results/latvia-domains/completed" /tmp/circle-replays.json
```


The [13 selected rule-restoration runs](rule-addback/) isolate two individual rules that recovered proofs under the tested settings. [Earlier transcript equations](paired-ar/context-followup/) supply six additional conditional local derivations in the algebra audit.

The [all-domain catalog](domain-proofs/) lists each successful transcript, its numbered steps, cited rules, search-added constructions, elapsed time and peak memory. The [failure audit](failure-audit/) classifies the measurements for every contest entry, including the paired retries. The [pilot comparison](pilot/) reports outcomes for the nine accepted pilot entries and a separate numerical test of proposed constructions.

## Full rule set

The 22 November 2026 baseline used revision `c5ae501`, Newclid 3.0.1, numerical seed 0 and Python hash seed 0 on the local Intel Core i7-1355U. The 65 accepted translations are drawn from an 80-problem working set. Ten still await a review decision and five were rejected.

Each JSONL file has one row per accepted problem, including every proof transcript, failure reason, auxiliary construction, rule count and measured resource use. The input manifest binds the problem IDs and texts, solver sources, environment and the [frozen settings](../latvia-domain-plan.json) to their hashes. Each run allowed 60 seconds after loading and 2,048 MiB. A search could add at most one point after the initial formalization. The combined policy tried the 5.1M-parameter mid checkpoint ahead of heuristics.

| Search policy | Proved | Time limit | Line-merge error | Deduction exhausted |
|---|---:|---:|---:|---:|
| Deduction alone | 20 | 31 | 10 | 4 |
| Deduction and heuristics | 20 | 35 | 10 | 0 |
| Deduction, mid model and heuristics | 20 | 35 | 10 | 0 |

All three policies proved the same 20 problem IDs without adding a point. All three encountered the line-merge exception on the same ten IDs. The remaining outcomes apply to the configured time and search budget. A translation can already contain auxiliary points in its initial construction.

The [paired AR comparison](paired-ar/) adds the matching 65 deduction-only records with algebraic reasoning off, a targeted revised-solver repeat, an audit of the printed algebra and a comparison with five official solutions.

## Reproduce and check

At the baseline revision, follow the scan command in [the domain guide](../../docs/domains.md). The three configuration names are `full-deduction`, `full-heuristics` and `full-combined`. To regenerate the published comparison from the JSONL records in this directory, run `python -m bench.publish` at the current revision.

The [merge checks](merge-checks.json) preserve a separate diagnostic with the revised solver. The upstream examples were the three IDs that had the line-merge exception in the archived [full-domain example run](../../ddar/results/examples_python_full.txt). The Latvian diagnostic selected the first four affected IDs in lexical order in the baseline deduction configuration. The baseline row and revised measurement are both supplied for each Latvian case. The full paired retry uses the separate procedure in the domain guide. These diagnostic results do not change the counts in the table.

### Recovered grade 9 proof

In the Latvian national olympiad for 2024–25, grade 9, problem 2, point D divides AB in a 2:1 ratio. The median BE meets CD at F. The goal is BF = FE. Let T be the midpoint of AD. Then AT = TD = DB. In triangle ADC the segment TE joins two midpoints, so TE is parallel to DC. In triangle BTE, D is the midpoint of BT and DF is parallel to TE. Therefore F is the midpoint of BE.

The formalization names the original midpoint E as M and the helper T as E. With the revised solver, deduction alone proved BF = FM. An independent run from the same problem text reproduced the entire proof transcript. The three other Latvian diagnostic cases reached their 60-second limits. On the three historical Newclid examples, the revised solver proved `ar_example_paper_ratio_chasing`, exhausted deduction on `rule_r29_not_found_disguise` and reached the time limit on `b23_may_need_BUILT_IN_FNS`. [Original statement](../../problems/latvia/geometry/national/2024-25_75/grade09/p2.md) · [Formalization](../../problems/latvia/geometry_translated/national/2024-25_75/grade09/p2.txt)

### Auxiliary-point search in the full rule set

Each of the 65 problems has six original measurements with the same 70 rules, a 60-second search budget and a 2,048 MiB memory limit. We join the results by the frozen problem ID. The full scan used revision `c5ae501`. One of these 390 records was produced after scheduling began on two performance cores. The remaining 389 ran sequentially. The two new record files are [heuristics with AR off](full_no_ar-heuristics.jsonl) and [model plus heuristics with AR off](full_no_ar-combined.jsonl). The [earlier deduction comparison](paired-ar/original-full_no_ar-deduction.jsonl) supplies the third AR-off condition.

| Algebraic reasoning | Policy | Proofs | Timed out | Engine errors | Deduction exhausted | Reached depth 1 |
|---|---|---:|---:|---:|---:|---:|
| On | Deduction | 20 | 31 | 10 | 4 | 0 |
| On | Heuristics | 20 | 35 | 10 | 0 | 0 |
| On | Model and heuristics | 20 | 35 | 10 | 0 | 0 |
| Off | Deduction | 0 | 24 | 9 | 32 | 0 |
| Off | Heuristics | 0 | 55 | 9 | 0 | 1 |
| Off | Model and heuristics | 0 | 54 | 9 | 0 | 2 |

With AR enabled, the same 20 problems were proved under every policy, all at depth zero. The four problems on which deduction exhausted its rules reached the time limit under both auxiliary-point policies. With AR disabled, 30 of the 32 problems where deduction exhausted its rules timed out under both search policies. Of the remaining two, one finished the depth-one search under both policies. The other finished it only under the combined policy.

The completed AR-off search records show at least one heuristic call for one problem and at least one model call for two. The parent process records the resource outcome when a run times out. Its empty counters cannot establish how many proposals the child process tried. In the combined condition model and heuristics ran together, so these runs cannot isolate the model's own contribution. The reported coverage applies to the recorded budget and formalizations.

Run `python -m bench.latvia.policy_comparison` to rebuild the six outcome distributions, matched problem profiles and file checksums. Use `--from-scan ORIGINAL_SCAN` to validate the published rows against the frozen runner output. [Comparison code](../../bench/latvia/policy_comparison.py)

### Read a numbered proof

The [proof reader](https://zpd.aniwe.me/#proof-records) links every cited premise to its printed statement and identifies the equation-check outcome on each algebraic step. The 20 original deduction proofs contain 24 goals and 161 numbered deductions, ranging from 3 to 21 per problem (median 7). Every numbered deduction is reachable by following the printed references backward from a goal. The longest such chain has six deductions. Shortest proofs under alternative rule sequences were outside this check. The reader includes assumptions and numerical checks from each construction, so references such as `[C2]` and `[N4]` can also be followed.

Across the 20 transcripts, angle chasing appears 36 times in all 20 problems, and ratio chasing appears 12 times in nine. Among numbered geometric rules, parallel directions from collinearity (`r82`) appears 25 times in nine problems, and the isosceles base-angle rule (`r13`) appears 20 times in seven. The counts use the final proof and are checked against the engine’s own rule counters. [Indexer](../../bench/latvia/proof_catalog.py) · [Per-rule counts](../local-cpu/summary.json)

### Removing similarity rules

We compared the same 65 original deduction-only runs with AR enabled, removing 11 of the 70 rules. All 65 full-rule records ran before parallel scheduling. The 65 reduced-rule runs were scheduled in the subsequent phase. Each solve had a 60-second search budget and a 2,048 MiB limit. We compare coverage under those conditions. Wall-clock and timeout differences can also reflect scheduling. [Original restricted records](no_similarity-deduction.jsonl) · [Retained rules](../../ddar/configs/domains/no_similarity.json)

| Full-rule result | Reduced-rule result | Problems |
|---|---|---:|
| Proved | Proved | 15 |
| Proved | Exhausted deductions | 3 |
| Proved | Time limit | 2 |
| Time limit | Time limit | 31 |
| Exhausted deductions | Exhausted deductions | 4 |
| Engine error | Engine error | 7 |
| Engine error | Time limit | 2 |
| Engine error | Exhausted deductions | 1 |

Of the 20 full-rule proofs, seven cited one or more of the removed rules. Three of those seven still had a restricted proof. All 12 rediscovered proofs originally using only retained rules had identical transcripts. A thirteenth full-rule transcript used only retained rules but the restricted run timed out (open olympiad 2001–02, grade 10, P4). Its existing 21-step transcript uses only allowed rule identifiers. A timeout describes search within a budget and cannot establish a theorem’s necessity.

For the 2021–22 open olympiad grade 9 hexagon (P3), the full-rule transcript uses AA similarity and ratios, taking seven steps. In five steps the reduced solver uses the supplied equality AE = BD, two angle equalities and ASA congruence to obtain AF = CD and BC = EF. This gives a second route on the same input. The two other alternate proofs are the preparatory 1999–2000 grade 10 P4 (15 vs. 17 steps) and preparatory 2010–11 grade 9 P2 (6 vs. 5). [Original seven-step proof](https://zpd.aniwe.me/#proof-open-2021-22_47-grade09-p3) · [Annotated five-step restricted proof](https://zpd.aniwe.me/#restricted-proof-open-2021-22_47-grade09-p3)

We then repeated **both** reduced-rule timeouts among full-rule wins with a 180-second budget. With the original solver and unchanged formalizations, open 2001–02 grade 10 P4 reproduced the full configuration’s 21-step transcript byte for byte in 147.3 seconds elapsed including loading. Open 2002–03 grade 7 P4 exhausted deduction in 153.1 seconds. The two retests ran sequentially on one efficiency core (logical CPU 6), with the overnight scan on two performance cores. These outcomes are separate from the original 60-second coverage. [Both retest records and original record digests](restricted-budget-180.json)

To repeat the follow-up, activate the project environment, check out the frozen baseline `c5ae501` in a separate worktree, and run the current [retest script](../../bench/latvia/restricted_budget.py) from that worktree with both it and its `geo-lm` folder on `PYTHONPATH`, and `PYTHONHASHSEED=0`. Its arguments are the absolute path to this published evidence directory and a new output filename. Use `taskset -c 6` on the documented host and set the BLAS/OpenMP thread counts to one. The script rejects any difference from the frozen input manifest.

For the three alternate proofs, the [restricted proof reader](https://zpd.aniwe.me/#alternate-proofs) runs the same equation check as the original catalog. On the hexagon, both angle-chasing steps follow from the displayed equations. The ASA step cites the supplied side equality directly. On the 1999–2000 preparatory problem, all three algebraic steps still require more context. On the 2010–11 preparatory problem, the shorter transcript’s one algebraic step requires more context. A shorter derivation can therefore be harder to verify from its printed premises.

We then changed only the numerical drawing seed to 1 and 2 and reran all 3 alternate cases with the original 60-second budget. Of 6 new measurements, 6 produced a proof. In 6 successful runs the printed coordinates changed. The numbered deductions and algebra appendix matched the seed-zero transcript verbatim in 6 runs. In 6 runs everything from the initial assumptions through the end of the transcript matched. These repeats ran sequentially on efficiency core 6 with the same aggregate memory limit per case. The choice of problems was conditional on their original alternate proofs. [Six measurements](alternate-seeds.json) · [Reproduction and configuration checks](../../bench/latvia/restricted_seeds.py)

Run `python -m bench.latvia.restricted_deduction` to reproduce the ID-matched transition counts, allowed rule IDs and proof-specific differences. The command verifies both rule files against the frozen configuration manifest.

### Complete scan

Once both jobs finish, run `python -m bench.latvia.finalize ORIGINAL_SCAN MERGE_RETRIES results/latvia-domains/completed`, then `python -m bench.publish`. The packager verifies every expected case, configuration and paired input digest, exports the original and revised inputs, and computes counts from the individual records. Original coverage and selective retries are reported separately. JSONL records preserve the original field order. For a source record, re-encode the decoded object using `json.dumps(row, indent=2, ensure_ascii=False) + "\n"` to verify its recorded SHA-256.

For the completed package, the publisher also joins all 18 original configurations by case. For each rule set and AR setting it reports the common winners, union, gains beyond deduction, gains with an added point in the winning transcript, and cases won only by the combined policy. These ID lists are stored in the compiled research summary. Targeted revised-solver retries are reported separately.

The [execution record](execution/) identifies which cases overlapped on the two performance cores and which ran before the scheduler changed.


## Does a second auxiliary level recover an unproved case?

We selected every contest entry that finished the original circle-rule heuristic search at depth one and had no proof anywhere in the 1,170 original runs or the 190 targeted retries. This gave five entries. On the revised solver, each entry was tested sequentially at maximum depth one and two, with the first configuration alternating by sorted problem ID. The only configuration change was maximum depth. Both arms kept eight branches, up to 20 deduction calls, the same geometry seed, a 60-second post-load search limit and 2,048 MiB of memory. [Selection and ten full measurements](depth-followup.json)

Neither arm proved an entry. The 1988–89 national grade 8 problem 3 finished depth one after nine deduction calls. The other four depth-one runs and all five depth-two runs timed out. Timed-out children return no final search counters, so the records cannot tell whether the second level was reached. Four entries had finished the original depth-one run but hit the time limit in the current control. The two solver revisions and their execution contexts differ. These results leave open whether additional search could prove those cases.

Only the 1988–89 national case met both conditions for a longer retest: depth one completed at 60 seconds and depth two timed out. At 180 seconds the depth-one search again finished unproved after nine deduction calls. Depth two reached the second level and stopped at its separate 20-call cap. This identifies the binding limit for that run. [Paired 180-second records](depth-followup-180.json)

To reproduce from the environment in the [revised manifest](completed/revised-inputs.json), choose a fresh output path. The ten logged measurements here used logical CPU 2 on a shared host.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m bench.latvia.depth_followup /tmp/circle-depth-repeat.json
python -m bench.latvia.depth_followup /tmp/circle-depth-180.json --extend results/latvia-domains/depth-followup.json
```

The [twelve-case cross-engine experiment](python-construction-transfer/) supplied one verified native construction per eligible problem to both historical full-rule Python engines. Neither engine printed a proof. All twelve augmented runs of the repaired Python engine timed out at 60 seconds.

On the four residual seed-zero drawings, [all 497 circumcenters and 1,123 perpendicular feet](yuclid-remaining-families/) also exhausted native deduction when supplied individually. Together with 175 earlier midpoint trials, this covers all 1,795 constructions returned by the three production families on these drawings.

## Replaying the original Python solver on the native solutions

The 42 positive native inputs provide either the frozen root or a known sufficient auxiliary figure. With only the native-used rules enabled, the original Python engine returned two repeatable transcripts. Its full-rule counterpart returned none within 60 seconds. Of 1,921 native intermediate conclusions, 803 were available on the captured historical states. On 37 inputs an unavailable conclusion followed available numbered parents. [Matched original search](native-rule-replay/) · [Rule-by-rule comparison](native-trace-frontier/) · [Direct tests of 37 missing inferences](frontier-rule-check/)

Six standard pipeline runs reached their goals during deduction, then timed out while extracting the proof. Their goal graphs contained 18 self-referencing justifications. Exact algebra with earlier facts restored three complete arguments. There are separate geometric certificates for the remaining three conclusions. A seventh case, selected after two further goal checks, twice timed out during proof extraction. Its two circular perpendiculars are given by the chord and tangent feet. [Matched replays and exact goal certificate](matched-mapper-omissions/) · [Worker stage timings](historical-stage-timing/) · [Circular dependencies](historical-trace-cycles/) · [Restored arguments](historical-trace-restoration/)

The 139 successful historical runs contain 318 printed algebra-step occurrences. Ninety-nine follow from the printed equations, 165 more admit supporting facts from the construction and preceding steps, and 36 have additional geometric witnesses. The remaining 18 occurrences are three claims in two tasks with branch counterexamples. [Checks, coefficients and verdicts](printed-ar-audit/) · [Positive input cross-checks](positive-crosscheck/) · [Exact area and scalar-product certificates](bilinear-certificates/)
