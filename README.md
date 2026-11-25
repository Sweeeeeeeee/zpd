# Olympiad Geometry Scanner

Which geometry problems can a deduction engine prove with the points already in the diagram? When it stalls, this project tests whether a heuristic or a small transformer can supply a useful auxiliary point. The solver records the construction, proof outcome, search depth and resource use for each problem.

**[View the live results](https://zpd.aniwe.me/)**, open the [self-contained HTML](docs/results/index.html) locally, or read the [Latvian research paper (PDF)](zpd_darbs/preliminary/template_preliminary.pdf). The [eight-slide Latvian presentation](zpd_darbs/prezentacija/prezentacija.pdf) includes a worked olympiad proof and [rehearsal notes](zpd_darbs/prezentacija/README.md). The [local replication](results/local-cpu/README.md) links predictions, per-problem proofs and scoring definitions.

## Findings

In the archived JGEX benchmark, DD-AR solved 205 of 231 problems. Across independent searches with heuristics and two trained models, 217 distinct problems had proofs. Those searches allowed up to two auxiliary levels. The restricted-domain experiment allows one proposal per branch. A proposal can define multiple points. Each successful search-added construction in the frozen Latvian scan defined a single point.

At step 6,300, the 11.2M-parameter Geo-LM small model matched the first auxiliary point in 137 of 200 cases within four proposals, compared with 129 for mid. It recovered six JGEX and one IMO proof on baseline failures. All seven constructions replayed with deduction alone. Earlier configurations had already proved those seven problems.

The completed 20,000-step run selected step 20,000 by validation loss. It matched 113 of 200 first proposals and 143 within four proposals. On baseline failures it proved 6/26 JGEX and 0/14 IMO problems. Across the separate 101-problem auxiliary set, heuristics, mini_long and mid together proved 11 distinct problems.

On a [four-problem JGEX follow-up](results/compare-light/), all three domain-specific Python baselines and four light proposer policies returned no proof within budget. Of the 60 measurements, 51 timed out.

The [within-edition IMO comparison](results/local-cpu/imo/score-comparison.md) covers 12 official problems in six cohorts. In the three editions where deduction proved just one, contestants scored higher on the problem it proved. In the other three pairs, both solver outcomes matched.

The completed Latvian scan covered 65 contest entries in 18 configurations (1,170 runs). Two editions repeat the same problem and have identical formalizations, leaving 64 distinct formalization texts. The original solver proved 21 distinct problems. The 190 targeted reruns recovered one additional problem, giving 22 across both solver versions. With algebraic reasoning disabled, all nine original configurations proved zero. Under the circle rules, deduction proved 10 problems, heuristics proved 11, and the model with heuristics proved 12. A heuristic circumcenter and a model-proposed midpoint accounted for the two gains. Both proofs replayed with the selected point supplied to deduction. [Complete results](https://zpd.aniwe.me/#complete-search-overlap) · [Replay evidence](results/latvia-domains/circle-replays.json)

For the Latvian corpus, automatic checks accepted 57 of 80 candidates. Recorded Claude decisions accepted eight more and rejected five. Ten translations await decisions. [Six official sources were compared with their translations](problems/latvia/geometry_translated/REVIEW.md#findings-for-the-six-selected-translations). All 3,940 figures constructed on fresh seeds satisfied their encoded goals, and 220 attempts failed during construction. An [angle audit](results/latvia-audit/acute-drawings/) found that 20 of 372 built figures from six problems violated the original requirement for an acute triangle. [Drawing records and student score comparisons](results/latvia-audit/)

The [proof catalog](results/latvia-domains/domain-proofs/) covers all original configurations. It includes a Baltic Way selection problem that the circle rules proved in 16 steps while both broader rule sets reached their time limit. The [failure audit](results/latvia-domains/failure-audit/) traces every recorded termination. The [pilot study](results/latvia-domains/pilot/) measures how often proposed constructions could be drawn. [Official scores](results/latvia-audit/official-scores/) are available for three accepted Latvian entries in three different cohorts.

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
