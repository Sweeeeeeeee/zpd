# Kā skenēt jaunu ģeometrijas uzdevumu

Vietējā skenera lapā var ievadīt figūras konstrukciju JGEX pierakstā un pārbaudāmo mērķi. Newclid mēģina to pierādīt ar izvēlētajām teorēmām. Var izmantot sākuma punktus vien vai atļaut, lai skeneris meklē vienu papildu punktu. Abos režīmos lietotājs izvēlas arī algebras iestatījumu. Lapā redzama ievade, mērķis, laiks un meklēšanas rezultāts.

Publiskajā vietnē pārbaudītas arī divas jaunas ievades. Reģistrā ir nosūtītās konstrukcijas, numurēto soļu pārbaude, koordinātu pamatojums un atsevišķi mērīts meklēšanas laiks, atmiņa un kopējais atbildes laiks. [2026. gada 5. decembra vietnes pārbaude](vietnes-parbaude.json)

## Palaišana

Linux vidē aktivizē projekta Python vidi un no repozitorija saknes palaiž vietējo serveri.

```sh
python -m bench.scanner_server
```

Pārlūkā atver `http://127.0.0.1:8765/#scanner` un izvēlas **Pierādījuma meklēšana**. Serveris darbojas šajā datorā un vienlaikus apstrādā vienu risinātāja pieprasījumu. Atverot HTML failu tieši, var pārbaudīt viduspunktus, aplūkot pretpiemērus un lasīt arhivētos meklējumus. [Vides sagatavošana](../../docs/README.md) · [Skenera lapa](../../docs/results/index.html#scanner)

Lai izmēģinātu riņķa līnijas rādiusu vienādību, izvēlas **Riņķa līniju likumi**, izslēdz algebru un ievada konstrukciju.

```text
ivy oak elm = triangle ivy oak elm;
hub = circle hub ivy oak elm
? cong hub ivy hub elm
```

Šeit `hub` ir trijstūra apvilktās riņķa līnijas centrs. DD-AR norāda likumu `r72`. Soļu pārbaudītājs pārliecinās, ka centrs un abi rādiusi atbilst ievadei. Koordinātu pārbaudītājs atsevišķi pamato abu garumu kvadrātu vienādību visiem trijstūriem, kuru virsotnes nav uz vienas taisnes.

## Atrastā risinājuma līmenis

I līmenis nozīmē, ka izdruka iegūta dotajā figūrā. II līmenis nozīmē, ka izdrukā izmantots viens meklēšanā pievienots punkts. Ja izdrukas nav, līmenis paliek nenoteikts. Vietējā meklēšanā līmenis raksturo šo vienu mēģinājumu. Arhīvā redzams zemākais novērotais līmenis vienam uzdevumam visos trīs izvēlētās jomas un algebras iestatījuma mēģinājumos. To, vai visi soļi matemātiski pamatoti, norāda atsevišķais pārbaudes rezultāts.

[![Sešstūra zīmējums un izceltie trijstūri arhīva piemēra soļu skatā](sessturis.png)](../../docs/results/index.html#sessturis)

## Rezultātu lasīšana

| Apzīmējums lapā | Ko pārbaudīja |
|---|---|
| Pierādīts | Atsevišķi pamatots sākotnējais mērķis un no dotajiem nosacījumiem atkārtoti pārbaudīts katrs numurētais solis. Pašlaik soļu pārbaudītājs atpazīst viduspunkta likumus `r51`, `r54`, `r55` un `r56`, riņķa līnijas rādiusu likumu `r72` un no norādītajām premisām izrietošas skaitlisku garumu attiecību ķēdes. Saglabātie vēsturiskie iznākumi attiecas uz katrā mērījumā lietoto pārbaudītāja versiju. |
| Pierādīts izvēlētajās robežās | Papildus matemātiskajai pārbaudei izpildās prasības par atļautajiem likumiem, palīgpunktu un dedukcijas izsaukumu skaitu, laiku, CPU un atmiņu. To, cik viegls uzdevums ir skolēnam, jāvērtē atsevišķi. |
| Iegūti risinājuma soļi | Newclid saglabāja izvedumu. Atsevišķi norādīts, vai sākotnējam mērķim ir neatkarīgs pamatojums. Algebriskas pārejas un soļi ar palīgpunktiem var palikt nepārbaudīti. |
| Mērķis sasniegts, soļu pieraksts nav pieejams | Pēc dedukcijas saglabājās mērķis un konstrukciju ceļš. Pierādījuma soļu iegūšana apstājās. |
| Pretpiemērs | Bezsaistes pārbaudītājs parāda precīzas koordinātas, ar kurām atbalstītā konstrukcija izpildās, bet mērķa sakarība nav spēkā. |

Rīku ielādei un meklēšanai paredzētas pa 15 sekundēm. Procesora laika robeža ir 25 sekundes, visa risinātāja procesu koka atmiņas robeža — 1 024 MiB. Dedukciju sākotnējā figūrā izsauc vienreiz. Viena palīgpunkta režīms ļauj izmēģināt līdz četriem priekšlikumiem, tātad kopā ar sākotnējo figūru — līdz pieciem dedukcijas izsaukumiem. Neatkarīgajam simboliskajam aprēķinam ir vēl sešas sekundes.

Koordinātu pārbaude sākas ar nogriezni, trijstūri vai četrstūri. Tā pieņem arī ievadi, kurā trijstūris norādīts kā šaurleņķu trijstūris. Šajā gadījumā identitāti pamato visiem nedeģenerētiem trijstūriem, kuriem dotās konstrukcijas eksistē. Var pievienot līdz deviņiem brīviem punktiem, viduspunktiem, apvilktās riņķa līnijas centriem, perpendikulu pamatiem vai ortocentriem. Atbalstītie mērķi ir punktu atrašanās uz vienas taisnes, paralelitāte, perpendikularitāte, vienādi garumi un viduspunkts. Vidusperpendikula pārbaudei ir atsevišķa identitāte, ja dota viduspunkta konstrukcija un savstarpēji vienādu rādiusu virkne. Katram simboliskajam pamatojumam norādīti nepieciešamie figūras nosacījumi. Ja izdrukā ir punktu koordinātas, soļu skatā var aplūkot sākuma figūru, pievienoto punktu un katra soļa priekšnosacījumus. Zīmējuma izcelšana nemaina soļa pārbaudes rezultātu.

## Vietējā skenera mērījumi

<a id="lv65"></a>

### Vietējā un arhīva skenera salīdzinājums

2026. gada 5. decembrī pārbaudījām, vai pārlūkā pieejamā meklēšana atrod tos pašus līmeņus, kurus iepriekš ieguva pētījuma eksperimentā. Abos gadījumos atļāva riņķa līniju un leņķu likumus ar algebru. Arhīvā redzams labākais līmenis no trim 60 sekunžu meklējumiem, tostarp meklējuma ar modeļa ieteikumiem. Vietējais skeneris vispirms mēģināja iegūt izvedumu dotajā figūrā, pēc tam drīkstēja izmēģināt līdz četriem ieprogrammēto paņēmienu piedāvātiem palīgpunktiem. Meklēšanai kopā bija 15 sekundes. Sākotnēji bija 65 sacensību ieraksti un 64 dažādas ievades, jo viens uzdevums atkārtojās. Aprēķinā izslēdzot kļūdaino leņķa pierakstu, tabulā paliek 64 sacensību ieraksti. Visi sākotnējie mērījumi ir saglabāti. [Visi mēģinājumi, ievades un programmas versijas](latvijas-limeni.json)

| Arhīva līmenis | Vietējais I | Vietējais II | Vietējais nenoteikts |
|---|---:|---:|---:|
| I (9 ieraksti) | 6 | 0 | 3 |
| II (2 ieraksti) | 0 | 1 | 1 |
| Nenoteikts (53 ieraksti) | 0 | 0 | 53 |

Sākotnējā datnē saglabāti visi 65 ieraksti. Izslēgtais 60° leņķa pieraksts arhīvā bija saņēmis I līmeni, bet vietējā meklēšanā palika bez līmeņa. Tabulā un turpmākajos skaitļos izmantoti pārējie 64 ieraksti. [Ievades pretpiemērs](../latvia-domains/paired-ar/context-followup/construction-audit/)

Skeneris atkārtoja septiņus arhīvā atrastos līmeņus. II līmeņa piemērs bija 7. klases uzdevums, kurā palīdzēja trijstūra BCE apvilktās riņķa līnijas centrs. Līdz 10. klases uzdevuma risinājumam ar malas viduspunktu vietējā meklēšana nenonāca. No 57 ierakstiem bez līmeņa 34 beidzās laiks, 15 ievadēs bija vairāki vienlaikus pierādāmi mērķi, četros apstājās soļu izdrukas iegūšana un četros meklēšana beidzās bez risinājuma. Neatkarīgā koordinātu pārbaude pamatoja divu uzdevumu mērķus. Vienā no tiem skeneris ieguva II līmeņa izvedumu, otrā beidzās meklēšanas laiks. Visu soļu atkārtota pārbaude neizdevās nevienam no septiņiem izvedumiem. Šie mērījumi raksturo jau izmantotos Latvijas uzdevumus. [Pārbaudei rezervētās grupas](../scanner-evaluation/)

Saglabāto tabulu var pārrēķināt ar pirmo komandu. Otrā atkārto visus meklējumus un saglabā rezultātus jaunā datnē.

```sh
python -m bench.latvia.live_levels --summary results/scanner-live/latvijas-limeni.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0 python -m bench.latvia.live_levels /tmp/latvijas-atkartojums.json
```

### Visu ievadē prasīto apgalvojumu neatkarīga pārbaude

Atsevišķi no vēsturiskās meklēšanas pārbaudīja pašu mērķu patiesumu. Salīdzinājumā izmantoja iesaldētās ievades un atmeta vienu pierakstu, kuram jau zināms pretpiemērs. No 64 atlikušajiem sacensību ierakstiem bija 63 dažādi pieraksti un kopā 82 mērķu gadījumi. Vairāku mērķu ievadē pārbaudīja katru mērķi atsevišķi ar tiem pašiem sākuma nosacījumiem. Secinājumus nepievienoja nākamā mērķa nosacījumiem. Nezināmu konstrukciju neuzskatīja par pārbaudītu.

Precīzu pamatojumu ieguva astoņiem mērķiem, kas aptver visus piecu ierakstu apgalvojumus. Atlikušie 74 bija ārpus šī pārbaudītāja atbalstītās ģeometrijas. Diviem no šiem pieciem ierakstiem noderēja pievienotais šaurleņķu trijstūra ievades atbalsts. 1987./88. gada 7. klases uzdevumā jau ieviestā koordinātu metode pamatoja abas paralēlo malu pāru sakarības, savukārt sākotnējā pārlūka saskarne vairāku mērķu pieprasījumu noraidīja pirms meklēšanas. Šie skaitļi raksturo atsevišķo pārbaudītāju un pašu uzdevumu apgalvojumus. [Mērījumi, avotu kontrolsummas un iegūtās identitātes](merku-parbaude.json) · [Olimpiādes paralelograma uzdevums](../../problems/latvia/geometry/regional/1987-88_38/grade07/p2.md)

Lai atkārtotu aprēķinu no repozitorija saknes projekta Python vidē:

```sh
python -m bench.latvia.certificate_coverage /tmp/zpd-merku-atkartojums.json
cmp /tmp/zpd-merku-atkartojums.json results/scanner-live/merku-parbaude.json
```

### Vai meklēšana no jauna atrod abus palīgpunktus?

Atkārtoja abus arhīva II līmeņa piemērus četros režīmos. Katru reizi programma saņēma sākotnējo uzdevumu bez papildu punkta. Izmantoja iesaldētās konfigurācijas, to pašu modeļa svaru datni un 60 sekunžu meklēšanas robežu. Tabulas pirmās trīs kolonnas rāda rezultātus ar riņķa līniju un leņķu likumiem un ieslēgtu algebru. Ceturtajā atļāva pilno teorēmu kopu. [Abas astoņu mēģinājumu sērijas, soļi, laiki, programmas versijas un ievades kontrolsummas](paligpunktu-atkartojums.json)

| Uzdevums | Sākuma figūra | Ar ieprogrammētiem ieteikumiem | Pievienojot modeli | Sākuma figūra ar pilno teorēmu kopu |
|---|---|---|---|---|
| 7. klase, 2002./03. g. | Nenoteikts | II, apvilktās riņķa līnijas centrs | II, tas pats ieprogrammētais ieteikums | Nenoteikts, beidzās laiks |
| 10. klase, 1999./2000. g. | Nenoteikts | Nenoteikts | II, modeļa ieteiktais hordas viduspunkts | I |

Visos četros mēģinājumos, kuros ieguva soļus, izdruka sakrita ar attiecīgā arhīva mēģinājuma izdruku. Ar pilno teorēmu kopu arhīvā abiem uzdevumiem bija I līmenis. Septītās klases piemērā šajā palaišanā laiks izbeidzās. Otrreiz izpildot zemāk norādīto komandu ar tām pašām ievadēm, visos astoņos mēģinājumos atkārtojās tie paši iznākumi, sekmīgo mēģinājumu soļu virknes un neveiksmju iemesli. Arhīva meklējums sākuma figūrā ar pilno teorēmu kopu aizņēma 34,2 sekundes. Abās jaunajās palaišanās ar ielādi pagāja 63,1 un 62,8 sekundes. Ievades, konfigurācijas, modeļa svari un pakotņu versijas sakrita ar arhīvu. Četru programmas pirmkoda datņu kontrolsummas bija mainījušās, arī `ddar/engine.py` un `pipeline/solve.py`. No šiem mērījumiem nevar noteikt laika atšķirības cēloni. Abas sērijas reģistrētas vienā datnē, otrā atrodas laukā `verification_repeat`. Šie divi uzdevumi bija atlasīti tieši tāpēc, ka tajos iepriekš palīdzēja palīgpunkts. No šīs pārbaudes nevar aprēķināt, cik bieži meklēšana palīdz jaunā uzdevumu kopā.

```sh
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m bench.latvia.replay_circle_gains results/latvia-domains/completed /tmp/paligpunkti.json --fresh-search
```

### Atsevišķu uzdevumu tuvplāni

2026. gada 2. decembrī pārlūkā Chrome iesniedza četras jaunas konstrukcijas. Pēc atstarpju un punktu nosaukumu vienādošanas tās atšķīrās no visām 65 eksperimenta ievadēm. Vienā gadījumā ar riņķa līniju likumiem un izslēgtu algebru atkārtoja visu pierādījumu. Vēl divos gadījumos saglabājās soļi un koordinātu pārbaude apstiprināja mērķi. Ceturtajā gadījumā Newclid neizdevās uzbūvēt savu skaitlisko zīmējumu ar pieprasīto taisnā leņķa mērķi. Šāds meklēšanas iznākums pats par sevi nepamato apgalvojuma aplamību. [Pieprasījumi, izdrukas, koordinātas un laiki](browser-runs.json)

2002./03. gada atklātās olimpiādes 7. klases 4. uzdevumā ar riņķa līniju likumiem dedukcija sākotnējā figūrā apstājās pēc 3,291 sekundes. Viena palīgpunkta meklēšana ar to pašu ievadi un budžetu piedāvāja trijstūra BCE apvilktās riņķa līnijas centru un ieguva izvedumu 4,706 sekundēs. Abos laikos iekļauta ielāde. No konstrukcijas izriet, ka E ir vienādā attālumā no B un C. Tādēļ taisne no E caur BC viduspunktu ir perpendikulāra BC. Šis neatkarīgais pamatojums ir spēkā abos variantos. [Abu meklējumu ieraksti](paired-auxiliary.json)

2015./16. gada skolas olimpiādes 7. klases 2. uzdevumā risinātājs sākotnējā figūrā sasniedza mērķi. Laiks izbeidzās, kad programma mēģināja iegūt soļu secību. To ļāva atšķirt pēc dedukcijas saglabātais starpiznākums. [Mēģinājuma dati](extraction-stop.json)

Bezsaistes piemērā **Vienādas malas vienā zīmējumā** abos zīmējumos izpildās sākotnējais trijstūra nosacījums. Izvēloties A = (0, 0), B = (4, 0) un C = (0, 4), starpība AB² − AC² ir nulle. Izvēloties C = (5, 3), tā ir −18. Otrais zīmējums parāda, kāpēc ar pirmo zīmējumu vien apgalvojumu par visiem trijstūriem nevar pamatot.
