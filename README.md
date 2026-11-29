# Olympiad Geometry Scanner

Which geometry problems can a deduction engine prove with the points already in the diagram? When it stalls, this project tests whether a heuristic or a small transformer can supply a useful auxiliary point. The solver records the construction, proof outcome, search depth and resource use for each problem.

**[View the live results](https://zpd.aniwe.me/)**, open the [self-contained HTML](docs/results/index.html) locally, or read the [Latvian research paper (PDF)](zpd_darbs/preliminary/template_preliminary.pdf). The [eight-slide Latvian presentation](zpd_darbs/prezentacija/prezentacija.pdf) includes a worked olympiad proof and [rehearsal notes](zpd_darbs/prezentacija/README.md). The [local replication](results/local-cpu/README.md) links predictions, per-problem proofs and scoring definitions.

## Findings

In the archived JGEX benchmark, DD-AR solved 205 of 231 problems. Across independent searches with heuristics and two trained models, 217 distinct problems had proofs. Those searches allowed up to two auxiliary levels. The restricted-domain experiment allows one proposal per branch. A proposal can define multiple points. Each successful search-added construction in the frozen Latvian scan defined a single point.

At step 6,300, the 11.2M-parameter Geo-LM small model matched the first auxiliary point in 137 of 200 cases within four proposals, compared with 129 for mid. It recovered six JGEX and one IMO proof on baseline failures. All seven constructions replayed with deduction alone. Earlier configurations had already proved those seven problems.

The completed 20,000-step run selected step 20,000 by validation loss. It matched 113 of 200 first proposals and 143 within four proposals. On baseline failures it proved 6/26 JGEX and 0/14 IMO problems. Across the separate 101-problem auxiliary set, heuristics, mini_long and mid together proved 11 distinct problems.

On a [four-problem JGEX follow-up](results/compare-light/), all three domain-specific Python baselines and four light proposer policies returned no proof within budget. Of the 60 measurements, 51 timed out. In the 60-problem extension, all 180 deduction controls finished. Full, circle and no-similarity rules yielded transcripts on 6, 8 and 4 problems respectively. Those 18 runs cover 10 distinct problems. Across all domains 104 controls timed out and 58 exhausted deduction. Four proposer policies ran on all 162 failures. Of 648 attempts, Geo-LM mini recovered one proof by adding the midpoint of AB, bringing the combined coverage to 11 of 60 problems. There were 606 timeouts without final tool counters. All 72 runs of the same four policies on deduction winners proved the goal again at depth zero, completing all 900 combinations. [Extended benchmark](results/compare-full/)

On four held-out first-construction examples, GenesisGeo placed the reference among its four proposals once. SmolLM2-360M and Qwen3-0.6B each completed all four without a match. Qwen2.5-1.5B reached the per-example time limit and AlphaGeometry 1 reached the memory limit before completing a row. In a separate JGEX proof search, GenesisGeo proposed three usable points. The solver tried each and the case remained unproved. [External model trials and resource limits](results/compare-external/nov29/)

The six external models then ran on four matched JGEX problems across three domains, with 12 local deduction controls and 72 model runs. None produced a proof. On Kaggle's Tesla T4, the same four cases were tested with four of the models. All 12 corresponding controls agreed with the local stopping reasons. All 48 hosted model runs reached host process-tree memory limits during loading. [Local measurements and paired outcomes](results/compare-external/jgex-four/) · [Verified hosted archive](results/compare-cloud/nov29-t4/)

The [within-edition IMO comparison](results/local-cpu/imo/score-comparison.md) covers 12 official problems in six cohorts. In the three editions where deduction proved just one, contestants scored higher on the problem it proved. In the other three pairs, both solver outcomes matched. Among Latvia’s six-person delegation in each of the three editions where the solver distinguished the items, 15 contestant–edition comparisons favored the proved item and three tied. [Latvian delegation results](results/local-cpu/imo/latvian-delegation/)

The completed Latvian scan covered 65 contest entries in 18 configurations (1,170 runs). Two editions repeat the same problem and have identical formalizations, leaving 64 distinct formalization texts. The original solver returned proof transcripts for 21 entries. The 190 targeted reruns added one entry, giving 22 across both solver versions. With algebraic reasoning disabled, all nine original configurations proved zero. Under the circle rules, deduction proved 10 problems, heuristics proved 11, and the model with heuristics proved 12. A heuristic circumcenter and a model-proposed midpoint accounted for the two gains. Both proofs replayed with the selected point supplied to deduction. [Complete results](https://zpd.aniwe.me/#complete-search-overlap) · [Replay evidence](results/latvia-domains/circle-replays.json)

One of those 22 entries admits an exact counterexample. Its translation encodes a directed line angle of 60°, which also permits a 120° angle between the designated rays. On that branch both encoded goals fail. Excluding this entry gives **20/64 original and 21/64 original-plus-retry solver successes**, counted by contest ID. The printed 60° olympiad problem has a geometric proof. [Exact counterexample and proposed repair](results/latvia-domains/paired-ar/context-followup/construction-audit/)

Stock Yuclid then returned depth-zero proof transcripts for **30 of the 43 previously unsuccessful contest entries** and exhausted deduction on the other 13. The 30 entries represent 29 distinct texts. This run changed both the engine and its rules and allowed eight seconds per entry. [Records and proof replays](results/latvia-domains/yuclid-followup/) · [Two proofs checked against their source conditions](results/latvia-domains/yuclid-followup/proof-audit.md)

In a new comparison on all 13 saturations, four-branch search found three different useful points. Geo-LM mid found two midpoints, and the heuristic found a perpendicular foot. For all three, deduction alone saturated on a fresh source-compatible drawing and the automatic policy rediscovered the same point. Expanding search to a second level on the remaining ten produced no additional transcript. [Constructions and matched replays](results/latvia-domains/yuclid-proposers/)

Two of the 13 saturations were then tested with one construction suggested by their geometric solutions. Supplying the midpoint of AC in the 1988–89 national problem and completing a parallelogram in Baltic Way selection problem 9 each gave Yuclid a proof of the unchanged goal. The controls on the original inputs saturated again. [Midpoint experiment](results/latvia-domains/yuclid-saturation-control/) · [Parallelogram experiment](results/latvia-domains/yuclid-saturation-control/bw2022/)

An exhaustive check tried 603 distinct single midpoints offered on those same 13 roots. Sixteen constructions yielded proofs on seven cases, and every winning transcript reproduced exactly. Only one of the seven had a winning midpoint among its first four offers. All 16 also worked on a second, source-compatible drawing of each problem. The exhaustive test used a separate 8-second budget per candidate. [Case results, winning ranks and replays](results/latvia-domains/yuclid-midpoint-sweep/)

Intersections from the published solutions recovered three other problems. In the 2023 IMO selection, supplying either point alone failed, while supplying both recovered the concyclicity proof. In all, 12 of the 13 native saturations have a transcript under a recorded intervention. For the remaining pentagon, a checked signed-area identity derives the goal directly from four given incidences. [Matched intersection tests](results/latvia-domains/yuclid-source-intersections/) · [Pentagon proof](results/latvia-domains/yuclid-source-intersections/pentagon/)

On the four problems selected after the midpoint, circumcenter and three-midpoint studies, all 1,795 ordinary single-point heuristic candidates exhausted native deduction. Source-guided intersections nevertheless recovered three of them. In a separate test, supplying one native winning construction on each of the twelve recovered cases yielded no Python proof on either historical solver at 60 seconds. [Complete heuristic families](results/latvia-domains/yuclid-remaining-families/) · [48 cross-engine measurements](results/latvia-domains/python-construction-transfer/)

A third selected problem needed all three midpoints from the published construction under the tested settings. The solver saturated on the empty set and all six one- and two-midpoint subsets. Only the three-midpoint input produced a proof. [Eight matched runs](results/latvia-domains/yuclid-saturation-control/open2009/)

The Python solver also discarded the literal fraction in its midpoint-ratio rule. Repairing the mapper restored three half-segment ratios in a 2017–18 contest problem. A subsequent diagnostic isolated another obstacle: the SAS rule failed to match an equivalent ratio. Indexing the alternative form reached the goal on three compact-rule drawings and one full-rule drawing. Restoring two missing geometric justifications separately produced a 25-step transcript. [Matched SAS study](results/latvia-domains/sas-ratio-matching/) [Matched rule experiment](results/latvia-domains/python-proof-requirements/) · [Cross-engine midpoint results](results/latvia-domains/python-midpoint-control/)

For the Latvian corpus, automatic checks accepted 57 of 80 candidates. Recorded Claude decisions accepted eight more and rejected five. Ten translations await decisions. [Six official sources were compared with their translations](problems/latvia/geometry_translated/REVIEW.md#findings-for-the-six-selected-translations). All 3,940 figures constructed on fresh seeds satisfied their encoded goals, and 220 attempts failed during construction. An [angle audit](results/latvia-audit/acute-drawings/) found that 20 of 372 built figures from six problems violated the original requirement for an acute triangle. [Drawing records and student score comparisons](results/latvia-audit/)

The [proof catalog](results/latvia-domains/domain-proofs/) covers all original configurations. It includes a Baltic Way selection problem that the circle rules proved in 16 steps while both broader rule sets reached their time limit. The [failure audit](results/latvia-domains/failure-audit/) traces every recorded termination. All 43 entries without a transcript built at the scan seed. Independent exact-coordinate checks establish the encoded goals for 22 of these 43, and the remaining entries have case-specific geometric analyses. [Coordinate and source audit](results/latvia-domains/exact-coordinates/) · [Drawing retries](results/latvia-domains/followup_drawing_seeds/) The [pilot study](results/latvia-domains/pilot/) measures how often proposed constructions could be drawn. [Official scores](results/latvia-audit/official-scores/) are available for three accepted Latvian entries in three different cohorts. In two [domestic matched extensions](results/latvia-audit/official-scores/), 12 Latvian selection participants had scores on both geometry problems and 15 homework participants had scores on all eight tasks. Every primary full-rule run in those extensions timed out.

## Run locally

On a fresh Debian or Ubuntu machine with Python 3.11–3.13:

```sh
bash setup.sh --no-tex
.venv-newclid/bin/python -m pytest -q
.venv-newclid/bin/python -m bench show problems/examples/varignon
```

To verify the frozen Latvian scan inputs or replay its original and repaired solver versions, follow the [scan reproduction instructions](docs/README.md#reproduce-the-latvian-domain-scan). The [research roadmap](docs/tasks.md) records outstanding work.

To regenerate the HTML from saved runs, execute `python -m bench.publish` in the project environment. To build the paper, see [the LaTeX instructions](zpd_darbs/README.md). Serve the published HTML from any static web server.

| Directory | Contents |
|---|---|
| [ddar](ddar/) and [pipeline](pipeline/) | Deduction rules, auxiliary-point tools, search and budgets |
| [geo-lm](geo-lm/) and [models](models/registry.json) | Trained geometry models and external weight references |
| [bench](bench/) and [results](results/) | Runners, raw records and publication code |
| [problems/latvia](problems/latvia/) | Source problems, translations and review status |
| [docs](docs/README.md) | Methods, installation, CLI usage and [training](docs/training_setup.md) |
