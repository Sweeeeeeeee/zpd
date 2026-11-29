# Algebra in the two longer-budget recoveries

The local 60/600-second comparison returned transcripts twice for two original contest inputs. Each pair of successful repeats contains the same transcript bytes. SS2 checked the two distinct proof appendices on its Arm processor using Python 3.12.3 and SymPy 1.14.0. The job ran on one low-priority core using a temporary directory. The timed model measurements continued on their original machine. [Paired trial results](../README.md) · [Remote appendix results and record hashes](ss2-appendices.json)

| Contest input | Distinct printed algebra steps | Follow from cited equations | Additional steps justified by construction or earlier facts | Additional steps justified by an exact source identity |
|---|---:|---:|---:|---:|
| 1998–99 national, grade 12, problem 2 | 6 | 0 | 3 | 3 |
| 2001–02 national, grade 12, problem 4 | 9 | 5 | 4 | 0 |
| Total | 15 | 5 | 7 | 3 |

The remote checker used rational linear span for log-length equations and an integer lattice for directed line angles modulo π. The local contextual audit matched every algebra step number, goal and list of premises in the proof body with its remote appendix record, then added available facts in proof order. The seven contextual justifications depend on their indicated construction or earlier facts. These counts concern algebra steps. They do not validate every rule application or the fidelity of the translation to the contest statement. [Step-level supports](context.json)

## Three claims from the two-circle construction

For steps 4 and 14, take the center of the relevant circle as the origin and the chord midpoint as the real point m. The endpoints have coordinates m ± ih. The vertex P=x+iy lies on the same circle and the named lines must be defined. Two directed line angles agree modulo π when the imaginary part of one phase times the conjugate of the other is zero. For each printed goal that polynomial has the circle equation x²+y²−m²−h² as a factor. Direct polynomial division on SS2 returned zero remainder in both cases for arbitrary real signed h. A point off the circle produces a nonzero residual in each control.

For step 18, put the common chord AB on the vertical axis and take A=(0,a), B=(0,b), M=(w,m), with A and B distinct. Both centers have height (a+b)/2. If their horizontal coordinates are u and v, the difference of the squared half-chord lengths is 2w(u−v). The construction puts M on AB, so w=0 and the chords XY and TZ have equal length. The off-line control gives a nonzero difference. These identities supply additional geometric premises for the three printed inferences. [Exact expressions, source targets and controls](ss2-circle-identities.json)

## Reproduction

From the project root in the research Python environment, run the commands below. The appendix audit requires only SymPy, its dependency mpmath, the portable auditor, and the study summary and four successful records. Machine metadata can differ on another host. The contextual audit uses the original project environment and frozen formalizations.

```sh
python -m bench.latvia.budget_transcript_audit results/latvia-domains/original-budget-pairs
python -m bench.latvia.budget_transcript_context results/latvia-domains/original-budget-pairs/transcript-audit/ss2-appendices.json
python -m bench.latvia.budget_circle_certificates results/latvia-domains/original-budget-pairs/transcript-audit/ss2-appendices.json
```
