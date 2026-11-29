# Matched automatic-search controls

Each of the 42 contest entries with a Yuclid reference transcript was run with ordinary deduction on both fingerprinted Python revisions. Thirty entries use the original contest input and twelve have a previously selected auxiliary construction. Each process starts from the same point coordinates, assumptions, full rule set and seed as its corresponding guided process. The case ledger shows which runs returned a transcript. Raw records retain the deduction stop and any subsequent extraction failure. [Study protocol](protocol.md) · [Results by case and engine revision](summary.json) · [Comparison with reference guidance](../final-case-evidence/)

## Reproduce the reports

From the repository root, in the Python environment specified in the archived manifests, the following commands verify saved measurements and regenerate the summaries. The guided-arm summary checks must run before the transcript audits. The signed-area checker uses the construction text in the corpus.

```sh
python bench/latvia/guided_rule_replay.py
python bench/latvia/guided_incidence_repair.py
python bench/latvia/unguided_controls.py
python -m bench.latvia.guided_transcript_audit
python -m bench.latvia.guided_exact_steps
python -m bench.latvia.guided_drawing_checks
python -m bench.latvia.guided_branch_witness
python -m bench.latvia.affine_incidence
python -m bench.latvia.final_case_evidence
```

To rerun measurements, use a fresh output copy with the protocols and frozen input records retained. Set `PYTHONHASHSEED=0`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1` and `MKL_NUM_THREADS=1`. For each lane from 0 through 3, run the first two scripts with `--lane L --checkout DIR`, using the original checkout for the first and the repaired checkout for the second. Then run the third with `--lane L --original ORIGINAL_DIR --revised REPAIRED_DIR`. Each executable validates solver file hashes and runtime packages against its manifest. The four original CPU lane numbers are 1, 3, 8 and 10. Timing-dependent cutoffs can vary by machine. [Original manifest](../completed/original-inputs.json) · [Repaired manifest](../completed/revised-inputs.json) · [Recorded input environment](../python-construction-transfer/plan.json)
