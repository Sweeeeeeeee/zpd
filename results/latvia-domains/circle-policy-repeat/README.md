# Riņķa līniju eksperimenta atkārtojums

2026. gada 3. un 4. decembrī atkārtoti pārbaudīja visus 65 sākotnējos Latvijas sacensību ierakstus riņķa līniju un leņķu likumu kopā ar ieslēgtu algebru. Pirms palaišanas izvēlējās visus trīs sākotnējos palīgpunktu meklēšanas veidus. Ieskaitīja arī neveiksmīgos mēģinājumus un abus sacensību ierakstus ar vienādu formalizāciju. Šis ir agrāka eksperimenta atkārtojums. Jaunajam salīdzinājumam rezervētās uzdevumu grupas tajā nepiedalījās. [195 pilnie ieraksti meklēšanas secībā](merijumi.jsonl.gz) · [Sākotnējie mērījumi](../completed/)

| Meklēšana | Sākotnēji ar izdruku | Tagad ar izdruku | Sakrita iznākums¹ | Sakrita visa sekmīgā izdruka |
|---|---:|---:|---:|---:|
| Tikai sākuma punkti | 10/65 | 10/65 | 65/65 | 10 |
| Ar ieprogrammētiem ieteikumiem | 11/65 | 11/65 | 65/65 | 11 |
| Ar modeli `mid` un ieprogrammētiem ieteikumiem | 12/65 | 12/65 | 65/65 | 12 |

¹ Šeit iznākums nozīmē, vai iegūta pierādījuma izdruka. Tas sakrita 195 no 195 mēģinājumiem. Atkārtojumā iegūtajām izdrukām pārbaudīja mērķus, numurēto soļu atsauces un izmantoto likumu atbilstību izvēlētajai jomai. Ar sākotnējiem sekmīgajiem mēģinājumiem 33 gadījumos sakrita mērķu un soļu virkne, 33 gadījumos arī pievienotā konstrukcija un tās avots. Lai izdruku attiecinātu uz olimpiādes uzdevumu, atsevišķi jāpārbauda ievades atbilstība tā nosacījumiem un izdrukas algebriskās pārejas. [Izdruku pārbaudes programma](../../../bench/latvia/domain_proofs.py) · [Algebrisko soļu audits](../printed-ar-audit/)

## Kā beidzās meklēšana

| Meklēšana | Izdruka | Laika robeža | Dzinēja kļūda | Izsmelta dedukcija | Izmēģināti zari | Mediānais laiks ar ielādi, s | 95. procentile, s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tikai sākuma punkti | 10 | 15 | 13 | 27 | 0 | 6,77 | 61,91 |
| Ar ieprogrammētiem ieteikumiem | 11 | 31 | 13 | 0 | 10 | 61,0 | 62,17 |
| Ar modeli `mid` un ieprogrammētiem ieteikumiem | 12 | 31 | 13 | 0 | 9 | 56,61 | 63,59 |

Atsevišķi salīdzināja precīzo apstāšanās iemeslu. Tas atšķīrās 4 mēģinājumos. Vienas minūtes robeža sākas pēc rīku ielādes. Tabulā iekļauts viss gaidīšanas laiks, arī ielāde. 95. procentile ir 62. vērtība 65 sakārtotos laikos. Vienlaikus citos procesora kodolos notika modeļu pārbaudes, tādēļ šos laikus izmanto skrējiena aprakstam.

| Sacensību ieraksts | Meklēšana | Sākotnējais iemesls | Atkārtojumā |
|---|---|---|---|
| `national/2001-02_52/grade12/p4` | Ar ieprogrammētiem ieteikumiem | izmēģināti atļautie zari | beidzies laiks |
| `open/1999-00_27/grade10/p3` | Ar ieprogrammētiem ieteikumiem | izmēģināti atļautie zari | beidzies laiks |
| `national/2021-22_72/grade11/p2` | Ar modeli `mid` un ieprogrammētiem ieteikumiem | izmēģināti atļautie zari | beidzies laiks |
| `regional/1990-91_41/grade08/p2` | Ar modeli `mid` un ieprogrammētiem ieteikumiem | izmēģināti atļautie zari | beidzies laiks |

## Iestatījumi un atkārtošana

Izmantoja sākotnējo versiju `c5ae501a1b533f27f5602ba6c18b14cd2add0007`, Newclid 3.0.1, Python 3.12.1 un iepriekšējā eksperimenta pakotnes. Vienas palaides atmiņas robeža bija 2 048 MiB, meklēšanas laika robeža pēc ielādes — 60 sekundes. Zīmējuma sēkla un Python jaucējfunkcijas sēkla bija 0. Kombinētajā meklēšanā pirmais ieteikumus deva sākotnējais `mid` kontrolpunkts. Darbs notika secīgi vienā Intel Core i7-1355U loģiskajā procesorā (Linux CPU 2). Uzdevumu identifikatorus kārtoja leksikogrāfiski. Katram nākamajam uzdevumam cikliski mainīja, kurš no trim režīmiem tiek izpildīts pirmais. [Likumi un sākotnējās konfigurācijas](../../latvia-domain-plan.json) · [Programmas versijas, ievades un atkarības](../completed/original-inputs.json)

Vispirms sagatavo sākotnējās versijas darba kopiju un vidi pēc [atkārtošanas instrukcijas](../../../docs/README.md#reproduce-the-latvian-domain-scan). Šo fragmentu palaiž tajā darba kopijā. Norāda mapi jaunajiem datiem. Ievades kontrolsummu salīdzina ar sākotnējo reģistru. `ZPD_CPU` izvēlas no sava datora atļautajiem procesoriem. Programma saglabā katru pāri atsevišķā failā, lai pārtrauktu atkārtojumu varētu turpināt. Zemāk summārā datne satur tos pašus laukus un secību kā publicētajā arhīvā.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$PWD:$PWD/geo-lm"
taskset -c "$ZPD_CPU" "$ZPD_PYTHON" - "$ZPD_OUTPUT/circle-repeat" <<'PYTHON'
import hashlib, json, sys
from pathlib import Path
from bench.latvia.scan import prepare, run_case

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
problems, _ = prepare(out)
digest = hashlib.sha256((out / 'inputs.json').read_bytes()).hexdigest()
assert digest == 'b8dbc80c6356ba613108593cdd92f5fdbfb3608e13221f82136969169ec711f7'
policies = ['circles-deduction', 'circles-heuristics', 'circles-combined']
rows = []
for i, name in enumerate(sorted(problems)):
    start = i % len(policies)
    for policy in policies[start:] + policies[:start]:
        path = out / 'records' / policy / (name + '.json')
        row = run_case(path, name, problems[name], out / 'configs' / (policy + '.json'))
        rows.append(json.dumps(row, ensure_ascii=False))
(out / 'merijumi.jsonl').write_text('\n'.join(rows) + '\n', encoding='utf-8')
PYTHON
```

Publicētā arhīva atspiesto JSONL baitu SHA-256 ir `28faf4dc03ac4e984d9b3ee6015df7911822cbeadea8701dab0cfe59458be20f`. Jaunā palaidē laiki un atmiņas mērījumi mainīsies. Salīdzināšanai izmanto lauku pāri `name` un `config`, iznākumu `solved`, soļu tekstu `proof` un konstrukciju sarakstu `aux`.
