# Latvian working-set metadata

[working-set.json](working-set.json) covers all 80 study IDs, including 65 accepted translations, 10 awaiting review and 5 rejected. It has 81 archive occurrences because one working-set row represents two regional contests. Each occurrence records the contest, authoritative archive season, estimated calendar year, day or round, grade, item position, printed label, source and archived topic keywords. The sorting category and confidence come from the study's classification file. Grade and item position are difficulty proxies. Team selection tests use a blank grade, and a shared grade range stays as recorded.

The [solution evidence](solution-evidence.csv) links all 81 occurrences to an item in the official NMS publications. It records 77 solutions and four hints. The locators are one-based PDF pages where the item starts and the item heading as published. Older Word documents use the item heading because page layout can vary. SHA-256 values identify the files used for verification. The check covered item identity and whether the document presents a solution or a hint. [NMS olympiad archive](https://www.nms.lu.lv/arhivs-un-materali/uzdevumu-arhivs/olimpiazu-uzdevumu-arhivs/) · [NMS team selection archive](https://www.nms.lu.lv/arhivs-un-materali/uzdevumu-arhivs/starptautisko-sacensibu-uzdevumu-arhivs/)

Official item scores include the publication and the cohort size. Four occurrences have verified scores, including three accepted translations and one awaiting review. `unknown` marks occurrences without a verified item-score match in this audit. Grade and item position alone are insufficient to match students' scores across editions, contests or rounds. [Official item-score audit](../../../../results/latvia-audit/official-scores/)

## Source identity and repeated items

- The working set's 2005–06 national `grade12/p4` is the circle and diameter problem printed under grade 11, item 4. Its translation remains in review. Grade 12, item 4 concerns divisibility. [Official statement, PDF p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/56repol_uzd.pdf#page=2) · [Official solution, PDF p. 3, item 11.4](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/56repol_atr.pdf#page=3)
- The earlier source audit matched the 2008–09 national `grade10/p4` study ID to the grade 9 triangle congruence problem. `study_id` still joins to frozen scan results. `catalog_id` and the grade used for difficulty and scores follow the [source attributions](source-attributions.csv). [Official statement, PDF p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/59repol_uzd.pdf#page=1) · [Source audit](../REVIEW.md#findings-for-the-six-selected-translations)
- The 1977–78 grade 11 item 28.19 and 2021–22 grade 10 item 10.2 ask for the same semicircle trisection result. Their accepted Newclid construction and goal lines are identical. The scan covers 65 study IDs and 64 distinct formalization lines, after removing comments. Equivalences under renaming remain unmeasured. [1977–78 statement, PDF p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1970-1980/28repol_uzd.pdf#page=3) · [2021–22 statement, PDF p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_72_uzd_atrisinajumi.pdf#page=3)

## Reproduce

Run from the repository root with Python. Generation uses checked-in records and runs offline.

```sh
python -m bench.latvia.metadata
python -m bench.latvia.metadata --check
```

The generator joins [working_set.csv](../working_set.csv), [status.csv](../status.csv), [sorting.csv](../sorting/sorting.csv), the [archive index](../../index.csv), the statement headers and the evidence tables. To recheck a source, open the listed page or section and compare the item label and mathematical content with the linked statement. The offline check validates the joins and reproduces the JSON.
