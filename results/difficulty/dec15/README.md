# ZPD difficulty follow-up, 15 December 2026

[English paper](../../../zpd_darbs/arhivs/zpd-en.pdf) · [LaTeX source](../../../zpd_darbs/arhivs/zpd-en.tex)

| Question | Finding |
| --- | --- |
| Do two checkpoints cover more references within four proposal slots? | Taking two ranks from each checkpoint gained 24–53 exact matches across ten Windows seed-pairs compared with either individual four-rank beam. [Counts and figure-level intervals](proposal-budget.json) |
| Do those gains carry over to the one-point scanner? | The mixed policy supplied fewer distinct finished one-point proposals accepted by the translator in the same ten pairs. All nine bounded symbolic attempts reached the search timeout. The earlier positive-control proof still verified under its original circle rules and heuristic proposal settings. [Symbolic replay summary](scanner-mix-summary.json) |
| Does microbatch change time at a fixed effective batch? | On one Windows GPU slot, microbatch eight finished 10,000 updates about 2.6 times as fast as microbatch two across three paired seeds. It matched 47 and 24 more references in two seeds and six fewer in the third. The third seed's microbatch-four run took 20.1 minutes and retained all but one hit relative to microbatch two. [Primary evidence](proposal-budget.json) · [Microbatch follow-up](microbatch-842.json) |
| Does changing the training budget affect the architecture gap at the same seed? | SwiGLU led by 51 and 19 hits at 3,000 updates. Standard Medium led by 12 and eight at 10,000 updates. The conditional interval for the change excluded zero at seed 640 and included zero at seed 641. [Matched training-budget outcomes](training-budget.json) |
| Does the human score ordering baseline hold in the next edition? | At the 2026 IMO, the earlier item led in mean marks and at every score threshold in all six within-day comparisons. The mean lead ranged from 1.10 to 4.87 marks. [Reconciled aggregates](imo-order-2026.json) |

The Windows comparisons reuse one frozen set of 1,983 auxiliary-construction references. The symbolic checks use three development cases. The official scores describe a separate cohort. Figure-bootstrap intervals resample complete normalized figures within an observed checkpoint pair. They leave variation across training seeds open.

The private CPU-only Kaggle replay attached the already-hosted seed-11 prediction archive and reproduced the local archive digest and policy counts. The notebook ran without internet access or a GPU. [Kaggle replay counts](kaggle-proposal-budget.json)

## Reproduce

Run the following from the repository root with the project Python environment active. The paper rebuild uses published aggregate inputs and a local LuaLaTeX installation.

```sh
python3 -m bench.imo_order_audit --year 2026 /tmp/imo-order-2026.json
python3 -m kaggle.make_proposal_budget_replay /tmp/proposal-budget-replay.ipynb
make -C zpd_darbs paper-english
```

The generated notebook expects the original private Kaggle seed-11 output as a notebook attachment. Repeating the Windows and symbolic analyses requires the corresponding authorized checkpoint or prediction archive. The tools accept those locations explicitly.

[Proposal-budget protocol](proposal-budget-protocol.md) · [Symbolic replay protocol](scanner-mix-protocol.md) · [Training-budget protocol](matched-training-budget-protocol.md) · [Microbatch protocol](microbatch-followup-protocol.md) · [Human score protocol](imo-position-protocol.md)
