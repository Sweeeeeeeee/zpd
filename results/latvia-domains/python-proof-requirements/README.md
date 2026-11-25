# Which facts were missing from one Python deduction?

The archived Python solver exhausted full-rule and circle-rule deduction with algebraic reasoning on national 2017–18 grade 11 problem 2. The archived elapsed times were 25.566 seconds and 3.371 seconds including load. In the stock Yuclid follow-up, the proof used 9 numbered rule labels and algebraic reasoning. We used that existing transcript to select intermediate facts and a compact Python rule subset, without running the native solver for this analysis. [Original and frozen cases](../completed/) · [Archived diagnostic proof](../yuclid-followup/records/latvia/national/2017-18_68/grade11/p2.json) · [Frozen formalization](../../../problems/latvia/geometry_translated/national/2017-18_68/grade11/p2.txt)

## Rule labels across the 30 diagnostic proofs

All 30 archived Yuclid proofs used algebraic reasoning. Their 24 distinct numbered rule labels all appear in the archived Python full domain. Six of the proofs use only numbered labels enabled by the circles domain, and six use only numbered labels enabled by the domain without similarity. In each restricted comparison, the remaining 24 have at least one missing label. Matching labels establish which declarations appear in a domain. They leave the implementations and theorem-matching behavior open for inspection. [Per-proof joined records and hashes](rule-labels.json)

## Controlled Python comparison

These trials use the same frozen construction, numerical seed 0, Python hash seed 0 and one thread. Within each domain the only planned change was a single additional symbolic assumption over existing points. The initial trials used logical CPU 9 with recorded niceness 10 for the circles control and altitude trial and 6 for the other runs. The repeated compact control and similarity trial used CPU 10 with niceness 10 and 6, respectively. Timing comparisons are descriptive under these scheduling differences. The direct diagnostic uses a 60-second alarm around deduction so it can inspect the terminal state. The original pipeline has its own loading and resource watchdog. An initial full-domain attempt on CPU 9 reached its alarm and provided no terminal fact list.

| Python rules | Additional true fact | Outcome |
|---|---|---|
| Archived circles | None | [Deduction exhausted](circles-control.json) |
| Archived circles | $AH/BC=HO/CE$ | [Deduction exhausted](circles-ratio.json) |
| Nine numbered labels from the archived proof plus AR | None | [Deduction exhausted](trace-labels-control.json) |
| Same nine labels plus AR | $AH/BC=HO/CE$ | [Deduction exhausted](trace-labels-ratio.json) |
| Same nine labels plus AR | $AH\perp BC$ | [Deduction exhausted](trace-labels-altitude.json) |
| Same nine labels plus AR | Direct similarity $\triangle AHO\sim\triangle BCE$ | [Proof written](trace-labels-similarity.json) |

The extra ratio was present in each ratio trial, but neither closure stored the corresponding angle relation or the similarity. Supplying the altitude to the nine-rule solver exposed the required angle and the preliminary ratio $AH/BH=EH/CE$. The later ratio $AH/BC=HO/CE$ remained absent. Supplying the similarity let the same solver write a four-step transcript, including rule r52 and algebraic reasoning. A repeated pair on CPU 10 again exhausted the control and proved the goal with the similarity supplied. These are sufficiency experiments for the stated rule subset and input. [CPU 10 control and terminal checks](trace-labels-terminal-details.json) · [CPU 10 proof and terminal checks](trace-labels-similarity-replay.json)

The supplied facts follow exactly from the construction. Normalize $H=(0,0)$, $B=(-1,0)$, $C=(1,0)$ and $A=(0,t)$ for $t>0$. The foot $E$ has coordinates $(x,y)=(t^2,t)/(1+t^2)$, and $O=E/2$. We have $CE=1/\sqrt{1+t^2}$ and $HO=t/(2\sqrt{1+t^2})$, so $AH/BC=HO/CE=t/2$. The inner angles AHO and BCE have tangent magnitude $t$ and are acute. The triangles have the same orientation, giving the stated similarity by SAS. The goal itself also follows directly from

$$
AO\mathbin{\cdot}BE=(x+x^2+y^2)/2-ty=0,
$$

since $x^2+y^2=x$ and $ty=x$.

## The midpoint ratio was blocked before arithmetic

The archived successful route starts with rule r51, which turns a midpoint into a half-segment ratio. The unpatched nine-rule Python control stored none of $BC/BH=2$, $BC/CH=2$ or $EH/HO=2$, and its on-demand checks also returned false for all three. The check distinguishes stored predicates from the proof-state deduction lookup. All three predicates were numerically true. [Terminal fact records](trace-labels-terminal-details.json)

A minimal segment-and-midpoint fixture isolates a source-level reason. The generic mapper yields two valid substitutions for the point variables $M,A,B$ of r51. The project's degeneracy filter tries to look up the literal token `1/2` in each mapping when validating the conclusion and suppresses the resulting missing-key error. Both mappings are discarded. This demonstrates a concrete block on the archived proof route. The full-domain watchdog observation remains censored. [Unpatched mapper fixture](midpoint-mapping-probe.json) · [Pinned Newclid r51 definition](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/all_rules.py#L574) · [Python diagnostic](../../../bench/latvia/python_proof_requirements.py)

The prospective matcher correction retains both valid substitutions. On CPU 10 with the same nine-rule setting, r51 then fired four times and the solver stored all three previously missing half-segment ratios. It also stored the altitude, the included angle and $AH/BC=HO/CE$. The corrected control and corrected ratio trial, both at recorded niceness 6, finished without the goal or the corresponding triangle similarity on demand. This repairs the midpoint-ratio failure and leaves a later gap in the proof route. [Corrected mapper fixture](corrected-midpoint-mapping-probe.json) · [Corrected control](corrected-trace-labels-control.json) · [Corrected ratio trial](corrected-trace-labels-ratio.json)

Newclid canonicalizes the alternative r62 ratio spelling $HA/HO=CB/CE$ to the same stored equality as $AH/BC=HO/CE$. The recorded alternate spelling therefore repeats the same intervention. It also finished without a proof, on CPU 10 with recorded niceness −4. [Canonical alias replay](corrected-trace-labels-sas-ratio.json)

## Reproduce

Run from the repository root in the solver environment. The diagnostic records the current engine fingerprint, so comparison after a source change yields a new prospective run.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
taskset -c 10 nice -n 10 python -m bench.latvia.python_proof_requirements /tmp/zpd-rule-labels.json
taskset -c 10 nice -n 10 python -m bench.latvia.python_proof_requirements /tmp/zpd-r51-mapping.json --probe-midpoint-rule
taskset -c 10 nice -n 10 python -m bench.latvia.python_proof_requirements /tmp/zpd-nine-control.json --domain trace_labels
taskset -c 10 nice -n 10 python -m bench.latvia.python_proof_requirements /tmp/zpd-nine-similarity.json --domain trace_labels --add-similarity
```
