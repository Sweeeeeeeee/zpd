# Kā skenera vērtējumu salīdzināja ar olimpiādes dalībnieku punktiem

Pārbaudē izmantoja katru gadu, kuram vietējā IMO etalonkopā bija vismaz divi dažādi oficiālie uzdevumi. Iznāca seši pāri. Viena gada ietvaros abiem uzdevumiem bija vieni un tie paši dalībnieki, un katrā uzdevumā varēja iegūt septiņus punktus. Vidējā vērtībā ieskaitīja arī nulles. Augstāks vidējais šajā dalībnieku grupā nozīmē vieglāku uzdevumu. Grūtību var izteikt arī skalā no 0 līdz 100 ar formulu **100 × (1 − vidējie punkti / 7)**. Vērtība 0 atbilst gadījumam, kad visi ieguvuši pilnu punktu skaitu. [Oficiālo punktu kopsavilkums un avoti](official-paired-scores.json) · [Diagramma ar sešu pāru vidējiem vērtējumiem](imo_grutiba.pdf)

| IMO gads | Dalībnieki | Pirmais uzdevums un vidējie punkti | Otrais uzdevums un vidējie punkti | Kurā dotajā figūrā Yuclid ieguva izvedumu? |
|---|---:|---|---|---|
| [2004](https://www.imo-official.org/results/individual/year/2004/) | 486 | 1. uzd. · 4,60 | 5. uzd. · 2,51 | Abās |
| [2008](https://www.imo-official.org/results/individual/year/2008/) | 535 | 1. uzd. · 4,98 | 6. uzd. · 0,26 | Nevienā |
| [2010](https://www.imo-official.org/results/individual/year/2010/) | 516 | 2. uzd. · 2,58 | 4. uzd. · 5,34 | 4. uzdevumā |
| [2012](https://www.imo-official.org/results/individual/year/2012/) | 547 | 1. uzd. · 5,63 | 5. uzd. · 1,66 | 1. uzdevumā |
| [2015](https://www.imo-official.org/results/individual/year/2015/) | 577 | 3. uzd. · 0,65 | 4. uzd. · 4,79 | 4. uzdevumā |
| [2019](https://www.imo-official.org/results/individual/year/2019/) | 621 | 2. uzd. · 2,40 | 6. uzd. · 0,40 | Nevienā |

### Pēc kā var spriest par grūtību?

| Pēc kā prognozēja vieglāko uzdevumu | Sakrita ar punktu secību | Pretēja secība | Paņēmiens neizšķīra |
|---|---:|---:|---:|
| Dedukcija dotajā figūrā ieguva izvedumu vienam uzdevumam | 3 | 0 | 3 |
| Ja abiem bija izvedums, priekšroku deva īsākajam pēc likumu lietojumu skaita | 3 | 1 | 2 |
| Mazāk sākuma punktu figūras pierakstā | 3 | 3 | 0 |
| Agrāka vieta attiecīgās dienas trīs uzdevumu secībā | 6 | 0 | 0 |

Otrajā paņēmienā īsāks pierādījums mainīja tikai 2004. gada iznākumu. Dators pirmajam uzdevumam izmantoja 38 likumu lietojumus, piektajam — 21. Dalībnieki vairāk punktu ieguva tieši pirmajā. Arī 2008. gads parāda grūtību skalas robežu. Dators apstājās abos uzdevumos, bet skolēnu vidējie rezultāti atšķīrās gandrīz par pieciem punktiem. [Risinātāja ieraksti un likumu lietojumu skaits](ddar_only.jsonl)

Punktu skaitu var noteikt bez risinātāja. Saskaita visus ievadē definētos punktus, izlaižot aiz vertikālās svītras atzīmētās parauga palīgkonstrukcijas. Ja uzdevumam ir vairāki pieraksti, prognozi dod tikai tad, ja tie visi norāda uz vienu un to pašu secību. Sešos pāros punktu skaita prognoze trīs reizes sakrita ar dalībnieku rezultātiem un trīs reizes deva pretēju secību. Piemēram, 2004. gada pirmajam uzdevumam bija desmit sākuma punktu, piektajam — seši. Dalībniekiem vieglāks izrādījās pirmais. Punktu skaits ir jutīgs arī pret izvēlēto pierakstu. [Aprēķins un grupēšana pēc oficiālā uzdevuma](../../../bench/imo_student_scores.py)

Pēdējam paņēmienam pietiek zināt uzdevuma numuru. Vienādu vietu ieņem 1. un 4., 2. un 5., kā arī 3. un 6. uzdevums. Šie seši pāri atlasīti pēc pieejamajiem pierakstiem. Pierādījuma garumu, sākuma punktu skaitu un uzdevuma vietu salīdzinājumam izvēlējās pēc arhīva mērījumu iegūšanas. Seši pareizi minējumi raksturo šo izlasi. Prognozes jauniem uzdevumiem jāpārbauda atsevišķi.

<a id="konstrukciju-dzilums"></a>

### Garākā konstrukciju ķēde līdz mērķim

Papildu salīdzinājumā pārbaudījām pieņēmumu, ka uzdevums ir vieglāks, ja mērķī minētos punktus var uzbūvēt īsākā konstrukciju ķēdē. Sākuma punktiem, piemēram, brīva trijstūra virsotnēm, piešķir dziļumu 0. Katram pārējam punktam dziļums ir 1 plus lielākais no to jau definēto punktu dziļumiem, kurus izmanto tā būvēšanā. Ja viena konstrukcija definē vairākus punktus, tiem piešķir vienu dziļumu. Uzdevumam izmanto lielāko dziļumu starp mērķī minētajiem punktiem. Salīdzinājums nelasa skolēnu vērtējumus, risinājuma soļus vai ar vertikālo svītru atdalītās parauga palīgkonstrukcijas. Ja ir vairāki formalizācijas varianti, prognozi ieskaita tikai tad, ja tie dod vienu pāra secību. [Aprēķins](../../../bench/construction_depth.py)

| IMO gads | Pirmais uzdevums un dziļums | Otrais uzdevums un dziļums | Kurā vidēji vairāk punktu? | Īsākās ķēdes minējums |
|---|---|---|---|---|
| 2004 | 1. uzd. · 5 | 5. uzd. · 3 | 1. uzd. | Kļūdains |
| 2008 | 1. uzd. · 2 abos pierakstos | 6. uzd. · 7 | 1. uzd. | Sakrita |
| 2010 | 2. uzd. · 3 | 4. uzd. · 4 | 4. uzd. | Kļūdains |
| 2012 | 1. uzd. · 3 | 5. uzd. · 4 | 1. uzd. | Sakrita |
| 2015 | 3. uzd. · 4 | 4. uzd. · 5 | 4. uzd. | Kļūdains |
| 2019 | 2. uzd. · 4 | 6. uzd. · 6 | 2. uzd. | Sakrita |

To pašu aprēķinu bez parametru pielāgošanas piemērojām diviem Latvijas Universitātes Neklātienes nodarbību vidusskolēniem mājasdarbiem par punkta pakāpi. Katrā lapā savā starpā salīdzinājām visus četrus uzdevumus. Punktu tabulā abām lapām bija vieni un tie paši 15 dalībnieki, katram uzdevumam augstākais iespējamais vērtējums bija septiņi punkti. [Pirmā mājasdarba ievades](../../latvia-audit/official-scores/nnv-2025-round5/homework1/inputs.json) · [Otrā mājasdarba ievades](../../latvia-audit/official-scores/nnv-2025-round5/homework2/inputs.json) · [Oficiālo punktu kopsavilkums](../../latvia-audit/official-scores/nnv-2025-round5/scores.json)

| Mājasdarbs | Dziļumi uzdevumu secībā | Vidējie punkti no 7 | Pāri, kuros secība sakrita | Pretēji | Vienāds dziļums |
|---|---|---|---:|---:|---:|
| Pirmais | 3, 3, 5, 8 | 6,13 · 5,13 · 4,67 · 2,13 | 5 | 0 | 1 |
| Otrais | 3, 5, 5, 6 | 5,60 · 3,73 · 2,53 · 1,67 | 5 | 0 | 1 |

Mājasdarbos uzdevumi jau doti pieaugošā grūtības secībā. Izvēloties agrāko uzdevumu, punktu secība sakrita visos 12 pāros. Dalībnieki varēja izvēlēties, kurus risinājumus iesniegt, un bija jāiesniedz arī zīmējums. Katrā sešu pāru grupā atkārtojas tie paši četri uzdevumi. Rezultāts raksturo divus konkrētus mājasdarbus un izmantoto formalizāciju. To nevar apvienot ar IMO pāriem vienā vispārīgā precizitātes procentā. Eksperiments ir retrospektīvs, jo abu izlašu vērtējumi jau bija pieejami. Visas tabulas vērtības var pārrēķināt no repozitorija saknes ar komandu `python -m bench.construction_depth`. [NNV vērtēšanas un uzdevumu atlases kārtība](../../latvia-audit/official-scores/nnv-2025-round5/)

### Kā iegūti skaitļi

No 29 ievades pierakstiem ir 27 dažādi oficiālie uzdevumi. Pāru analīzē nonāca 12 uzdevumi ar 13 pierakstiem. Abas 2008. gada 1. uzdevuma versijas skaita vienreiz. Ja viena uzdevuma pierakstiem iznākumi atšķirtos, dedukcijas paņēmiens attiecīgo pāri atstātu neizšķirtu. Dedukcijai izmantoja Yuclid ar sākumvērtību 0, 60 sekunžu meklēšanu un 2 048 MiB atmiņas robežu. [Ievades saraksts](problems.txt) · [Risinātāja ieraksti](ddar_only.jsonl)

Oficiālie avoti piedāvā gan dalībnieku, gan komandu tabulas. Arhīvā saglabāts dalībnieku sadalījums pa punktiem un komandu punktu kopsummas. Atkārtoti saskaitot 593 komandu rindas ar publicētiem skaitļiem, 2026. gada 5. decembrī visiem 36 gada un uzdevuma pāriem kopsummas sakrita ar saglabātajām. No visām 3 282 dalībnieku rindām šo sešu gadu oficiālajās tabulās vēlreiz saskaitīja, cik dalībnieku par katru uzdevumu ieguvuši 0, 1, …, 7 punktus. Visi 36 sadalījumi sakrita ar arhīvu. Visos sešos salīdzinājuma pāros uzdevumu ar augstāku vidējo vērtējumu arī vairāk dalībnieku atrisināja par visiem septiņiem punktiem. Piemēram, 2008. gadā pilnu vērtējumu pirmajā uzdevumā saņēma 321 no 535 dalībniekiem, sestajā — 12. [Kopsavilkums ar visām 12 oficiālajām saitēm](official-paired-scores.json)

No repozitorija saknes komanda `python -m bench.imo_student_scores` izvada dalībnieku vidējos punktus, grūtības rādītājus un visu četru paņēmienu rezultātus. Ar opciju `--check-tables GADS KOMANDAS DALĪBNIEKI` var papildus pārbaudīt arhīvu pret abām eksportētām tabulām. Katrā rindā jābūt septiņiem ar atstarpēm atdalītiem skaitļiem — kopsummai un sešu uzdevumu punktiem. [Aprēķins](../../../bench/imo_student_scores.py)

### Atkārtojums bez paraugā atzīmētajiem palīgpunktiem

Lai pārliecinātos, ka priekšā pateiktās konstrukcijas neizskaidro Yuclid rezultātu, visus 13 pierakstus atkārtoti deva tam pašam dedukcijas dzinējam. Šoreiz pirms izsaukuma izņēma septiņos pierakstos aiz vertikālās svītras norādītos palīgpunktus. Mērķi, sākumvērtība 0, 60 sekunžu meklēšanas laiks un 2 048 MiB atmiņas robeža saglabājās. Piecos pierakstos dedukcija atrada izvedumu, astoņos tā izsmēla likumus. Visos 13 gadījumos sakrita iznākums un likumu lietojumu skaits. Šī pārbaude attiecas uz tieši atzīmētajiem palīgpunktiem. Joprojām iespējams, ka atšķirīgas sākuma figūras formalizācijas dod atšķirīgus rezultātus. [Atkārtojuma dati](deduction-clean.jsonl) · [Precīzās ievades](scanner.json)

No repozitorija saknes zemākā komanda sagatavo ievades no saglabātā arhīva un palaiž atkārtojumu jaunā pagaidu mapē.

```sh
zpd_imo=$(mktemp -d)
python - "$zpd_imo/ievades.txt" <<'PYTHON'
import json
import sys
from pathlib import Path
from bench.dataset import without_reference_auxiliaries

rows = json.loads(Path("results/local-cpu/imo/scanner.json").read_text())["records"]
with open(sys.argv[1], "w") as out:
    for row in rows:
        print(row["id"], without_reference_auxiliaries(row["source_input"]), sep="\n", file=out)
PYTHON
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python bench/sweep.py "$zpd_imo/ievades.txt" pipeline/configs/ddar_only.json "$zpd_imo/iznakumi.jsonl" --time 60
```

<a id="vietejais-skeneris"></a>

### Atsevišķs pašreizējā skenera izmēģinājums

Ar tiem pašiem 13 pierakstiem 2026. gada 5. decembrī pārbaudījām arī vietējo pārlūkā pieejamo risinātāju. Tam izmantojām pilno Newclid likumu kopu, ieslēgtu algebru, sākumvērtību 0 un viena palīgpunkta režīmu ar ne vairāk kā četriem priekšlikumiem. Ielādei un meklēšanai paredzētas katrai 15 sekundes, atmiņai 1 024 MiB. Katru pierakstu pārbaudījām vienreiz. Saglabājām oriģinālo pierakstu un tā ievades variantu ar precīzi to pašu mērķi. Septiņos pierakstos aiz vertikālās svītras bija dotas etalona palīgkonstrukcijas, kuras izlaidām. [Mēģinājumu pilnie ieraksti, izmantotie iestatījumi un kontrolsummas](scanner.json)

Skeneris pieņēma 11 pierakstus. Visos vienpadsmit meklēšana sasniedza laika robežu. Divus pierakstus skeneris noraidīja vēl pirms meklēšanas. Vienam mērķī jāapstrādā sešu punktu atrašanās uz riņķa līnijas, otrā punktiem ir iepriekš norādītas koordinātas. I vai II līmeni nesaņēma neviens. Mērījums parāda rīka pašreizējo iespēju robežu konkrētajā datorā. Mainīti gan dzinējs, gan budžets, tāpēc salīdzinājumā ar arhīva Yuclid rezultātiem nevar nodalīt katras izmaiņas ietekmi. [Skenera ieejas un meklēšanas kods](../../../bench/scanner_solver.py)

No repozitorija saknes projekta vidē var atkārtot mērījumu jaunā datnē. Vajadzīgs Newclid uzdevumu fails `third_party/Newclid/newclid/problems_datasets/imo.txt`. Ar `--dataset` var norādīt citu šī faila atrašanās vietu. [Pārbaudes programma](../../../bench/imo_scanner.py)

```sh
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python -m bench.imo_scanner /tmp/imo-skeneris.json
```
