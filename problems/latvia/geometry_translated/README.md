# Newclid translations of the Latvian geometry problems

The [status register](status.csv) records 80 candidates. The automatic checks accepted 57. Recorded Claude decisions accepted eight more and rejected five. Ten candidates await decisions, and the independent human audit remains open. The [frozen scan](../../../results/latvia-domains/) evaluated the 65 accepted contest entries across all 18 configurations. [Review records](REVIEW.md)

The [guided human review](../../../docs/translation_guide.md#avota-parbaude) covers the pilot, pending decisions and independent audit. It saves the reviewer's judgments in a separate draft.

Each translation goes at the same path as its problem in `../geometry/`, with
`.txt` in place of `.md`:

```
../geometry/national/2004-05_55/grade10/p4.md   ->   national/2004-05_55/grade10/p4.txt
```

Use the format from [docs/translation_guide.md](../../../docs/translation_guide.md):
header lines, then one Newclid problem line.

```
# source: latvia/national/2004-05_55/grade10/p4
# tags: circle, isosceles
o = free o; a = free a; b = on_circle b o a; ... ? cong d c c b
```

Then run the numerical check on each folder:

```bash
python -m pipeline.check_figure -f problems/latvia/geometry_translated/national/2004-05_55/grade10/p4.txt
python -m pipeline.run_folder problems/latvia/geometry_translated/national/2004-05_55/grade10 --check
```

Problems that Newclid cannot state (solid geometry, computing a length or an
angle, inequalities, constructions, "find all" questions) get no `.txt`. Add
their id to `untranslatable.csv` in this folder, with the reason.

The accepted study keeps stable IDs for archived runs. The 2008–09 national altitude problem has the historical ID ending in `grade10/p4`; its official grade is 9. Use `working_set.csv` for the corrected source path and grade. [Source audit](REVIEW.md#findings-for-the-six-selected-translations)

When a recorded decision withdraws an accepted entry, rebuilding the register moves its annotated file into `_work/withdrawn/<SHA-256>/`. This preserves the source notes and keeps the withdrawn entry out of grade-folder runs.
