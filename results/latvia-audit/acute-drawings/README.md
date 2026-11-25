# Acute-triangle drawing audit

Six frozen Latvian formalizations use Newclid 3.0.1's `acute_triangle` constructor. The source statement explicitly requires acute ABC in all six. Replaying seeds 32–95 produced 372 drawings from 384 attempts. Each built drawing passed all its encoded goals. Twenty drawings had an obtuse ABC, four in each of five cases. The largest angles were 92.228°, 133.369°, 150.102° and 158.756°. The same quartet occurred across those five cases because the initial ABC was drawn with the same seed. For problem 43.9 the builder rejected all four seeds before it finished the setup. [Per-case and per-seed records](drawings.json) · [Original drawing audit](../fresh-drawings.json)

| Source item | Built and passed | Obtuse | Where the source requires acute ABC |
|---|---:|---:|---|
| 1992–93 national extra, 43.21 | 58/64 | 4 | The opening condition requires an acute triangle with ordered side lengths. [Statement, p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1990-2000/43repol_uzd.pdf#page=3) |
| 1992–93 national, grade 10, 43.9 | 59/64 | 0 | The opening condition specifies an acute triangle before the two altitude constructions. [Statement, p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1990-2000/43repol_uzd.pdf#page=2) |
| 2001–02 national, grade 9, no. 2 | 64/64 | 4 | The statement introduces H as the orthocenter of acute ABC. [Statement, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/52repol_uzd.pdf#page=1) |
| 2008–09 national, grade 9, no. 4 | 64/64 | 4 | The statement requires acute ABC before defining the altitude feet. Its historical study ID ends in `grade10/p4`. [Statement, p. 1, left column](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/59repol_uzd.pdf#page=1) |
| 1999–2000 open, grade 10, 27.28 | 63/64 | 4 | The circle is circumscribed about acute ABC. [Statement 27.28, Word file](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/1990-2000/amo27uzd.doc) |
| 1999–2000 school, grade 10, 00.29 | 64/64 | 4 | The statement introduces H as the orthocenter of acute ABC. [Statement, p. 4](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/SOL/1990-2000/so50_uzd.pdf#page=4) |

These are checks of the numerical sampling procedure. The replay did not retest proof-search outcomes. A numerical goal can hold on a drawing that fails a source hypothesis.

## Why the constructor can draw an obtuse angle

In the audited Newclid source, `sketch_acute_triangle` sets `C = A + t·v + h·rot₉₀(v)` with `v = B − A`. The dot product at C is ‖**v**‖²·[*h*² − *t*(1 − *t*)]. For an acute angle at C, the dimensionless height *h* must satisfy *h*² > *t*(1 − *t*). The minimum sampled height scales with ‖**v**‖, and for a short initial AB it can fall below this threshold. The subsequent similarity transformation preserves the signs of the three angle cosines. The JSON records the SHA-256 fingerprint of the installed `newclid/jgex/sketch.py`. [Newclid 3.0.1](https://pypi.org/project/Newclid/3.0.1/)

## Reproduce

Run from the repository root in the recorded Python 3.12.1 environment with the package versions in the [frozen input manifest](../../latvia-domains/completed/original-inputs.json).

```sh
PYTHONHASHSEED=0 python -m bench.latvia.acute_drawings /tmp/zpd-acute-drawings.json
cmp /tmp/zpd-acute-drawings.json results/latvia-audit/acute-drawings/drawings.json
```

The script validates all frozen formalization hashes and matches each selected problem's failure seeds, failed goals and passing-drawing count against the original audit. The nondegenerate setups are redrawn without goals to extract ABC. The output records the ordered vertices, all three angle cosines and angles in degrees for every nonacute drawing. Minimum cosine below −10⁻⁹ indicates obtuseness. A minimum cosine within ±10⁻⁹ is recorded as near-right. No observed values fell in that band. [Audit source](../../../bench/latvia/acute_drawings.py)
