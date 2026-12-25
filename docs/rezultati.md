# Ko izdevās noskaidrot ar ģeometrijas skeneri

**30 % — ar pilno teorēmu kopu un algebru skeneris atrada risinājuma soļus 19 no 64 vērtētajiem Latvijas olimpiāžu ierakstiem.** Skolotājs šos ceļus var atvērt un atlasīt pēc stundā apgūtā paņēmiena. Atsevišķā matemātiskā pārbaudē izdevās pamatot visus sākuma figūras mērķus piecos no 64 ierakstiem. Par grūtību skolēniem secinājuma vēl nav. [Meklēšanas rezultāti](../results/latvia-domains/domain-proofs/) · [Neatkarīgā mērķu pārbaude](../results/scanner-live/merku-parbaude.json) · [Atvērt skeneri](results/index.html#atlase)

## Ko skeneris atrada

Skeneris sāk ar uzdevumā dotajiem punktiem. Ja ar izvēlētajām teorēmām tas iegūst risinājuma soļus, atrastajam risinājumam piešķir **I līmeni**. Ja šajos meklējumos soļus iegūst tikai pēc viena palīgpunkta pievienošanas, piešķir **II līmeni**. Ja budžeta robežās soļus neiegūst, līmenis paliek **nenoteikts**. Tā var notikt gan tad, ja pietrūkst kādas teorēmas, gan tad, ja izbeidzas laiks vai programma nespēj izdrukāt atrastos soļus. [Līmeņa noteikšanas kods](../bench/latvia/scanner_records.py) · [Meklēšanas apstākļi](../results/latvia-domain-plan.json)

No 80 atlasītiem Latvijas olimpiāžu ierakstiem 65 pieņēma eksperimentam. Katru pārbaudīja ar trim teorēmu kopām, ar algebru un bez tās, un ar trim palīgpunktu piedāvāšanas veidiem. Kopā saglabāti 1 170 mēģinājumi. Vēlāk vienā ievadē atklāja būtisku kļūdu. Pierakstītais leņķa nosacījums pieļāva arī figūras novietojumu, kurā mērķa sakarības vairs nebija spēkā. Zemāk šī ievade visur izslēgta. Palika 64 sacensību ieraksti, to skaitā divi dažādu gadu ieraksti ar vienu un to pašu uzdevumu. Tādēļ tie atbilst 63 dažādiem datoram dotajiem pierakstiem. [Sākotnējie mēģinājumi](../results/latvia-domains/completed/) · [Leņķa pretpiemērs](../results/latvia-domains/paired-ar/context-followup/construction-audit/)

| Atļautās teorēmas, ieslēdzot algebru | I līmenis | II līmenis | Nenoteikts | Kopā |
|---|---:|---:|---:|---:|
| Pilnā teorēmu kopa | 19 | 0 | 45 | 64 |
| Kopa bez daļas trijstūru līdzības likumu | 15 | 0 | 49 | 64 |
| Riņķa līniju un leņķu likumi | 9 | 2 | 53 | 64 |

Katram ierakstam tabulā ņemts zemākais līmenis, kas novērots attiecīgajā teorēmu kopā. To meklēja trīs veidos — sākuma figūrā, ar ieprogrammētiem palīgpunktu ieteikumiem un ar šiem pašiem ieteikumiem kopā ar apmācīto modeli. Ar riņķa līniju un leņķu likumiem septītās klases uzdevumā noderēja ieprogrammēts ieteikums atzīmēt trijstūra apvilktās riņķa līnijas centru. Desmitās klases uzdevumā noderēja modeļa ieteiktais hordas viduspunkts. Ar pilno teorēmu kopu abos gadījumos programma atrada soļus jau sākuma figūrā. Savukārt vienam citam uzdevumam soļus ieguva tieši ar šaurāko likumu kopu, kamēr ar pilno kopu beidzās laiks. [Izvedumi un salīdzinājums pa ierakstiem](../results/latvia-domains/domain-proofs/) · [Atkārtojums ar abiem palīgpunktiem](../results/latvia-domains/circle-replays.json)

Šajā pārbaudē abiem II līmeņa uzdevumiem meklēšanu sāka vēlreiz no uzdevuma sākotnējā pieraksta. Programma pati no jauna atrada abus palīgpunktus un ieguva tās pašas soļu virknes. Kontroles meklējumā ar pilno teorēmu kopu desmitās klases uzdevumam atkārtojās I līmenis, bet septītās klases uzdevumam beidzās 60 sekundes. Šos astoņus mēģinājumus izpildīja divreiz. Abās sērijās iznākumi sakrita, arī septītās klases uzdevuma laika ierobežojums. [Abu atkārtojumu dati un izdrukas](../results/scanner-live/paligpunktu-atkartojums.json)

## Kā rezultātu var izmantot

Skolotājs, kas meklē uzdevumu par leņķiem riņķa līnijā, var izvēlēties šo tēmu un atļaut tikai leņķu algebru. Sešiem Latvijas olimpiāžu ierakstiem ir saglabāts risinājums, kura soļi atbilst šai izvēlei. Atļaujot arī garumu attiecību algebru, klāt nāk vēl pieci. Skeneris parāda gan pašu uzdevumu, gan tajā izmantotās teorēmas. Šo atlasi var atkārtot no saglabātajiem soļiem bez jaunas meklēšanas. [Atvērt šo atlasi](https://zpd.aniwe.me/?tema=circle_angle_method&algebra=angles&atlase=tikai#atlase)

Vienam uzdevumam var būt vairāki atrasti ceļi. No 20 ierakstiem, kuriem sākotnējos režīmos ieguva soļus, 16 visos saglabātajos ceļos parādījās viena un tā pati paņēmienu kopa. Trīs ierakstos parādījās divas dažādas kopas, vienā — trīs. Tas dod iespēju izvēlēties arī uzdevumu divu risināšanas paņēmienu salīdzināšanai. Aprēķinā katru likumu un katru algebras veidu kopā ieskaita vienreiz. Biežumu un atkārtojumus konkrētajā risinājumā skeneris rāda atsevišķi. [Kā aprēķina raksturojumu](apraksts.md)

## Ko parāda hordas viduspunkta piemērs

Dotajā šaurleņķu trijstūrī ABC augstumi krustojas punktā H. Jāpierāda, ka ap trijstūriem ABC un ABH apvilktajām riņķa līnijām ir vienādi rādiusi. Abas riņķa līnijas iet caur A un B. Strādājot ar riņķa līniju un leņķu likumiem, modelis `mid` ieteica atzīmēt kopīgās hordas AB viduspunktu. Tad Newclid izdrukāja 16 soļus līdz rādiusu vienādībai. Ievadot šo pašu punktu jau sākumā, programma atkārtoja izvedumu. Tā redzams, kurā meklēšanas brīdī modeļa ieteikums palīdzēja. [Olimpiādes uzdevums](../problems/latvia/geometry/school/1999-00_50/grade10/p4.md) · [Zīmējums un soļi](results/index.html#hordas-viduspunkts)

Šī paša apgalvojuma patiesumu var pārbaudīt neatkarīgi. Izvēloties A = (0, 0) un B = (1, 0), koordinātu aprēķins abiem centriem dod vienu un to pašu horizontālo koordinātu ½. To vertikālās koordinātas ir pretējas, tāpēc abi centri atrodas vienādā attālumā no A. Aprēķinā C koordinātas ir mainīgi lielumi. Secinājums attiecas uz katru dotajiem nosacījumiem atbilstošo trijstūri. Tas pamato uzdevuma atbildi ar citu metodi. Atsevišķi vēl jāvērtē katrs Newclid izdrukātais solis. [No koordinātām iegūtās sakarības](../results/scanner-live/merku-parbaude.json)

## Cik daudz var pārbaudīt ar vietējo rīku

Vietējā skenera lapā var atvērt arhīva izvedumus vai ievadīt savu uzdevumu. Vietējā meklēšana izmanto ieprogrammētus palīgpunktu ieteikumus un 15 sekunžu budžetu. Ar tiem tā atkārtoja sešus I līmeņa gadījumus un vienu II līmeņa gadījumu no vienpadsmit riņķa līniju un leņķu jomā atrastajiem. Saglabātajā mērījumā nevienam no šiem septiņiem izvedumiem atsevišķais pārbaudītājs nespēja pamatot visu izdrukāto soļu virkni. Arhīvs rāda, kuri soļi iegūti, un ļauj pārbaudīt konkrētu atradumu. [Vietējās meklēšanas iznākumi](../results/scanner-live/README.md#lv65)

Šajā pārskatīšanā izmēģināja arī ātru atsevišķu pārbaudi. Katrā no 64 ierakstiem pārbaudīja visus apgalvojumus par sākuma figūru. Vienā uzdevumā var būt vairāki apgalvojumi, un uzdevumu ieskaitīja tikai tad, ja pārbaudītājs pamatoja tos visus. Programmai atļāva šaurleņķu trijstūra pierakstu, jo ģeometriska identitāte, kas pierādīta visiem nedeģenerētiem trijstūriem, ir spēkā arī šaurleņķu trijstūros, ja prasītās konstrukcijas ir definētas. Pārbaudītājs pamatoja astoņus apgalvojumus piecos ierakstos. Pārējo 59 ierakstu konstrukcijas vai mērķi pārsniedza tā iespējas. Šis ir atsevišķs mērījums ar koordinātām vai vienādu attālumu sakarībām. To nepieskaita iepriekšējās tabulas I un II līmenim. [Visi ievades ieraksti, iznākumi un precīzie aprēķini](../results/scanner-live/merku-parbaude.json) · [Atkārtošanas programma](../bench/latvia/certificate_coverage.py)

## Cik resursu vajadzēja publiskajam skenerim

Pārbaudot vietni, iesniedza divas jaunas konstrukcijas. Abām skeneris pamatoja mērķi ar precīzām koordinātām un atsevišķi pārbaudīja izdrukāto soli. Rādiusu vienādībai atbildi saņēma 3,64 sekundēs, viduspunkta nogriežņu vienādībai 2,23 sekundēs. Abos gadījumos pati simboliskā meklēšana aizņēma mazāk par sekundi un izmantoja ap 99 MiB atmiņas. Kopējā gaidīšanas laikā ietilpst arī neatkarīgā pārbaude un tīkla pieprasījums. Šie divi vietnes darbības mērījumi ir atsevišķi no olimpiāžu uzdevumu izlases. [Ievades, izdrukātie soļi un resursu mērījumi](../results/scanner-live/vietnes-parbaude.json)

## Ko var secināt par skolēnu grūtībām

Sešos starptautiskās matemātikas olimpiādes (IMO) uzdevumu pāros abus uzdevumus risināja vieni un tie paši dalībnieki. Piemēram, 2008. gadā pirmajā uzdevumā vidēji ieguva 4,98 punktus no septiņiem, sestajā tikai 0,26. Tomēr vietējais skeneris abiem atstāja nenoteiktu līmeni. Tas nespēja izvēlēties vieglāko arī pārējos piecos pāros. Tāpēc no šiem datiem nevar aprēķināt, cik bieži I un II līmenis pareizi paredz skolēnu rezultātus. [Dalībnieku rezultāti](https://www.imo-official.org/results/individual/year/2008/) · [Punktu diagramma un salīdzināšanas metode](../results/local-cpu/imo/score-comparison.md)

| Paņēmiens vieglākā uzdevuma izvēlei | Sakrita ar punktu secību | Pretēja secība | Bez prognozes |
|---|---:|---:|---:|
| Vietējā skenera I un II līmenis | 0 | 0 | 6 |
| Atsevišķais risinātājs Yuclid ieguva soļus tikai vienam no abiem | 3 | 0 | 3 |
| Yuclid, vienādu panākumu gadījumā dodot priekšroku īsākam izvedumam | 3 | 1 | 2 |
| Līdz mērķī nosauktajiem punktiem vajadzīga īsāka konstrukciju ķēde | 3 | 3 | 0 |
| Uzdevums attiecīgās olimpiādes dienā dots agrāk | 6 | 0 | 0 |

Latvijas Universitātes neklātienes nodarbību materiālos salīdzināja astoņus uzdevumus no diviem mājasdarbiem. Ar īsāku konstrukciju ķēdi vieglāko uzdevumu uzminēja desmit no divpadsmit pāriem, divi palika neizšķirti. Agrākais uzdevums ar punktu secību sakrita visos divpadsmit. Vietējam skenerim visos astoņos uzdevumos beidzās meklēšanas laiks, lai gan vienu no tiem pilnībā atrisināja 13 no 15 skolēniem. Katrā mājasdarbā tos pašus četrus uzdevumus izmanto vairākos pāros. Skolēni arī drīkstēja iesniegt tikai daļu risinājumu. [Latvijas mājasdarbu punkti un skenera mēģinājumi](../results/latvia-audit/official-scores/nnv-2025-round5/)

## Kas pieder projektam un kas vēl jāpārbauda

AlphaGeometry deva ideju mainīt secināšanu ar palīgkonstrukcijas meklēšanu. Newclid nodrošināja ģeometrijas dzinēju, GenesisGeo — sintētiskos apmācības piemērus, un LU A. Liepas Neklātienes matemātikas skola publicēja izmantotos Latvijas uzdevumus. Projektā savienoja šīs daļas, izveidoja vadāmas teorēmu kopas, apmācīja savus Geo-LM palīgpunktu modeļus, sagatavoja ievades un salīdzināja risināšanas paņēmienus. Dokumentētie mērījumi ļauj pārbaudīt, ko dara programmatūra. Raksturojot personisko ieguldījumu, atsevišķi jānorāda paša autora un izmantoto MI rīku darbs. [Pirmavoti](atsauces.md) · [Apmācības pārskats un mērījumi](apmaciba.md) · [Uzdevumu sagatavošana un pārbaude](translation_guide.md)

## Pārbaudes pēc izstrādes

Avotos pārskatītajā izlasē pieņēma 16 no 20 Latvijas uzdevumu kopumiem un astoņus no desmit ASV kopumiem. Abi sākotnējie režīmi apstiprināja tos pašus trīs Latvijas kopumus. Atsevišķā dedukcijas pārbaudē līdz trim no 15 sekundēm izmantoja soļu atgūšanai. Apstiprināto Latvijas kopumu skaits pieauga līdz pieciem, ASV izlasē palika nulle. [Mērījuma apraksts](../results/difficulty/dec23/scanner-budget-analysis.md)

Atsevišķā JGEXDiv salīdzinājumā pārbaudīja 83 ievades ar vienādām sākuma figūrām. Parastā dedukcijā apstiprināja 29 ievades, ar soļu atgūšanu 30. Visi 30 atšķirīgie pierādījumi atkārtoti izturēja pārbaudi. Šis salīdzinājums attiecas uz soļu atgūšanu. [Dati un pārbaudes komandas](../results/difficulty/dec25/)

Nevienā no 63 modeļu pārbaudēm netika ieteikti 49 no 1479 viena punkta paraugiem un 132 no 504 vairāku punktu paraugiem. Atlasi pēc parauga sakritības var izmantot, lai noteiktu, kuras konstrukcijas modelim ir grūti atkārtot. Par skolēna grūtībām spriež pēc atsevišķiem punktu datiem. [Modeļu mērījumi](../results/difficulty/dec23/) · [Punktu prognoze](../results/difficulty/dec23/imo-score-prediction.md) · [ZPD materiāli](../zpd_darbs/README.md)
