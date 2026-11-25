# Prospective guarded-ray solver replay

On 25 November 2026, we ran the frozen and guarded formalizations of the 2001–02 Open Olympiad grade 10 problem 4 sequentially with the current solver on CPU 9. Both used full-rule deduction with algebraic reasoning, no proposer, the same 60-second search limit after loading, a 2,048 MiB memory limit, process niceness 15 and one numerical thread. The guarded formalization adds two marker vertices to constrain the ordinary angle MBN to 60°. These markers change the drawing produced by a seed and the points available to deduction. [Frozen formalization](../../../../../../problems/latvia/geometry_translated/open/2001-02_29/grade10/p4.txt) · [Guarded formalization](guarded-formalization.txt)

| Drawing seed | Input | First goal-blind draw | Search outcome | Wall time, including load |
|---|---|---|---|---:|
| 0 | Frozen text | Ordinary 60°, both goals true | [Time limit](seed-0/frozen_text-result.json) | 61.415 s |
| 0 | Guarded rays | Ordinary 60°, both goals true | [Time limit](seed-0/guarded_rays-result.json) | 61.691 s |
| 29 | Frozen text | Ordinary 120°, both goals false | [Time limit](seed-29/frozen_text-result.json) | 61.832 s |
| 29 | Guarded rays | Ordinary 60°, both goals true | [Time limit](seed-29/guarded_rays-result.json) | 61.579 s |

For seed 29, a separate goals-visible replay of the frozen figure builder produced an ordinary 60° drawing with both goals true. That drawing is distinct from the goal-blind first attempt. This redraw explains how the standard builder can admit a later successful drawing even when the first drawing supplies a counterexample. [Seed-29 frozen first draw](seed-29/frozen_text-preflight.json) · [Seed-29 frozen redraw with goals visible](seed-29/frozen_text-conditioned-drawing.json) · [Seed-29 guarded first draw](seed-29/guarded_rays-preflight.json)

The original archived seed-0 frozen-text run reported a proof in 51.802 seconds wall time, with 0.747 seconds loading and 51.77 CPU seconds. Its current seed-0 counterpart reached the limit after 61.415 seconds wall time, with 1.353 seconds loading and 60.88 CPU seconds. The seed-0 full-deduction configuration and recorded package versions match the archive. The implementation of the engine changed and the current solver adds the incidence module. The original result retains its historical execution context, and the prospective pair supplies no estimate of a causal timing effect from guarding the rays. [Original run archive](../../../../completed/full-deduction.jsonl) · [Original input fingerprints](../../../../completed/original-inputs.json) · [Prospective seed-0 inputs](seed-0/inputs.json)

Each seed directory records the exact input strings, configuration, rule and software hashes, goal-blind first drawings and complete engine outcomes. Reproduce one pair from the repository root into a new output directory with the project environment active. Use the same CPU and niceness to reproduce the scheduling context.

```sh
env PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  nice -n 15 taskset -c 9 \
  python results/latvia-domains/paired-ar/context-followup/construction-audit/guarded-ray/replay.py /tmp/zpd-guarded-ray-seed0
```

Append `--seed 29` and choose a different output directory to run the second pair. Timeout outcomes depend on execution conditions.
