# Earlier context for printed algebraic steps

The original audit checked 48 algebraic reasoning (AR) steps in 20 full-rule deduction transcripts. Fourteen followed from their printed equations. Ten more followed after adding directly stated construction equations. This follow-up examines the other 24 and looks for exact implications using earlier entries in each transcript. [Original audit](../README.md#how-much-of-each-transcript-can-be-checked)

| Step type | Reconstructed with earlier equations | Reconstructed after an elementary geometry expansion | Still needs context | Total examined |
|---|---:|---:|---:|---:|
| Directed line angles | 3 | 2 | 18 | 23 |
| Positive length ratios | 1 | 0 | 0 | 1 |
| **Total** | **4** | **2** | **18** | **24** |

These are local reconstructions conditional on the earlier numbered conclusions and starting assumptions they use. Four of the six selected reconstructions ultimately depend on one or more earlier AR steps that still lack a local derivation. The checker records those dependencies and the numerical premise IDs in each dependency chain. It uses no drawing coordinates as algebraic premises. [Step records and certificates](results.json)

| Contest entry | Target step | Earlier AR steps still needed by the selected certificate |
|---|---:|---|
| National 2015–16, grade 9, problem 2 | 8 | 2 |
| Open 2001–02, grade 10, problem 4 | 19 | 4, 15 |
| Open 2002–03, grade 7, problem 4 | 5 | None recorded |
| Regional 2015–16, grade 11, problem 3 | 6 | None recorded |
| Preparatory 1999–2000, grade 10, problem 4 | 11 | 5 |
| Preparatory 1999–2000, grade 10, problem 4 | 14 | 5 |

For example, at step 6 of the regional proof, assumption C0 makes A, B, E and F cyclic. The chord AB gives equal directed angles at E and F modulo π. Step 4 gives the angle at F in terms of the lines CE and DE. Step 5 identifies the directions of AE and CE, and step 2 identifies those of DE and BE. Subtracting the equation from C0 and adding the other three yields the printed angle equality. The certificate only needs these four equations. [Original transcripts](../../full-deduction.jsonl) · [Regional formalization and scope notes](../../../../problems/latvia/geometry_translated/regional/2015-16_66/grade11/p3.txt)

## Method and reproduction

For each target, the first pass adds equations from explicit assumptions, the archived construction and earlier numbered conclusions. The second pass also expands stated collinearity into equal line directions and stated concyclicity into equal directed angles subtending the same chord. Each expansion uses the directions of nonzero lines between distinct points. No unprinted earlier conclusion is supplied. For a successful implication the generator removes dispensable equations, preferring the originally cited and directly printed ones. It records the equation actually used, its source, and its coefficient. [Construction equations](../construction-equations.json)

For angles, the equation coefficients and proof multipliers are integers, with constants in units of π. Integer row-lattice membership preserves all branches modulo π. A Smith decomposition gives explicit integer multipliers, and the recorded period coefficient is the difference between the combined right-hand side and the goal in units of π. For positive length ratios, the variables are log lengths and rational Gaussian elimination gives the proof multipliers. The witness checker adds the equations independently with exact arithmetic. [Historical equation checker](../../../../bench/latvia/ar_audit.py) · [Context follow-up and witness checker](../../../../bench/latvia/context_followup.py)

From the repository root, with the project Python environment active and SymPy 1.14 installed:

```sh
python -m bench.latvia.context_followup results/latvia-domains/paired-ar/context-followup/results.json --check
```
