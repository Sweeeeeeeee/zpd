# Human review of the Latvian translations

On 29 November 2026 the project owner assigned the remaining review to AI. Two separate source-first readings, the adjudication of six sampled translations, and decisions on all ten pilots and ten flagged cases are recorded in the [delegated review](../results/latvia-audit/delegated-review/). The workflow below remains available for a future human replication.

Run the guide from the repository root with Python 3.11 or newer. It reads the existing study files and saves a private draft under your home directory. The guide and its export command require no solver or network connection. Open the source links in your browser or use existing copies of the original documents.

```sh
python -m bench.latvia.human_review guide
python -m bench.latvia.human_review status
```

Enter your name and confirm that you are recording your own judgments. The guide saves each completed source reading or judgment immediately. Type `:q` to stop and run `guide` again to continue as the same reviewer. Type `:skip` to leave a case open for a later session. The default draft is `~/.local/state/zpd/human-review.json`. Use `--draft` before the subcommand to choose a separate file for a different reviewer or a different study revision.

## Source first

The guide combines the ten marked pilot entries, ten flagged translations and six preselected independent audits into 24 study IDs. Two cases have two purposes. The same source notes serve both purposes, and the judgments are stored separately. Contest and problem labels follow the source metadata, including the corrected grades for two national problems. [Governing tasks](tasks.md#7-problem-set) · [Source metadata](../problems/latvia/geometry_translated/metadata/)

1. Open the official statement. Record its page and item, or the equivalent locator for a Word document. Summarize the hypotheses and exact goal yourself. Include conditions about angle, orientation, ordering, interior placement, nondegeneracy and both directions of any equivalence.
2. For a preselected audit, record your prior exposure before seeing the frozen Newclid line. Use `unseen` if you did not help translate or review the case and have seen neither candidate text, AI judgments nor solver outcomes. Use `seen` or `unsure` if independence cannot be established. The guide shows only the Newclid line during the audit. Leave the earlier review and analysis files closed while making this judgment.
3. Compare hypotheses, constructions, helper points, conclusions and nondegeneracy. `ok` means that any differences in that category preserve the intended scope. `issue` means a material difference, such as a changed conclusion, an unsupported restriction or a substantial proof step supplied in the input. `unsure` leaves that check unresolved. Give a reason with the relevant point, condition or goal.
4. In the pilot pass, compare the candidates and their archived drawing checks against your source notes. Record whether the construction and checking procedure fits the source, needs a correction, or leaves a question. A recorded pilot response can still identify work to do.
5. For a flagged case, read the earlier evidence packet after making your own source notes. Choose a runnable candidate, request a fix, reject the proposed translation, or defer. Record the exact reason. A deferred decision stays in the queue. [Translation conventions](translation_guide.md)

The guide offers the six independent audits first. A skipped audit can be resumed later. Earlier material for an overlapping pilot case becomes available only after its own audit judgment is saved. Identity, source reading and prior exposure are self-attestations. Someone who has already read the earlier analysis can still review the case and disclose that exposure.

The status command counts a usable independent judgment when the reviewer reports `unseen` and the rubric gives a determinate result. Any definite material issue yields an issue outcome. A check marked `unsure` without a definite issue makes the judgment unresolved. Exposed and unresolved cases remain in the record. Report the actual number judged independently and the reasons for missing judgments when interpreting the prespecified sample of six.

## Keep or export the result

The draft records the reviewer, UTC timestamps, source locators, case checks, decisions and the SHA-256 hashes of the reviewed inputs. Progress is written atomically. A single guide session can update a draft at a time. The status and export commands check that the draft still matches the study files.

Export the proposed decisions for flagged cases to a new file, using the existing register columns `id`, `reviewer`, `decision` and `reason`.

```sh
python -m bench.latvia.human_review export ~/zpd-proposed-decisions.csv
```

The export contains the recorded decisions ready for consideration. Deferred and skipped cases remain open and have no exported row. Keep the draft for audit and pilot judgments and the full dated decision record. Publishing changes to the corpus is a separate revision step. Use a separate study checkout if applying reviewed decisions through the existing `translation_status` command, so historic inputs and results stay reproducible.
