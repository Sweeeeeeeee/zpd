# Algebra in every positive historical run

The frozen scan returned 136 positive measurements. The targeted line-merge retries added three. The 139 records contain 27 distinct transcript texts and 318 occurrences of an algebraic-reasoning step. Strategies often printed the same solution to the same problem. A percentage over these occurrences therefore describes what the solver printed across runs. [Source records](../completed/) · [Verdict for every occurrence](verdicts.json)

| Evidence for the printed conclusion | Occurrences |
|---|---:|
| The equations cited on the line suffice | 99 |
| Construction equations or earlier printed facts supply the missing equations | 165 |
| A separate exact identity from the geometry of the construction supplies the conclusion | 36 |
| An alternative permitted drawing is an exact counterexample | 18 |
| **Total** | **318** |

The last 18 occurrences repeat three different assertions on two contest IDs. For the Open Olympiad 2001–02 grade 10 problem 4, the formalization also permits a 120° ordinary angle and both final collinearities can fail. For the school olympiad 2001–02 grade 8 problem 2, an intermediate angle assertion can fail on another equilateral orientation. Its final conclusions have independent geometric support. These examples explain why the historical count of 22 positive IDs and the sensitivity count of 21 among the other 64 answer different questions. [Counterexamples and source constructions](../paired-ar/context-followup/construction-audit/)

## How to check a row

Positive segment lengths are encoded by their logarithms. Line directions use congruences modulo π. The ratio check uses rational linear combinations. The angle check uses integer coefficients and a whole-period column. Each positive linear combination can be checked by adding its coefficient vectors. Where a rational solution required division, we tested integer-lattice membership and recovered integer multipliers using Smith decomposition. Source and earlier-fact expansions retain their origins. An implication conditional on earlier statements still depends on those statements. The audit covers the steps identified in the transcript as algebraic reasoning. [Displayed premises](historical.json) · [Expanded premises and witnesses](context.json) · [Geometric identities](verdicts.json)

In the separate native diagnostic on 42 historical nonwins with a known winning native input, 550 of 638 native algebra steps followed from the cited equations. The other 88 required an angle branch beyond what integer combinations of the displayed equations established. These 88 lack the exact counterexamples found for the three distinct historical statements. [Native records and step checks](native.json)

From the repository root, run the three modules in order in the project environment.

```sh
python -m bench.latvia.printed_ar_audit
python -m bench.latvia.printed_ar_context
python -m bench.latvia.ar_case_verdicts
```

A second check used the earlier appendix verifier for every displayed equation it could parse. It agreed on all 318 historical occurrences, 547 of the native occurrences and nine of the reconstructed Python occurrences. The remaining 91 native and two reconstructed occurrences used notation outside that older verifier. [Independent appendix equations and integer-lattice test](../../../bench/latvia/ar_audit.py)
