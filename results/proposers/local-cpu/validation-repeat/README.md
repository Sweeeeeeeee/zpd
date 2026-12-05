# Geo-LM validācijas mērījumu atkārtojums

2026. gada 3.–4. decembra atkārtojumā visiem pieciem arhivētajiem kontrolpunktiem pārrēķināja validācijas zudumu 1 992 rindās un no jauna ģenerēja priekšlikumus pirmajām 200 rindām. Visās 1 000 kontrolpunkta un uzdevuma kombinācijās sakrita priekšlikumi, to secība un konstrukcijas pieraksta derīguma vērtējumi. Abiem `small` kontrolpunktiem prognožu pārbaudi pabeidza arī pārējās 1 792 rindās. [Prognozes pa rindām](predictions.jsonl.gz) · [Kopsavilkums, darba plāns un kontrolsummas](summary.json)

| Kontrolpunkts | Zuduma pārrēķins visās 1 992 rindās | Sakrita pirmais no 200 | Sakrita kāds no četriem no 200 |
| --- | ---: | ---: | ---: |
| `mini` · 1 600 | 0,5720882923 | 15 | 57 |
| `mini_long` · 9 000 | 0,2712689294 | 81 | 125 |
| `mid` · 9 000 | 0,2350012262 | 99 | 129 |
| `small` · 6 300 | 0,2685201081 | 92 | 137 |
| `small` · 20 000 | 0,1524250479 | 113 | 143 |

Zudumu pārrēķināja ar 31 017 mērķa tokeniem katram modelim. `small` gala zudums precīzi sakrita ar apmācības žurnālu. Pārējo trīs arhivēto gala zudumu atšķirības bija mazākas par 0,0000003. Pilnās kopas zudumu pie 6 300 soļiem ieguva jaunajā pārrēķinā no starpposma svariem. [Kontrolpunktu audits](summary.json) · [Sākotnējās prognozes](../)

## `small` kontrolpunkti visā validācijas kopā

| Rindas | 6 300 · pirmais | 20 000 · pirmais | 6 300 · kāds no četriem | 20 000 · kāds no četriem |
| --- | ---: | ---: | ---: | ---: |
| Pārējās validācijas rindas (1 792) | 926 | 1 202 | 1 215 | 1 422 |
| Visa validācija (1 992) | 1 018 | 1 315 | 1 352 | 1 565 |
| Visa validācija bez 15 pēc normalizēšanas pārklājošām rindām (1 977) | 1 005 | 1 300 | 1 338 | 1 550 |

Ārpus iepriekšējās 200 rindu pārbaudes sakritība pirmajā piedāvājumā pieauga par **15,4 procentpunktiem**, bet kādā no četriem par **11,6 procentpunktiem**. Šajās 1 792 rindās četros piedāvājumos atbilstība bija abiem kontrolpunktiem 1 153 rindās, tikai agrīnajam 62, tikai gala kontrolpunktam 269, nevienam 308. Vērtējot visu kopu bez 15 pārklājošām rindām, ieguvums četros piedāvājumos saglabājas ap 10,7 procentpunktiem. [Pāru skaits un jutīguma pārbaudes](summary.json)

## Metode un atkārtošana

Ievade bija tieši arhivētā GenesisGeo validācijas kopa. Tās failu un svaru SHA-256 kontrolsummas glabātas kopsavilkumā. Pirms ģenerēšanas fiksēja vērtēšanas kritēriju un pirmo 32 vienādo rindu izmēģinājumu izpildes laika aplēsei. Izmēģinājuma rindas iekļāva atkārtojumā, jo tām bija tie paši modeļi, iestatījumi un secība. Pirmajās 200 rindās pārbaudīja publicēto prognožu atkārtojamību. Galvenajam salīdzinājumam izmantoja divus `small` kontrolpunktus 201.–1 992. rindā. Paplašinājuma apjomu izvēlējās pirms tā rezultātu apskatīšanas. Visi 1 992 validācijas piemēri bija pieejami svaru izvēles laikā, un patstāvīgas testkopas tie neveido.

Pārrēķinam izmantoja Python 3.12.1 un PyTorch 2.15.0+cpu uz Intel Core i7-1355U. Katram prognožu procesam bija divi CPU pavedieni, sēkla 0, četri stari un līdz 64 jauniem tokeniem. Pēc sākuma izmēģinājuma procesu ierobežoja ar noteiktu CPU pāri, lai atstātu citus kodolus brīvus. Laiks katrā neapstrādātajā rindā lietojams slodzes aplēsei, jo aparatūras piesaiste un vienlaicīgie procesi mainījās. Pirmais palīgpunkts sakrīt, ja sakrīt tā identifikators un normalizētie nosacījumi. Argumentu secība un atkārtojumi saglabāti, un tukšas atsauces paliek pie nesakritībām. Izdrukas par pierādīšanu šajā pārbaudē neveidoja.

Pēc repozitorija [darba vides](../../../../docs/README.md) aktivizēšanas palaiž no saknes. Katram modelim `n` vērtību ņem no kopsavilkuma lauka `prediction_metrics.counts`. Šeit parādīts abu `small` svaru kopiju atkārtojums.

```sh
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONHASHSEED=0
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
zpd_validation_run=$(mktemp -d)
python bench/eval_proposers.py geolm geo-lm/runs/small/step-6300.pt \
  --n 1992 --beam 4 --out "$zpd_validation_run/small-6300"
python bench/eval_proposers.py geolm geo-lm/runs/small/final-best.pt \
  --n 1992 --beam 4 --out "$zpd_validation_run/small-final"
```

Saspiestajā arhīvā viena rinda satur modeļa nosaukumu un vienas ievades oriģinālo priekšlikumu ierakstu. Lauks `i` ir validācijas rindas indekss no nulles. Kopsavilkumu no arhīva var pārbaudīt ar projekta rīku.

```sh
python - <<'PY'
import gzip
import json
from collections import Counter, defaultdict
from bench.publish import score, strict_hits

path = "results/proposers/local-cpu/validation-repeat/predictions.jsonl.gz"
rows = defaultdict(list)
with gzip.open(path, "rt", encoding="utf-8") as source:
    for line in source:
        row = json.loads(line)
        rows[row["model"]].append(row)

for model, values in rows.items():
    assert [row["i"] for row in values] == list(range(len(values)))
    print(model, score(values[:200]))
    if len(values) == 1992:
        print("201.–1 992. rinda", score(values[200:]))

left, right = rows["small-6300"][200:], rows["small-final"][200:]
assert len(left) == len(right) == 1792
assert all(a["gold"] == b["gold"] for a, b in zip(left, right, strict=True))
counts = Counter((any(strict_hits(a)), any(strict_hits(b)))
                 for a, b in zip(left, right, strict=True))
print("Abi, tikai agrīnais, tikai gala, neviens:",
      [counts[(True, True)], counts[(True, False)],
       counts[(False, True)], counts[(False, False)]])
PY
```

[Jutīguma pārbaudes kods](../../../../datagen/audit_genesisgeo_split.py) salīdzina sākuma figūras pēc punktu pārdēvēšanas un nosacījumu sakārtošanas. Attiecīgie rindu numuri ir `train_overlap_normalized` kopsavilkumā. [Apmācības pārskats](../../../../docs/apmaciba.md) · [Zuduma atkārtošanas komandas](../../../../docs/training_setup.md#kā-atkārtot-mērījumus) · [GenesisGeo datu avots](https://huggingface.co/datasets/ZJUVAI/GenesisGeo)
