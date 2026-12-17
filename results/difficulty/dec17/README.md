# December 17 difficulty follow-up

The Windows sweep completed 63 of 65 held-out evaluations. Each run trained in BF16 for 10,000 updates with effective batch 64. Each reported checkpoint had the lowest logged validation loss for its run. The two missing evaluations are the Large microbatch pair at seed 32101. The frozen split has 1,983 test rows from 1,241 normalized figures, with zero normalized figure overlap across splits.

The [Windows results](windows-batch.json) use exact matching among four finished candidate ranks, with a generation limit of 64 tokens and key–value caching disabled. The audit checks the data and compressed prediction digests and reconstructs the recorded hit counts. Paired times are ratios within the same slot and training seed. Intervals resample figures while keeping the observed training seeds fixed.

| Reference points | Test rows | Missed by all 63 |
|---|---:|---:|
| One | 1,479 | 49 (3.3%) |
| Two | 389 | 78 (20.1%) |
| Three or more | 115 | 54 (47.0%) |

Medium improved multi-point exact matching over Small by 4.14 percentage points in seven matched seeds (95% interval 1.87 to 6.45 points). The median paired time ratio was 1.36. Large improved over Medium by 1.42 points (−0.34 to 3.32), with a median time ratio of 1.74. Increasing the Large microbatch from four to eight reduced median training time by 22%. Its multi-point quality difference was −1.13 points (−2.90 to 0.76).

Among the 132 persistent multi-point misses, 130 references started with a one-point clause. A saved beam started a finished proposal with that exact clause in 118 of those cases. An exact opening was delivered as a complete candidate accepted by the translator in 101 cases. These are counts across all 63 checkpoints. The translator result leaves proof completion to a separate solver test.

Across the ten matched Medium GELU and SwiGLU pairs, taking two ranks per beam reached 34.17% multi-point exact matching. Interleaving up to eight saved ranks and keeping up to four distinct finished texts reached 36.27%, compared with 29.29% from GELU alone. The absolute gain was 6.98 points (5.51 to 8.44). The delivery limit is four. Both beams still need to be generated.

The four archived Kaggle T4 checkpoint beams, covering Medium and Medium SwiGLU at seeds 2 and 11, matched only one of the 181 references missed by every Windows checkpoint. That recovery was a two-point reference. This comparison reuses the saved predictions and does not change the Windows pairing or its error intervals.

The [opening diversity check](opening-diversity.json) reordered the same saved candidates to deliver one distinct first clause per slot before filling spare slots by rank. On multi-point references, the average number of distinct openings rose from 3.06 to 3.62 across the ten Windows pairs. First-clause matching rose from 81.59% to 82.40%, while complete exact matching fell from 36.27% to 30.75%. The change was −5.52 percentage points (−6.76 to −4.40), with a loss in every matched seed. The two archived Kaggle pairs showed the same trade-off, with exact matching falling from 38.19% to 33.83%. This comparison used the same saved beams and required no extra decoding.

The [IMO score-band audit](imo-position-bands.json) checks the position baseline within bands of opposite-day points. In the 2020–2026 editions, earlier items had higher mean marks in 122 of 123 eligible comparisons. The reversal was 2021 problems 2 and 3 in the band of contestants who scored at most seven points on day two. Problem 3 led there by 10 marks across 435 contestants. The two higher bands favoured problem 2. The audit uses all mathematical topics and retains aggregate counts. [IMO 2021 individual results](https://www.imo-official.org/results/individual/year/2021/)

## Reproduce the audit

Use the frozen `geo-lm/runs/local-dec10-data/genesisgeo-figure-v1` split and the private SS2 coordinator export. Include each `pcN/artifacts/test-d16-*` directory with its run, log, test receipt, and compressed predictions.

```sh
PYTHONPATH="$PWD/geo-lm" .venv-newclid/bin/python -m bench.difficulty_windows_batch \
  /path/to/coordinator-export results/difficulty/dec17/windows-batch.json \
  --kaggle-archive results/difficulty/dec14/kaggle-seed11.zip
```

Run the same arguments with `bench.difficulty_opening_diversity` and output `opening-diversity.json` to compare opening order policies. The `--kaggle-archive` option includes the two archived Kaggle checkpoint pairs. The private experiment archives retain their prediction receipts and the source snapshots identified by the recorded hashes.

The [targeted decoding comparison](beam-comparison.json) reuses the Medium GELU and SwiGLU checkpoints from seed 32203. It holds the 36-figure sample, generation limit, hardware, and checkpoints fixed. CPU beam four reproduced the archived exact-match decisions in all 72 checkpoint–figure combinations. Beam eight took about twice as long and recovered none of 24 persistent misses.

Supplying the first reference clause recovered 11 of the 23 persistent misses eligible for continuation across the two checkpoints. A one-clause case was excluded from the continuation analysis. Running a second decoder from each model's own first translatable opening added eight exact matches for GELU and seven for SwiGLU across the 35 eligible figures. These counts include four and three persistent misses, respectively. Interleaving the two ranked lists into four distinct finished slots increased exact matches from three to nine for GELU and from zero to six for SwiGLU. The second pass took 144 and 192 seconds over the same 36 inputs, respectively.

The [symbolic follow-up](staged-solver.json) compared the ordinary beam and four-slot continuation policy for each model on the 12 of 36 figures whose original declarations could be translated and accepted. It capped each solver run at 18 seconds and 1 GB. All four policies produced the same transcript on one figure without applying an auxiliary construction. The checker could not certify that figure's construction. No policy yielded a verified proof on this subset. The [midpoint control](staged-solver-midpoint-control.json) passed, while a harder previously verified control produced no transcript with a four-second initial deduction slice. Raising that slice to 16 seconds gave a different transcript. The [Thales control replay](staged-solver-thales-control.json) independently verifies that transcript after adding support for the theorem's proportional segments. The conclusion about learned proposals is limited by both input coverage and the search budget.

An [independent coordinate check](staged-solver-certificates.json) fixed the first two free points to a unit segment and preserved each remaining construction and goal. It certified four equal-ratio goals, at rows 4, 15, 22 and 29 of the diagnostic. The other eight inputs used unsupported constructions or goals. These certificates establish the specified relations under the recorded assumptions. The short search run returned no transcript for the four certified goals.

At a [42-second budget](staged-solver-longer.json), each policy produced transcripts for the same four of 12 figures. Every transcript came from the initial figure. Three of the four runs on the harder positive control produced a verified transcript. The other control run returned no transcript. On one diagnostic figure the solver reported reaching its goal in every arm, and extraction stopped before any arm could print a proof. The [post-check](staged-solver-postcheck.json) distinguishes the independently certified goals from transcripts whose individual steps remain unchecked.

## External scanner coverage

The [JGEXDiv v1 comparison](jgexdiv.json) records every one of the 140 published encodings. The ZPD one-goal validator accepted 83 encodings from 81 problems. After a common 15-second search limit, deduction returned 35 transcripts and the sliced one-point policy returned 33. Both arms independently verified the same two proofs. The original drawing agreed in all 60 pairs with recorded coordinates in both arms. Run with Newclid 3.0.1 and Python 3.12.1. [JGEXDiv paper](https://proceedings.mlr.press/v306/genevaux26a.html)

The [verification diagnostic](jgexdiv-replay.json) reproduced ten selected transcripts. Six of eight unchecked cases lacked a supported coordinate certificate. In the other two, the theorem had a coordinate certificate and the printed steps could not be replayed. One case exposed a parser failure on a valid zero-premise identity. The other was the right-angle theorem for a diameter. Its last step cites two isosceles angle relations and a pair of parallel directions. These imply that twice the angle is zero modulo 180 degrees. A collinear placement satisfies those cited directions, so the step also needs to rule out the zero-angle case. The recorded coordinate certificate still proves perpendicularity for the original construction.

After adding checked zero-premise identities, tangents, and bounded-segment collinearity, the [full deduction replay](jgexdiv-full-replay-after.json) reproduced all 35 original transcripts and their original drawings. Seven transcripts verified, up from two. The five additional verifications are direct construction consequences or algebraic identities. A [repeat after the Thales and free-point changes](jgexdiv-full-replay-free-starts.json) verified the same seven transcripts.

The [independent coordinate comparison](jgexdiv-certificates.json) certified ten of the 83 accepted goals with a median wall time of 0.79 seconds among successful cases. Seven of the ten also had a verified transcript. One of the remaining encodings reached the deduction resource limit and one saturated. The tenth had an unverified transcript. These exact certificates support the goal even where the proof route remains unavailable or unchecked.

## Training sample composition

The [600-update CPU pilot](sampling-pilot.json) compares the original training sample with a sample that repeats each multi-point row three times. This raises the multi-point share from 25.2% to 50.3%. Both arms in each seed start from a byte-identical Mini checkpoint, use the same validation split, and see the same number of batches. At 600 updates, no arm matched a multi-point reference among the 72 selected multi-point figures. The one-point counts varied across the two seeds. The longer follow-up uses 1,600 updates per arm and evaluates the entire held-out split.

In the [1,600-update follow-up](sampling-full-test.json), repeating multi-point rows increased the count of multi-point test references with at least one finished multi-point proposal from 27 to 268 across 1,008 checkpoint–row combinations. Complete multi-point matches fell from three to zero, and one-point matches fell from 712 to 429 across 2,958 combinations. The sampling change moved the composition of proposals without improving exact matches for either evaluated seed. This result is limited to Mini, the selected repeat factor, and this training budget.
