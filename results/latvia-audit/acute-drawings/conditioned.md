# Acute-triangle sampler comparison

We compared Newclid 3.0.1's original sampler with a version that rejects unsuitable triangle coordinates. The same six frozen formalizations and 64 fresh seeds, 96–159, ran under each sampler. This made 384 paired case and seed trials. Each setup was built without goals. Numerical goal checks followed the build. [Earlier acute-triangle audit and official source statements](README.md) · [Paired records](conditioned.json)

| Outcome | Original sampler | Acute-angle rejection sampler |
|---|---:|---:|
| Complete setups | 366 | 368 |
| Unbuilt setups | 18 | 16 |
| Degenerate complete setups | 0 | 0 |
| Encoded goal failed | 0 | 0 |
| Every encoded goal passed | 366 | 368 |
| Complete setups with nonacute ABC | 10 | 0 |

The 10 obtuse drawings came from two seeds, 126 and 156, each shared by five of the six cases. For the sixth case, national grade 10 problem 43.9, those two seeds originally failed to produce a complete setup. Both built and passed their encoded goals after rejecting the first triangle candidate. The 372 pairs without rejection matched exactly, including the complete coordinate fingerprint whenever they built.

## Method and cost

The diagnostic intercepts the lookup of Newclid's `sketch_acute_triangle` for the conditioned run. It calls the original sampler with the builder's current random generator. It accepts a candidate if coordinates are finite, each side length is at least 10⁻⁶ and each of the three normalized dot products exceeds 10⁻⁹. It makes at most 64 candidate draws per invocation. Newclid retains its usual clause and setup limits. Its symbolic definitions and the frozen formalizations are identical across conditions. The diagnostic restores the original callback after each run. [Sampler implementation](../../../bench/latvia/acute_conditioned.py)

The diagnostic made 384 sampler invocations and drew 396 candidates. It rejected 12 candidates and required at most two candidates per invocation. The cap was never reached. This measures extra triangle draws. The experiment did not benchmark elapsed time or proof search.

Rejection conditions the distribution on the numerical acuteness and side-length checks. A rejected candidate consumes random draws, so later coordinates and choices can change despite the shared seed. The comparison therefore pairs reproducible sampling procedures. It addresses the acute-angle condition specifically. Other source hypotheses require their own checks.

## Reproduce

Run from the repository root using the Python and Newclid versions recorded in the earlier audit.

```sh
PYTHONHASHSEED=0 python -m bench.latvia.acute_conditioned /tmp/acute-conditioned.json
cmp /tmp/acute-conditioned.json results/latvia-audit/acute-drawings/conditioned.json
```

The records include the frozen input, prior audit and installed Newclid sketch fingerprints. Each pair includes both outcomes, the minimum point distance and triangle angle cosine for built setups, the full-geometry fingerprints and the rejection counts. [Earlier audit provenance](drawings.json) · [Raw comparison](conditioned.json)
