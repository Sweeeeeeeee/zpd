# Scanning a new geometry problem

The local website sends a pasted JGEX construction to the project's Newclid DD-AR pipeline. Choose deduction alone or a search that may add one auxiliary point. Both policies use the selected rule domain and algebra setting. The page shows the input, goal, stopping reason, run time and proof evidence.

## Run the scanner

From the repository root with the Newclid Python environment active on Linux, run:

```sh
python -m bench.scanner_server
```

Open `http://127.0.0.1:8765/#scanner` and choose **DD-AR search**. The server binds to loopback and accepts one solver request at a time. The static HTML also works on its own for midpoint checks, counterexample drawings and recorded runs. [Environment setup](../../docs/README.md) · [Self-contained page](../../docs/results/index.html)

For example, select **Circle rules**, turn algebraic reasoning off, and submit:

```text
ivy oak elm = triangle ivy oak elm;
hub = circle hub ivy oak elm
? cong hub ivy hub elm
```

The goal asks whether two radii are equal. DD-AR cites its circumcenter rule r72. The step checker verifies that the cited center and both radii come from the input. The coordinate checker also verifies that their squared lengths agree for arbitrary noncollinear triangle vertices.

## What the labels mean

| Output | Evidence |
|---|---|
| Solved | The current live implementation requires an independent proof of the original goal and successful replay of the numbered DD-AR steps from the stated assumptions. The rule replay currently recognizes r51 (midpoint lengths) and r72 (circumradii) on original figures. |
| Easy under selected limits | A solved transcript uses allowed rules and stays within the selected auxiliary-point limit, number of deduction calls, and measured time, CPU and memory budgets. This is a scanner setting. Student difficulty requires a separate study. |
| Transcript returned | Newclid produced a derivation. The page reports separately whether an exact proof establishes its conclusion. Algebraic transcripts or paths with auxiliary points can remain unchecked. |
| Goal reached, proof unavailable | A checkpoint written after deduction records the goal and its construction path. Extraction stopped before a transcript was available. |
| Counterexample | The offline checker displays exact coordinates satisfying the supported construction where the stated goal fails. |

The live budgets are 15 seconds of loading, 15 seconds of search, 25 CPU seconds and 1,024 MiB for the solver process tree. Deduction gets one call. The one-point policy gets up to four proposals and five calls including the original figure. The independent symbolic calculation gets up to six additional seconds. The coordinate checker accepts a starting segment, triangle or quadrilateral, followed by up to nine free points, midpoints, circumcenters, perpendicular feet or orthocenters. Its supported goals are collinearity, parallelism, perpendicularity, equal lengths and midpoints. A separate exact perpendicular-bisector identity applies when the input gives a midpoint and a chain of equal radii. All certificates state their nondegeneracy assumptions.

For transcripts with saved coordinates, use **Explore the transcript** to start with the original figure, reveal a proposed point, and inspect the premises, rule and conclusion of each printed step. The highlight follows the point names in the transcript. A displayed step retains its original verification status.

## Observed runs on 2 December 2026

Chrome submitted four fresh constructions through the page to the running local service. All four differed from the 65 archived inputs after normalizing whitespace and point names in declaration order. One returned a fully replayed proof under circle rules with algebra off. Two returned transcripts whose goals passed independent coordinate verification. Newclid could not build a drawing satisfying the last construction and its proposed right-angle goal. The failure of the construction run by itself is insufficient to refute a claim. [Browser responses, transcripts, coordinates and measured times](browser-runs.json)

On the 2002–03 Latvian Open Olympiad grade 7 problem 4, deduction alone saturated after 3.291 seconds under the circle rules. With the identical input and budget, the one-point search proposed the circumcenter of BCE and returned a transcript in 4.706 seconds. Both times include tool loading. The source construction makes E equidistant from B and C, so the line from E through the midpoint of BC is perpendicular to BC. The independent proof applies in both arms. [Paired records](paired-auxiliary.json)

On the 2015–16 school grade 7 problem 2, the solver reached the goal on the original figure, then timed out during extraction. The local checkpoint preserved that distinction. [Observed extraction stop](extraction-stop.json)

In the offline checker, select **Equal sides on one drawing**. Both diagrams satisfy the same triangle declaration. With A = (0, 0), B = (4, 0) and C = (0, 4), the squared-length difference AB² − AC² is zero. With C = (5, 3) it is −18. The two exact computations explain why a single satisfying diagram cannot establish the universal claim.
