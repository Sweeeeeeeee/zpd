# Geo-LM apmācības un mērījumu atkārtošana

[Apmācības pārskatā](apmaciba.md) ir četru skrējienu iestatījumi, līknes un rezultāti. Zemāk visas komandas palaiž no repozitorija saknes. Sagatavo un aktivizē [darba vidi](README.md), kas atpako precīzos GenesisGeo failus. Vērtēšanas un datu pārbaudes komandas izmanto jau saglabātos svarus vai žurnālus.

Jaunai apmācībai citā datorā ir [interaktīvs palaidējs, lielāki modeļi un instrukcija testēšanai](apmacibas-palaisana.md). Tālāk dotās komandas paredzētas vēsturisko modeļu un mērījumu atkārtošanai.

## Vēsturiskās konfigurācijas palaišana

Lai no sākuma apmācītu viena no agrīnajiem modeļiem jaunus svarus, izvēlas `mini`, `mini_long` vai `mid` un izmanto atsevišķu izvades mapi. Konfigurācijas nosaka attiecīgi 1 600, 9 000 un 9 000 soļus un visiem trim saglabā agrāko validācijas intervālu.

```sh
zpd_model=mid
zpd_run=$(mktemp -d)
python -m geo_lm.train --config "geo-lm/configs/train_${zpd_model}.json" \
  --device cpu --num_threads 2 --seed 0 --out_dir "$zpd_run"
```

`small` mērogs ir 20 000 soļu. Šajā komandā izmanto divus CPU pavedienus, pārskaita validācijas zudumu ik pēc 500 soļiem un validācijas ciklā izslēdz atbilžu ģenerēšanu. Šie pārslēgumi atbilst publicētā `small` žurnāla biežumam un laukiem. Kontrolpunktu glabāšanas intervāls paliek pašreizējās konfigurācijas noklusējums, jo precīzais vēsturiskais intervāls nav fiksēts. [Konfigurācija](../geo-lm/configs/train_small.json) · [Vēsturiskais `small` žurnāls](../results/local-cpu/small-training.jsonl)

```sh
zpd_run=$(mktemp -d)
python -m geo_lm.train --config geo-lm/configs/train_small.json \
  --device cpu --num_threads 2 --seed 0 --eval_every 500 --eval_generate 0 \
  --out_dir "$zpd_run"
```

Iepriekš izvēlētā jaunā izvades mape jāatceras. Lai turpinātu no jaunākā pilnā `last.pt`, atkārto attiecīgo `python` komandu ar to pašu mapi un pārējiem iestatījumiem. Jaunākā saglabāšanas shēma atjauno optimizatoru, partiju pozīciju un nejaušo skaitļu ģeneratora stāvokli. Agrīnajā shēmā pēc atsākšanas partijas no jauna sajauca. Abas repozitorijā glabātās `small` svaru kopijas ir paredzētas prognozēšanai. Precīzai turpināšanai no tām trūkst optimizatora un partiju stāvokļa. [Atsākšanas kods](../geo-lm/geo_lm/train.py) · [Saglabātie svaru faili](../geo-lm/runs/)

CUDA saderīgā datorā var norādīt `--device cuda`. Tad atbalstītās ierīcēs kods lieto jaukto precizitāti ar `bfloat16`. Šī konfigurācija atšķiras no četriem publicētajiem CPU skrējieniem. [Kaggle apmācības procedūra](../kaggle/train_and_test.sh)

## Sākotnējā `mini` skrējiena atkārtojums

Šī komanda veic jaunu 1 600 soļu apmācību ar vēsturisko kodu un iestatījumiem. Nolasa avotu no Git, svarus glabā atsevišķā mapē un izmanto pašreizējā repozitorijā atpakotos 98 008 apmācības un 1 992 validācijas piemērus. Vietējā atkārtojuma pilnā palaišana ilga 32 minūtes un 45 sekundes, izmantojot divus CPU pavedienus uz atsevišķiem kodoliem (CPU 9 un 10). [Vēsturiskā revīzija](https://github.com/Sweeeeeeeee/zpd/commit/fe492690622639a807e61ad3b91b98b072dcb809) · [Saglabātais atkārtojuma žurnāls](../results/transformer/mini-repeat.jsonl)

```sh
zpd_history=$(mktemp -d)
git archive fe492690622639a807e61ad3b91b98b072dcb809 \
  geo-lm/geo_lm geo-lm/configs/model_mini.json geo-lm/configs/train_mini.json \
  | tar -xf - -C "$zpd_history"
PYTHONPATH="$zpd_history/geo-lm" python -m geo_lm.train \
  --config "$zpd_history/geo-lm/configs/train_mini.json" \
  --train_data "$PWD/data/genesisgeo/train.txt" \
  --val_data "$PWD/data/genesisgeo/val.txt" \
  --out_dir "$zpd_history/repeat" --device cpu --num_threads 2 --seed 0
```

## Kā atkārtot mērījumus

Validācijas zuduma diagramma, mācīšanās ātruma atbilstība žurnāliem, datu pārklāšanās un publicētās prognožu sakritības ir pārbaudāmas no failiem bez apmācības.

```sh
make -C zpd_darbs figures
python -m datagen.audit_genesisgeo_split
python -m bench.construction_frequency
python -c 'from pathlib import Path; from bench.publish import read_rows, score; print(score(read_rows(Path("results/proposers/local-cpu/small-final.jsonl"))))'
```

Lai no jauna izmērītu visu piecu kontrolpunktu zudumu, izmanto modeļa parasto validācijas funkciju ar diviem CPU pavedieniem. Visām svaru kopijām lieto vienus un tos pašus 1 992 validācijas piemērus. Ar `eval_generate=0` šajā pārbaudē aprēķina zudumu bez atsevišķas atbilžu ģenerēšanas.

```sh
python - <<'PY'
import torch
from geo_lm.checkpoint import load_checkpoint
from geo_lm.train import TrainConfig, encode_all, evaluate, read_pairs

torch.set_num_threads(2)
device = torch.device("cpu")
config = TrainConfig(eval_generate=0)
pairs = read_pairs("data/genesisgeo/val.txt")
checkpoints = ("mini/best.pt", "mini_long/best.pt", "mid/best.pt",
               "small/step-6300.pt", "small/final-best.pt")
for file in checkpoints:
    model, tokenizer, checkpoint = load_checkpoint(f"geo-lm/runs/{file}")
    examples, dropped = encode_all(tokenizer, pairs, model.cfg.context_length)
    assert len(examples) == 1992 and dropped == 0
    report = evaluate(model, tokenizer, examples, pairs, config, device)
    target_tokens = sum(len(sequence) - start for sequence, start in examples)
    print(file, checkpoint["step"], len(examples), target_tokens, report["val_loss"])
PY
```

Pilnās `small` apmācības ilgums pēc žurnāla ir aptuveni 9 stundas un 21 minūte (639 944 piemēru lietojumi jeb aptuveni 6,5 datu kopas apgājieni). Tā ir aplēse pēc žurnālā reģistrētās caurlaidības. Pēdējās validācijas un svaru saglabāšanas laiks pēc pēdējā ātruma mērījuma šajā aplēsē neietilpst. Apmācībā lietotais partiju veidotājs nosaka `small` piemēru un tokenu skaitu starp žurnāla ierakstiem. Katra intervāla ilgumu aprēķina no šā tokenu skaita un žurnāla caurlaidības. Pēdējās rindas skaitļi ir piemēru reizes, mērķa tokeni un sekundes.

```sh
python - <<'PY'
import json
import random
from pathlib import Path
from geo_lm.checkpoint import load_checkpoint
from geo_lm.train import batches, encode_all, read_pairs

model, tokenizer, _ = load_checkpoint("geo-lm/runs/small/final-best.pt")
pairs = read_pairs("data/genesisgeo/train.txt")
examples, dropped = encode_all(tokenizer, pairs, model.cfg.context_length)
assert len(examples) == 98008 and dropped == 0
stream = batches(examples, 32, random.Random(0))
rows = Path("results/local-cpu/small-training.jsonl").read_text().splitlines()
step, seen_examples, seen_tokens, seconds = 0, 0, 0, 0.0
for event in map(json.loads, rows):
    if event["event"] != "train":
        continue
    interval_tokens = 0
    while step < event["step"]:
        batch = next(stream)
        seen_examples += len(batch)
        interval_tokens += sum(len(sequence) - start for sequence, start in batch)
        step += 1
    seen_tokens += interval_tokens
    seconds += interval_tokens / event["target_tok_per_s"]
print(seen_examples, seen_tokens, seconds)
PY
```

Stingrās sakritības mērījumam no jauna ģenerē pirmo palīgpunktu prognozes ar četrām kandidātvirknēm un tās vērtē ar to pašu kritēriju, ko darbā. Jaunu datni glabā atsevišķi no oriģinālā rezultāta. [Sakritības definīcija un reģistrētie rezultāti](apmaciba.md#ko-mainīja-ilgāka-apmācība)

```sh
zpd_eval=$(mktemp -d)
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 python bench/eval_proposers.py \
  geolm geo-lm/runs/small/final-best.pt --n 200 --beam 4 \
  --out "$zpd_eval/small-final"
python -c 'import sys; from pathlib import Path; from bench.publish import read_rows, score; print(score(read_rows(Path(sys.argv[1]))))' \
  "$zpd_eval/small-final.jsonl"
```

Abu `small` kontrolpunktu 1 992 rindu atkārtojuma komandas un pāru pārrēķins no arhīva atrodas [pilnās validācijas pārbaudes aprakstā](../results/proposers/local-cpu/validation-repeat/).

## Mērķa apmaiņa vienai figūrai

Aprēķinam izmanto saglabātās prognozes. Grupē burtiski vienādus sākuma figūras pierakstus un izvēlas visus pārus ar atšķirīgiem mērķu pierakstiem un atšķirīgiem, netukšiem pirmā palīgpunkta paraugiem. Katru pāri vērtē abos virzienos. Vispirms savu paraugu meklē sava uzdevuma četros ieteikumos, tad otra uzdevuma četros ieteikumos. Tā kā abiem uzdevumiem ir viena sākuma figūra, vienīgā izmaiņa modeļa ievadē ir mērķa pieraksts.

```sh
python - <<'PY'
from collections import defaultdict
from itertools import permutations
from pathlib import Path
import gzip
import json
from bench.eval_proposers import construction
from bench.publish import score, strict_hits

archive = Path("results/proposers/local-cpu/validation-repeat")
groups = defaultdict(list)
goals, targets = [], []
with gzip.open("data/genesisgeo/val.txt.gz", "rt") as validation:
    for i, line in enumerate(validation):
        problem, auxiliary = line.split("<aux>")
        figure, goal = problem.split("?")
        groups[figure.strip()].append(i)
        goals.append(goal.strip())
        targets.append(construction(auxiliary.partition(";")[0]))

pairs = [(i, j) for group in groups.values() for i, j in permutations(group, 2)
         if goals[i] != goals[j] and targets[i] and targets[j] and targets[i] != targets[j]]
print("Pāru skaits", len(pairs) // 2, "Figūru skaits",
      sum(any(i in group for i, _ in pairs) for group in groups.values()))

models = {"small-6300": {}, "small-final": {}}
with gzip.open(archive / "predictions.jsonl.gz", "rt") as predictions:
    for line in predictions:
        row = json.loads(line)
        if row["model"] in models:
            models[row["model"]][row["i"]] = row

metrics = json.loads((archive / "summary.json").read_text())["prediction_metrics"]
excluded = set(metrics["train_overlap_normalized"]["normalized_figure"])
for model, rows in models.items():
    assert set(rows) == set(range(len(goals)))
    assert all(construction(row["gold"]) == targets[i] for i, row in rows.items())
    own = sum(any(strict_hits(rows[i])) for i, j in pairs)
    swapped = sum(any(strict_hits(dict(rows[i], beams=rows[j]["beams"]))) for i, j in pairs)
    print(model, "savs mērķis", own, "apmainīts mērķis", swapped, "no", len(pairs))

    # Žurnāla indekss sākas ar 0, pārklāšanās saraksta rindu numuri ar 1.
    distinct = [r for i, r in rows.items() if i + 1 not in excluded]
    print("Bez kopīgajām figūrām", score(distinct)["top4"], "no", len(distinct))
PY
```
