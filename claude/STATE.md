# Project state

Updated: 2026-11-25

Four of 39 top-level milestones remain open (10.3%). The active research roadmap is [docs/tasks.md](../docs/tasks.md). Historical work in the November 16 Codespace is recorded in [the log](LOG.md). The trained small checkpoint and both versions of the Latvian scan are already archived.

## Frozen study

- Training of the 11.2M-parameter small model finished at step 20,000. The selected checkpoint and local replication cover first-point scoring, benchmarks and proof replays. [Training and benchmark evidence](../results/local-cpu/)
- The scan covers 65 accepted contest entries in 18 configurations. One repeated theorem gives 64 distinct formalization texts. The original engine proved 21 contest entries. Targeted reruns after the line-merge repair added one. A subsequent angle counterexample limits the combined result to 21 of the 64 remaining contest IDs. Stock Yuclid later produced transcripts for 30 of the 43 historical nonwins in a different setting. [Scan](../results/latvia-domains/) · [Corpus metadata](../problems/latvia/geometry_translated/metadata/)
- The pending-source packets cover all ten unresolved candidates. The joint pilot review and independent human audit are open. The historical scan intentionally keeps the accepted inputs and original decision record. [Review packets](../problems/latvia/geometry_translated/pending-source-review.md)
- The [Latvian manuscript](../zpd_darbs/preliminary/template_preliminary.tex) and [presentation](../zpd_darbs/prezentacija/) use the local LaTeX build. The identified local submission build embeds genuine Times New Roman and contains the confirmed title-page details. The anonymous public paper uses TeX Gyre Termes.
- The score study joins 12 domestic selection participants to two tasks and 15 homework participants to eight tasks, with a separate international delegation comparison. The local JGEX extension has 107 of 180 controls. A six-hour private T4 benchmark was accepted for Geo-LM mid and SmolLM2-135M. The [Kaggle recovery instructions](../kaggle/README.md) use the private local job receipt. The full model grid and attribution of every failed deduction remain incomplete. Local analysis distinguishes actual proofs and recorded termination reasons from hypotheses about why a theorem resists a solver. [Failure audit](../results/latvia-domains/failure-audit/) · [Score coverage](../results/latvia-audit/official-scores/)

## Reproduction

Use the [setup and historical replay instructions](../docs/README.md#reproduce-the-latvian-domain-scan). Old environments copied from a Codespace can contain dangling interpreter symlinks; a separate environment path can be supplied to setup. Numerical results depend on the engine revision, seed, budget and host load. Never append a revised measurement to a frozen result file. New follow-up runners save each completed measurement with its inputs so interrupted runs can resume.

The local repository health script also works outside Codespaces. Prior training jobs in its log include historical interruptions. Its current process and Git checks can be rerun with `bash claude/check.sh`.
