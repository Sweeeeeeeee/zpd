# Latvijas olimpiāžu ģeometrijas eksperimenti

Visu 18 sākotnējo konfigurāciju un abu ievades reģistru kanoniskās datnes ir mapē [completed](completed/). Sešas bieži lietotās JSONL datnes un `inputs.json` šīs mapes līmenī, kā arī divas vecākās datu adreses mapē `paired-ar` ir relatīvas saites uz tām pašām, baitu pa baitam vienādām datnēm. Atsevišķi saglabāti atšķirīgie atkārtojumu dati un diagnostika.

Skeneris katram no 65 sacensību ierakstiem meklēja pierādījumu ar 18 iestatījumiem. Sākotnēji kādā no tiem izdevās iegūt izdruku 21 ierakstam. Pēc dzinēja labojuma atkārtoja 190 neveiksmīgus mēģinājumus. Trijos iestatījumos izdevās atrisināt vienu un to pašu papildu uzdevumu, tāpēc kopējais skaits pieauga līdz 22. Vienā no sākotnēji sekmīgajiem gadījumiem datora pieraksts pieļāva 120° leņķi prasīto 60° vietā. Pēc šī ieraksta izslēgšanas sākotnējais aptvērums ir **20 no 64**, bet kopā ar labotā dzinēja atkārtojumiem — **21 no 64** sacensību ierakstiem. [Sākotnējie un labotie mēģinājumi](completed/) · [Leņķa pretpiemērs](paired-ar/context-followup/construction-audit/)

| Ko var pārbaudīt | Kur ir dati |
|---|---|
| Kuras teorēmas un palīgpunktus skeneris lietoja? | [Sekmīgās izdrukas ar mērķiem, soļiem un resursu patēriņu](domain-proofs/) · [Sākotnējie iestatījumi](../latvia-domain-plan.json) |
| Kāpēc pārējie mēģinājumi apstājās? | [Apstāšanās iemesli katram ierakstam](failure-audit/) · [Zīmējumu pārbaudes ar citām sēklām](followup_drawing_seeds/) |
| Kad palīgpunkts atvēra citu risināšanas ceļu? | [Riņķa līniju eksperimenta abu konstrukciju atkārtojumi](circle-replays.json) · [Deviņu pieņemto izmēģinājuma ievadu un priekšlikumu pārbaudes](pilot/) |
| Vai rezultātu var pārbaudīt ar citu metodi? | [Precīzu koordinātu pārbaude](exact-coordinates/) · [Cita dzinēja izmēģinājumi](yuclid-followup/) · [Sākotnējo sekmīgo gadījumu salīdzinājums](positive-crosscheck/) |

<a id="full-rule-set"></a>
<a id="auxiliary-point-search-in-the-full-rule-set"></a>

## Pilnā likumu kopa

Sākotnējo mērījumu veica 2026. gada 22. novembrī ar Newclid 3.0.1 versijā `c5ae501` un Intel Core i7-1355U procesoru. Zīmējumu un Python jaucējfunkcijas sēklas bija 0. No izvēlētajiem 80 kandidātiem tobrīd bija pieņemti 65, pieci noraidīti un desmit atlikti. Katram uzdevumam izvēlējās vienus un tos pašus 70 likumus. Meklēšanai pēc ielādes bija 60 sekundes un 2 048 MiB atmiņas. Vienā zarā varēja izmēģināt vienu palīgkonstrukciju. Kombinētajā režīmā vispirms izmēģināja 5,1 miljona parametru modeļa `mid` ieteikumus, pēc tiem — ieprogrammētos. Sākuma pierakstā jau var būt avotam papildus konstruēti punkti. [Ievades kontrolsummas](completed/original-inputs.json) · [Vēlākie lēmumi par tulkojumiem](../latvia-audit/delegated-review/)

| Algebra | Palīgpunktu meklēšana | Izdrukas | Laika robeža | Taisņu apvienošanas kļūda | Izsmelta dedukcija | Pabeigta viena līmeņa meklēšana bez izdrukas |
|---|---|---:|---:|---:|---:|---:|
| Ieslēgta | Tikai sākuma punkti | 20 | 31 | 10 | 4 | 0 |
| Ieslēgta | Ieprogrammēti ieteikumi | 20 | 35 | 10 | 0 | 0 |
| Ieslēgta | Modelis un ieprogrammēti ieteikumi | 20 | 35 | 10 | 0 | 0 |
| Izslēgta | Tikai sākuma punkti | 0 | 24 | 9 | 32 | 0 |
| Izslēgta | Ieprogrammēti ieteikumi | 0 | 55 | 9 | 0 | 1 |
| Izslēgta | Modelis un ieprogrammēti ieteikumi | 0 | 54 | 9 | 0 | 2 |

Ar ieslēgtu algebru visi trīs veidi deva izdrukas tiem pašiem 20 ierakstiem jau sākuma figūrā. Četros gadījumos, kuros dedukcija bija izsmelta, abi paplašinātie meklējumi sasniedza laika robežu. Ar izslēgtu algebru dedukciju izsmēla 32 gadījumos. No tiem 30 abos paplašinātajos meklējumos beidzās laiks. Vienā pabeidza pirmā līmeņa meklēšanu ar abiem paņēmieniem un vienā tikai ar kombinēto. Ja pakārtotais process pārtraukts laika limita dēļ, tukši skaitītāji neļauj noteikt faktiski izmēģināto punktu skaitu. No 390 mēģinājumiem 389 palaida secīgi. Laikus varēja ietekmēt arī darbu izkārtojums uz procesora kodoliem. [Kontrole bez algebras](paired-ar/original-full_no_ar-deduction.jsonl) · [Ieprogrammētie paņēmieni](full_no_ar-heuristics.jsonl) · [Kombinētā meklēšana](full_no_ar-combined.jsonl) · [Izpildes pieraksts](execution/)

<a id="removing-similarity-rules"></a>

## Ko mainīja teorēmu izvēle

Noņemot 11 ar trijstūru līdzību saistītus likumus, no 20 sākotnējām izdrukām atkārtoti ieguva 15. Trīs iepriekš sekmīgajos gadījumos izsmēla dedukciju un divos sasniedza laika robežu. Ar abām likumu kopām laiks izbeidzās 31 uzdevumā un dedukciju izsmēla četros. No desmit sākotnējām dzinēja kļūdām septiņas atkārtojās, divi mēģinājumi beidzās ar laika robežu un viens ar izsmeltu dedukciju. Septiņās no sākotnējām 20 izdrukām bija izmantots kāds izņemtais likums. Trim no šiem septiņiem uzdevumiem atrada citu pierādījumu. Divpadsmit pārējo uzdevumu izdrukas sakrita pilnībā. Vēl viena 21 soļa izdruka izmantoja vienīgi atļautos likumus, bet sākotnējā minūtē to neatrada. [Ierobežotās dedukcijas ieraksti](no_similarity-deduction.jsonl) · [Saglabātie likumi](../../ddar/configs/domains/no_similarity.json)

2022. gada 9. klases sešstūrim septiņu soļu risinājums lietoja līdzību, bet piecu soļu risinājumā izmantoja vienādību pēc malas un abiem pieleņķiem. Īsākajā ceļā vajadzīgā vienādība AE = BD jau bija iegūstama no sākuma konstrukcijas. Abas algebriskās pārejas var pamatot ar parādītajiem vienādojumiem. Pārējos divos alternatīvajos pierādījumos dažām algebriskām pārejām vajadzīgs plašāks pamatojums. Mainot zīmējuma sēklu uz 1 un 2, visos sešos atkārtojumos mainījās koordinātas, bet sakrita teksts no sākotnējiem nosacījumiem līdz izveduma beigām. Šim atkārtojumam atlasīja tikai uzdevumus ar jau zināmu alternatīvu. [Sākotnējais sešstūra pierādījums](https://zpd.aniwe.me/#proof-open-2021-22_47-grade09-p3) · [Īsākais pierādījums](https://zpd.aniwe.me/#restricted-proof-open-2021-22_47-grade09-p3) · [Visi trīs salīdzinājumi](https://zpd.aniwe.me/#alternate-proofs) · [Atkārtojumu dati](alternate-seeds.json) · [Pārbaudes programma](../../bench/latvia/restricted_seeds.py)

Abus iepriekš sekmīgos uzdevumus, kuriem ierobežotajā kopā izbeidzās laiks, atkārtoja ar 180 sekundēm. 2001./02. gada atklātās olimpiādes 10. klases 4. uzdevumā pēc 147,3 sekundēm ar ielādi ieguva sākotnējo 21 soļa izdruku. 2002./03. gada 7. klases 4. uzdevumā dedukciju izsmēla pēc 153,1 sekundes. Laika izbeigšanās pirmajā minūtē nepierādīja izņemto teorēmu nepieciešamību. [Abi atkārtojumi](restricted-budget-180.json) · [Atkārtošanas programma](../../bench/latvia/restricted_budget.py) · [Atsevišķu likumu atjaunošana](rule-addback/) · [Līdzības likuma un divu soļu labojums](sas-ratio-matching/)

Ar riņķa līniju likumiem un ieslēgtu algebru izdrukas ieguva 10, 11 un 12 ierakstiem. Ieprogrammētais paņēmiens vienā uzdevumā atrada trijstūra BCE apvilktās riņķa līnijas centru, bet `mid` citā ieteica AB viduspunktu. Abus punktus atsevišķi iedeva sākotnējās versijas dedukcijai ar izslēgtiem priekšlikumu rīkiem. Katrā gadījumā atkārtojās visa attiecīgā izdruka. Pilnajā likumu kopā abiem uzdevumiem bija arī risinājums sākuma figūrā. [Punktu izcelsme, izdrukas un iestatījumi](circle-replays.json)

Vēlreiz palaižot visus trīs riņķa līniju režīmus, 195 no 195 gadījumiem sakrita tas, vai iegūta izdruka. Visām 33 sekmīgajām izdrukām atkārtojās arī viss to teksts. Četros neveiksmīgos gadījumos atšķīrās apstāšanās iemesls. [Pilnais atkārtojums un atšķirīgie gadījumi](circle-policy-repeat/)

<a id="read-a-numbered-proof"></a>
<a id="recovered-grade-9-proof"></a>

## Ko var pārbaudīt izdrukā

Sākotnējās pilnās kopas dedukcijas 20 izdrukās ir 24 mērķi un 161 numurēts solis. Vienam uzdevumam ir no 3 līdz 21 solim, mediāna ir 7. No mērķiem, sekojot atsaucēm atpakaļ, var sasniegt visus soļus. Garākajā atkarību ķēdē ir seši soļi. Tas nenosaka īsāko iespējamo matemātisko pierādījumu. Leņķu algebras pārejas izdrukās parādās 36 reizes, attiecību pārejas 12 reizes. Likums `r82` par taisņu virzieniem lietots 25 reizes deviņos uzdevumos un vienādsānu trijstūra pamata leņķu likums `r13` — 20 reizes septiņos. [Izdrukas lasītājs](https://zpd.aniwe.me/#proof-records) · [Soļu indeksēšana](../../bench/latvia/proof_catalog.py) · [Skaitļi pa likumiem](../local-cpu/summary.json)

Visās 139 sekmīgajās vēsturiskajās palaidēs bija 318 algebrisku soļu lietojumi. No izdrukātajiem vienādojumiem tieši izriet 99. Vēl 165 var pamatot ar konstrukcijas un iepriekšējo soļu faktiem, 36 — ar papildu ģeometrisku pamatojumu. Atlikušie 18 lietojumi ir trīs apgalvojumi divos uzdevumos, kuru atsevišķiem figūras novietojumiem atrasti pretpiemēri. [Vienādojumu un pretpiemēru audits](printed-ar-audit/) · [Sākotnējo konstrukciju analīze](paired-ar/context-followup/) · [Laukumu un skalāro reizinājumu apliecinājumi](bilinear-certificates/)

Pēc sākotnējā dzinēja labojuma 2024./25. gada valsts olimpiādes 9. klases 2. uzdevumam atkārtoti izdevās pilnībā iegūt secinājumu virkni. Arī citiem ierakstiem skaidri nošķirtas dzinēja kļūdas un laika izbeigšanās. [Sākotnējais teksts](../../problems/latvia/all/national/2024-25_75/grade09/p2.md) · [Formalizācija](../../problems/latvia/geometry_translated/national/2024-25_75/grade09/p2.txt) · [Labotā dzinēja diagnostika](merge-checks.json) · [Iepriekšējie dzinēja piemēri](../../ddar/results/examples_python_full.txt) · [Pāru salīdzinājums ar algebru](paired-ar/)

<a id="does-a-second-auxiliary-level-recover-an-unproved-case"></a>

## Meklēšanas dziļums un cits dzinējs

Pieciem iepriekš neatrisinātiem riņķa līniju uzdevumiem ar laboto dzinēju salīdzināja viena un divu līmeņu meklēšanu. Nevienā no desmit mēģinājumiem izdruku neieguva. Viena līmeņa mēģinājumā 1988./89. gada valsts olimpiādes 8. klases 3. uzdevumam pietika ar deviņiem dedukcijas izsaukumiem, pārējos mēģinājumos izbeidzās laiks. Laika limita gadījumā pilnie pakārtotā procesa skaitītāji nav pieejami. Vienīgajā iepriekš paredzētajai ilgākai pārbaudei atbilstošajā gadījumā, palielinot laiku līdz 180 sekundēm, otrajā līmenī sasniedza 20 izsaukumu robežu. [Desmit mēģinājumi un atlase](depth-followup.json) · [Ilgākais atkārtojums](depth-followup-180.json)

Citā eksperimentā lietoja Yuclid. Tas izmantoja savu teorēmu kopu, un dedukcijai atvēlēja astoņas sekundes. No 43 ierakstiem, kuriem arī pēc agrākajiem labojumiem nebija izdrukas, Yuclid to ieguva 30 ierakstiem ar 29 atšķirīgiem ievades tekstiem. Pārējiem 13 tas izsmēla dedukciju. Divas atkārtotas palaides atveidoja saglabātās izdrukas. Ar precīzām koordinātām 22 no 43 ierakstiem atsevišķi pamatoja kopā 32 mērķu lietojumus. [Yuclid rezultāti](yuclid-followup/) · [Divu izdruku ierobežojumi](yuclid-followup/proof-audit.md) · [Precīzie aprēķini](exact-coordinates/)

| Nākamā pārbaude | Iegūtais rezultāts |
|---|---|
| Kādi punkti palīdzēja atlikušajos 13 uzdevumos? | Pie vienādiem viena līmeņa ierobežojumiem Geo-LM atrada divus viduspunktus un ieprogrammētā meklēšana vienu perpendikula pamatu dažādos uzdevumos. Otrs līmenis noteiktajā budžetā nepalielināja aptvērumu. [Pāru meklējumi](yuclid-proposers/) |
| Cik izšķiroša bija priekšlikumu secība? | Pārbaudīja visus 603 atšķirīgos piedāvātos viduspunktus. 16 konstrukcijas palīdzēja septiņiem uzdevumiem. Sešos no šiem septiņiem pirmā sekmīgā konstrukcija rindā bija pēc ceturtās vietas. [Visi viduspunkti un to kārtas numuri](yuclid-midpoint-sweep/) |
| Vai ar zināmu punktu pietika? | Atsevišķi kontrolēti uzdevumi pamatoja viduspunkta, paralelograma pabeigšanas un trīs viduspunktu kopuma lomu. Pēdējā gadījumā pārbaudīja visas astoņas apakškopas, un sekmīgs bija tikai viss trijnieks. [Viduspunkts](yuclid-saturation-control/) · [Paralelograms](yuclid-saturation-control/bw2022/) · [Trīs viduspunkti](yuclid-saturation-control/open2009/) |
| Ko deva tālāka konstrukciju izvēle? | Septiņiem uzdevumiem pietika ar kādu viduspunktu, citam ar apvilktās riņķa līnijas centru, vēl citam ar trim viduspunktiem. Izmantojot avotā pamatotus krustpunktus, kopā parādīja noderīgu konstrukciju 12 no 13 uzdevumiem. Piecstūrim sagatavoja orientēto laukumu apliecinājumu. Četrām atlikušajām sākuma figūrām pārbaudīja arī 497 centrus un 1 123 perpendikulu pamatus. Līdz ar 175 agrākajiem viduspunktiem šīm figūrām aptvēra visas 1 795 trīs veidu konstrukcijas. [Krustpunkti un piecstūris](yuclid-source-intersections/) · [Pārējās konstrukcijas](yuclid-remaining-families/) |
| Vai cits dzinējs spēja izmantot šo pašu konstrukciju? | Abiem vēsturiskajiem Python dzinējiem katrā no 12 uzdevumiem iedeva vienu Yuclid pārbaudītu konstrukciju. Tie neizdeva pierādījumu. Labotais dzinējs visos 12 gadījumos sasniedza 60 sekunžu robežu. [Pārbaude ar vienu un to pašu konstrukciju](python-construction-transfer/) |

<a id="replaying-the-original-python-solver-on-the-native-solutions"></a>

Salīdzinot dzinējus 42 sākotnējās vai ar zināmu punktu papildinātās ievadēs, sākotnējais Python dzinējs tikai ar Yuclid izmantotajiem likumiem ieguva divas atkārtojamas izdrukas. Pilnajā likumu kopā minūtes laikā neieguva nevienu. No 1 921 Yuclid starpsecinājuma saglabātajos Python stāvokļos bija pieejami 803. 37 ievadēs vismaz viena nepieejama secinājuma numurētie priekšnosacījumi jau bija zināmi. [Vienādi sākuma nosacījumi](native-rule-replay/) · [Soļu salīdzinājums](native-trace-frontier/) · [37 pāreju tiešās pārbaudes](frontier-rule-check/)

Sešās parastās palaidēs dedukcija sasniedza mērķi, taču soļu ieguves laikā izbeidzās laiks. Mērķu atkarību grafos atrada 18 pašatsauces. Trīs argumentu pilnu gaitu atjaunoja, izmantojot agrākos faktus, pārējo triju mērķiem sagatavoja atsevišķu ģeometrisku pamatojumu. Vēl vienā gadījumā divreiz atkārtojās apstāšanās soļu ieguves laikā. [Atsevišķo posmu laiki](historical-stage-timing/) · [Apļveida atkarības](historical-trace-cycles/) · [Atjaunotie argumenti](historical-trace-restoration/) · [Papildu gadījuma dati](matched-mapper-omissions/)

<a id="reproduce-and-check"></a>
<a id="complete-scan"></a>

## Mērījumu atkārtošana

Sākotnējai versijai izmanto `c5ae501`, labotajai — `e2cf28f`. Vidi, iestatījumus un ievadi pārbauda pēc [Latvijas eksperimenta instrukcijas](../../docs/README.md#reproduce-the-latvian-domain-scan), [jomu apraksta](../../docs/domains.md) un [labotās versijas reģistra](completed/revised-inputs.json). Komanda `python -m bench.latvia.policy_comparison` apkopo sešus pilnās kopas nosacījumus. Ar `--from-scan ORIGINAL_SCAN` [programma](../../bench/latvia/policy_comparison.py) salīdzina publicētos ierakstus ar sākotnējā skrējiena failiem. Komanda `python -m bench.latvia.restricted_deduction` pārbauda likumu kontrolsummas un atjauno salīdzinājumu pēc līdzības likumu izņemšanas.

Abu riņķa līniju palīgpunktu atkārtojumam no sākotnējās versijas mapes palaiž tālāk doto komandu. Mainīgais `ZPD_REPORT` norāda uz pašreizējās darba kopijas sakni. Tādā pašā vidē [ilgākā budžeta programma](../../bench/latvia/restricted_budget.py) pieņem publicēto datu mapi un jauna izvades faila ceļu. Agrākie ilgākā budžeta un mainītas zīmējuma sēklas atkārtojumi notika uz loģiskā procesora 6.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
PYTHONPATH="$PWD:$PWD/geo-lm" python "$ZPD_REPORT/bench/latvia/replay_circle_gains.py" "$ZPD_REPORT/results/latvia-domains/completed" /tmp/circle-replays.json
```

Dziļuma atkārtojumiem labotās versijas vidē lieto `python -m bench.latvia.depth_followup /tmp/circle-depth-repeat.json`. Garākam mērījumam lieto `python -m bench.latvia.depth_followup /tmp/circle-depth-180.json --extend results/latvia-domains/depth-followup.json`. Sākotnējās desmit palaides izmantoja loģisko procesoru 2.

Pamatmērījumu iesaiņo ar `python -m bench.latvia.finalize ORIGINAL_SCAN MERGE_RETRIES results/latvia-domains/completed`, pēc tam apkopo ar `python -m bench.publish`. Katrā JSONL rindā saglabāti sākotnējie lauki. Avota ieraksta kontrolsummai lieto `json.dumps(row, indent=2, ensure_ascii=False) + "\n"`. Kopsavilkumā visas 18 konfigurācijas sasaista pēc sacensību identifikatora. Sākotnējās izdrukas, izdrukas pēc dzinēja labojuma un izdrukas ar meklēšanā patiešām pievienotu punktu ir atsevišķi pārbaudāmas.
