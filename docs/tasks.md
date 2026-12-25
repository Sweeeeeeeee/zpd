# Skenera pārbaudes stāvoklis

**Soļu atgūšana.** Atsevišķā 15 sekunžu dedukcijas pārbaudē apstiprināja piecus Latvijas kopumus, ASV izlasē nevienu. Ārējā JGEXDiv izlasē viena kodola salīdzinājums deva 29/83 bez soļu atgūšanas un 30/83 ar to. [Pārskatītie uzdevumi](../results/difficulty/dec23/scanner-budget-analysis.md) · [JGEXDiv](../results/difficulty/dec25/)

## Sākotnējais politiku salīdzinājums

Avotos pārskatītajā izlasē abām meklēšanas politikām ir vienādi rezultāti. Pārbaudīti trīs no 20 Latvijas uzdevumu kopumiem un neviens no desmit ASV kopumiem. No sākotnēji atlasītajiem 30 kopumiem 24 atbilda ievades kritērijiem un kopā deva 26 formālos mērķus. [Nosacījumi, izslēgšanas iemesli un pāru mērījumi](../results/scanner-evaluation/dec17-reviewed/)

- Pārbaudot izdrukas vēlreiz, saglabā tās pašas ievades un pierādījumu tekstu. Meklēšanas atkārtojums atbild uz citu jautājumu. [Pierādījumu pārbaudes rezultāti](../results/difficulty/dec19/#independent-proof-verification)
- Dalībnieku punktu salīdzinājumā lieto kopīgu dalībnieku sastāvu, atsevišķi uzskaitot saites starp pāriem, vienādus vērtējumus un skenera atturēšanos. Visa uzdevuma grūtību neraksturo tikai viena atrastā ceļa paņēmienu vai palīgpunktu skaits. [Grūtības mērījumi](../zpd_darbs/atskaites/tehniskais-parskats.md#measuring-difficulty-for-humans)
- Pirms iesniegšanas salīdzini secinājumus ar saglabāto metodiku, pārbaudi saites un sakārto izmantoto darba kopiju. [Materiālu rādītājs](../zpd_darbs/README.md) · [Nodošanas pārbaude](../zpd_darbs/atskaites/nodosanas-parbaude.md)

<details>
<summary>Sākotnējais plāns pirms 17. decembra mērījuma</summary>

Skeneris jau ļauj atlasīt uzdevumus pēc atļautajām teorēmām un apskatīt atrastos izvedumus. Turpinājumā pārbaudīs, cik bieži tas jaunā uzdevumā ar īsu gaidīšanas laiku atrod risinājumu, kura soļus var arī neatkarīgi pārbaudīt. 2. decembrī šim nolūkam atlasīja 20 Latvijas un 10 ASV matemātikas olimpiādes (USAMO) uzdevumu grupas. Pāru mērījumu šajās izlasēs vēl nav. [Dalījums un iepriekš noteiktie vērtēšanas nosacījumi](../results/scanner-evaluation/)

## Kas jau sagatavots

Krājuma skenerī pieejami trīs vēsturiskie likumu komplekti, 20 šaurākas teorēmu kopas un četras algebras izvēles. Pārlūka prezentācijā var parādīt šo atlasi, izvēlētā ceļa paņēmienus un darba rezultātu. Atkārtotiem apmācības mēģinājumiem citā datorā sagatavoti aparatūras profili ar pārbaudāmu iestatījumu priekšskatījumu. Tīrā Python vidē pārbaudīta privātās CPU vides uzstādīšana un izvēle iziet pirms apmācības sākuma. [Krājuma atlase](results/index.html#atlase) · [Prezentācija](results/prezentacija/index.html) · [Apmācības instrukcija](apmacibas-palaisana.md)

Jaunajai izlasei visi 20 Latvijas teksti salīdzināti ar 19 oriģināliem avota dokumentiem. Ir 12 formālās ievades melnraksti un pie katra pārējā ieraksta norādīts, kas vēl jāatrisina. Atrasts viens uzdevums, kura teorēma jau izmantota izstrādes piemērā. Salīdzinot visus desmit USAMO pierakstus ar uzdevumu tekstiem, astoņos atrada tajos vārdā nenosauktus punktus. Pieciem ir koriģēts melnraksts un pārskatītajai versijai piesaistīta punktu novietojumu pārbaude. Uz šīm izlasēm rezultātu mērījumi nav veikti. [Avoti, ievades un atklātās neatbilstības](../results/scanner-evaluation/README.md#ievadu-sagatavošanas-rezultāts)

Viena uzdevuma skeneris var neatkarīgi pārbaudīt arī ierobežotu attiecību algebras soli. No tieši norādītajām nogriežņu garumu vienādībām un skaitliskām attiecībām tas ar precīziem daļskaitļiem savieno abus secinājumā nosauktos nogriežņus. Ja iztrūkst saite vai pielikumā ir cits pamatojums, pārbaudītājs atstāj soli neapstiprinātu. Leņķu algebras un vispārīgu četru nogriežņu attiecību pierādījumi vēl jāpaplašina. [Neatkarīgā soļu pārbaude](../bench/scanner_replay.py)

Sagatavota arī pabeigtu pāru analīze. Tā saskaita jauniegūtos un zaudētos pierādījumus, saglabā nepilnus pārus un ļauj viena uzdevuma vairākus mērķus vērtēt kopā. To var lietot pēc autora veiktās pārbaudes. [Komandas un rezultātu nolasīšana](../results/scanner-evaluation/README.md#kā-autoram-analizēt-savu-izmēģinājumu)

## Darbi pirms mērījuma un pēc tā

| Posms | Kas vēl jāizdara | Kā pārbaudīt |
|---|---|---|
| Sākotnējie nosacījumi | Visām 12 Latvijas skicēm pārskatīti novietojumi un mērķi, trijās precizēta punktu secība, vienā izlabota kvadrāta zīmējuma orientācija. Pārbaudīt labotās konstrukcijas, izpildīt katras skices atlikušās pārbaudes, pabeigt septiņu atklāto ievades jautājumu izskatīšanu un atsevišķi uzskaitīt zināmo pārklāšanos. ASV izlasē pārbaudīt piecu skiču saglabātās figūras ar reģistrētajiem avota nosacījumiem, pārējos ievados precizēt mērķus un abiem režīmiem vienādi pieejamos punktus. | Saglabāt sākotnējo sarakstu, pieņemto ievadu kontrolsummas un katra izslēgtā uzdevuma iemeslu. |
| Pierādījuma pārbaude | Paplašināt soļu pārbaudītāju leņķu algebrai, vispārīgām četru nogriežņu attiecībām un pievienotā punkta pastāvēšanai. Novērst gadījumus, kad programma nonāk līdz mērķim, bet iestrēgst, atjaunojot soļu secību. | Saglabāt pretpiemērus. Ieskaitīt panākumu tikai tad, ja pārbaudīts gan sākotnējais apgalvojums, gan visu soļu pamatojums. |
| Meklēšanas sagatavošana | Iepriekš zināmos palīgpunktus izmantot metodes izstrādē. Pabeigt kandidātu kārtošanu, fiksēt programmas versiju, likumus, modeļa failu, pārbaudītāju un aparatūru. | Abos variantos risinātājam dot vienus un tos pašus sākuma nosacījumus. Oficiālo risinājumu un palīgpunktu paturēt ārpus ievades. |
| Mērījumi | Pamīšus mainīt variantu secību. Vienā atļaut tikai dedukciju, otrā arī viena palīgpunkta meklēšanu ar līdz četriem priekšlikumiem. | Uzrādīt katra pāra iznākumu, patērēto laiku, atmiņu, kļūdas un neizdevušos mēģinājumus. Atsevišķi uzskaitīt ieguvumus un zaudējumus. |
| Rezultātu izvērtēšana | Katrā izlasē aprēķināt pārbaudītu risinājumu skaita starpību. Aprēķināt gaidīšanas laika 95. procentili un pārbaudīt vietnes darbību ar jaunu ievadi. | Iepriekš noteiktais mērķis ir vismaz divi papildu risinājumi Latvijas un viens ASV izlasē pēc zaudējumu atskaitīšanas. Katrā variantā gaidīšanas laika 95. procentile līdz 45 sekundēm, visi pieprasījumi pabeigti, nav neapstrādātu servera kļūdu. |
| Pabeigšana | Iekļaut jaunos pārbaudītos rezultātus darbā, prezentācijā un plakātā. Skenera demonstrācijā parādīt, ko tie maina lietotājam. | Pārbaudīt saucējus, atsauces un runas ilgumu mēģinājumā. Ja vērtē grūtību skolēniem, vajadzīgi atsevišķi dati par cilvēku risinājumiem. |

## Kā pārbaudīt grūtību skolēniem?

Nākamajai pārbaudei vajadzīgi formāli pierakstīti uzdevumi, par kuriem vieni un tie paši dalībnieki saņēmuši punktus pēc vienas vērtēšanas skalas. Pirms punktu tabulas izmantošanas fiksē uzdevumu izlasi, atļautās teorēmas un skenera iestatījumus. Pēc tam katram uzdevumam nosaka zemāko atrasto līmeni un pārbauda sākuma nosacījumus. Vienas dalībnieku grupas ietvaros salīdzina I un II līmeņa uzdevumu pārus. Ja kādam līmenis palicis nenoteikts, pāri ieskaita neizšķirtajos. Atsevišķi uzrāda, cik pāru skeneris spēja sakārtot un cik no tiem secība sakrita ar vidējiem punktiem. Tiem pašiem pāriem salīdzina minējumu pēc uzdevuma vietas sacensību dienā. Ja izlasē vispār neparādās abi līmeņi, šo jautājumu ar to nevar pārbaudīt.

Līdzšinējo atlasi, apmācību, pārbaudes un konstatētās kļūdas apkopo [paveiktā ziņojums](rezultati.md). Katra sākotnēji neveiksmīgā Latvijas uzdevuma turpmākajām pārbaudēm ir atsevišķs [rezultātu rādītājs](../results/latvia-domains/final-case-evidence/).

</details>
