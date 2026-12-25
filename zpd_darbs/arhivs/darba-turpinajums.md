# Izstrādes pieraksti līdz 23. decembrim

Šis ir agrāko mērījumu un failu atrašanās vietu pieraksts. Aktuālie materiāli ir [ZPD rādītājā](../README.md).

## Darba mape

Jaunā redakcija atrodas Git darba kokā `zpd-finalization` uz atzara `zpd/finalization`. Tā sākta no jau publicētās divvalodu pētījuma redakcijas `ee47f7a5`. Sākotnējā `zpd` darba kokā ir lietotāja un agrākas izstrādes lokālie labojumi, arī faili ārpus Git. Atšķirīgie koki ļauj salīdzināt un pārņemt katru būtisko izmaiņu bez dzēšanas.

Atver [materiālu rādītāju](../README.md), lai vienuviet saņemtu vienu ZPD divās valodās, PPTX ar piezīmēm, PDF slaidus, A0 plakātus, lasāmvielu un pārskatus. Privāto iesnieguma PDF ar tituldatiem pārbauda no `preliminary/submission-build/submission.pdf`. Tas ir izslēgts no Git.

23. decembrī salīdzināja visus 565 atsevišķos failus, kurus sākotnējā kokā rādīja `git status -uall`. Pārbaudītajā kokā 272 jau bija identiski, 40 atšķīrās un deviņi bija saglabāti pēc to dzēšanas sākotnējā kokā. Vēl 244 nebija iekļauti pārbaudītajā kokā. No tiem 190 bija zem `results/` un 35 zem `geo-lm/`. Saglabājamo rezultātu un Windows palaidēja failu pārbaude jāveic pirms pārcelšanas. Skenera un vietnes eksporta atšķirīgos failus salīdzina ar to pārbaudītajiem ekvivalentiem pirms vienotas publicēšanas.

## 23 stundu darba dalījums

| Posms | Galvenais rezultāts |
| --- | --- |
| 1. sesija, 7 h | Apstiprināt kopīgo jautājumu un rezultātu avotus. Izveidot un pārbaudīt divvalodu pamatmateriālus, arhīva rādītāju un pārskatus. Pārbaudīt publicēšanas ceļus un izmērīt lietderīgus Windows turpinājumus. |
| 2. sesija, 6 h | Pārbaudīt svaigos eksperimentus, saskaņot darba formulējumus ar rezultātiem, pabeigt svarīgāko skenera gadījumu pārbaudes un noformēt iepriekš mērītos ierobežojumus. |
| 3. sesija, 6 h | Sakārtot glabātavas un atvērtos lokālos labojumus, pārnest pārbaudīto materiālu saites uz vienotu darba koku un sagatavot reproducējamu publisko pakotni. |
| 4. sesija, 4 h | Salīdzināt ar vadlīnijām no titullapas līdz pielikumiem, pārliecināties par abu valodu sakritību, salikt gala artefaktus un pārbaudīt GitHub redakciju un publiskās saites. |

Aizstāvēšanas failu pārbaudes veic ar `make check-school-papers check-defense` mapē `zpd_darbs`. Zinātniskos apgalvojumus sasaista ar [pierādījumu karti](petijuma-pieradijumu-karte.md). [Autora un recenzenta atlikušās pārbaudes](nodosanas-parbaude.md)

## Rezultāti un darbu rinda

Windows mērījumu jaunie pāri ir [23. decembra audita mapē](../../results/difficulty/dec23/). o8 un o3 pabeidza visus 32 papilddarbus. Pārbaudīti visi astoņi Small un četri Medium GELU trīs budžetu salīdzinājumi. Atsevišķajam mērījumam glabā to pašu testa sadalījumu, konfigurācijas un prognožu kontrolsummas. [Budžetu rezultāti](../../results/difficulty/dec23/targeted-budget-results.json) Šim posmam Kaggle uzdevumi nav paredzēti.

Pirmā sesija noslēdzās 23. decembrī plkst. 08.42 pēc Rīgas laika. SS2 saņēma aktuālu stāvokli no o3, o5, o7 un o8. Katram bija aktīva atšķirīga apmācība un spēkā esošs pieprasījums datoram neiemigt dīkstāvē. Pārējiem sešiem aktuāla savienojuma nebija. Koordinatorā visām desmit vietām palika iesāktās darba rindas. SS2 bija brīvi 2,59 GiB. Vietējā diska atlikums bija 6,1 GiB.

Pārvietojot darba sesiju artefaktus, vispirms noskaidro, kuri faili ir vienīgā svaru, sertifikātu vai pārbaudes izdruku kopija. Saglabā arhīvu un atjaunošanas ceļu. Pirms tīrīšanas pārbauda, kuri darba koki vajadzīgi vēsturisko mērījumu atkārtošanai. Privātus tituldatus un jebkādas piekļuves atslēgas ārpus darba kopijas nepievieno.

## Pārbaudes šajā darba kokā

- Abi lasīšanas eksemplāri un privātais iesnieguma variants ir A4, 15 pamatlapas un viena pielikuma lapa. Salikšanā izmantots Times New Roman. Lasīšanas eksemplāriem pārbaudīti otrās lapas fonti, abas anotācijas un grūtības rādītāji.
- Abās aizstāvēšanas valodās ir septiņi slaidi ar runātāja piezīmēm. Tabula un diagramma ir rediģējamas. PPTX atvērti un pārveidoti uz PDF ar LibreOffice Impress. Plakāti pārbaudīti kā vienas lapas A0 PDF.
- Vietējais skenera HTTP serveris atdeva sešus aktuālos PDF un divus PPTX un atsevišķi pārbaudīja abus sešstūra mērķus. Vietnes eksporta tests salīdzināja visus astoņus failus baitu līmenī. Atsevišķi atvēra no eksporta izvilkto skeneri ar mitināšanas ierobežojumiem un pārbaudīja abus sešstūra mērķus. Publiskās vietnes izvietojums šajā posmā nav mainīts.
- No sākotnējā darba koka pārnesa grūtības filtrus, Pareto ceļu salīdzinājumu un triju uzdevumu punktu kopsavilkumus. Mobilā pārlūka izmērā pārbaudīja 6 no 64 atlasi, ceļa profila skaitļus, ierobežojuma maiņu, CSV lejupielādi un tajā saglabātas saites atvēršanu ar precīzi atjaunotiem filtriem un dalībnieku punktu kartīti.
- Pēc skenera saskarnes un eksporta labojumiem projekta pārbaudē bija 368 sekmīgi testi un divi izlaisti. Abas Kaggle testu datnes izslēdza no šīs izpildes. Abi izlaistie procesu laika robežu testi bija sekmīgi atsevišķā izpildē. Sekmīgi izpildīja arī JavaScript atlases pārbaudes.
- Izolētajam Git darba kokam izmantots esošais Newclid pievienojums ar kontrolētu versiju un no repozitorija arhīva atspiesta validācijas datne. Pārbaudes ar šīm atkarībām neprasa Python pakotņu jauninstalēšanu.

Pāru audita avota pakotne glabājas darba koka privātajā pierādījumu mapē `geo-lm/runs/evidence/2026-12-23/paired-receipts.tar.gz`. Mape ir izslēgta no Git. Avota pakotnes SHA-256 ir `a5fa41654d8fc468846b85f05baea81e0b281b08a0ce4b361b88f0aba5925d54`.

Budžetu pārbaudes privātais arhīvs ir `geo-lm/runs/evidence/2026-12-23/targeted-budget-receipts.tar.gz`. Tā SHA-256 ir `0e23632fea55db649491140d80acb145e8b0a0c530801929c30bbb936dbd7e79`.

## Otrās sesijas rezultāti

Pārbaudīti vēl 73 pabeigti pāri no esošajām Windows rindām. Izmantotas citas sēklas nekā pirmajā 255 pāru auditā. Katrā no 32 Small pāriem salīdzināja 6000 un 10 000 atjauninājumu režīmu. Vidējais ieguvums vairāku punktu paraugiem bija 8,36 procentpunkti. Tiem 186 paraugiem, ar kuriem nesakrita neviens no 16 atsevišķajiem Medium kontrolpunktiem, starpības 95% intervāls ietvēra nulli. [Atkārtojums un grūtības grupas](../../results/difficulty/dec23/README.md)

Dalībnieku punktu analīzē katru no septiņiem IMO gadiem prognozēja pēc pārējo sešu gadu datiem. Nosacījums pēc vietas un otrās dienas punktu grupas samazināja grupu vidējo prognozes kļūdu no 1,21 līdz 0,51 punktam. Abi raksta valodas izdevumi atjaunoti un pārlikti saglabātajā 15 pamatlapu un vienas pielikuma lapas formātā. [Grupu punktu pārbaude](../../results/difficulty/dec23/imo-score-prediction.md)

Otrajā sesijā iegūto mērījumu avota pakotne ir `geo-lm/runs/evidence/2026-12-23/fresh-paired-receipts.tar.gz`. Tās SHA-256 ir `445d1161a2a82527de98a21addac19298fadc921061e19e39c7f4e1ef4d2d1eb`. Pakotnē ir abu salīdzināto režīmu konfigurācijas, izpildes izdrukas, prognozes un to kontrolsummas. Pakotni neiekļauj publiskajā Git kokā.

15 un 30 sekunžu skenera budžetus salīdzināja 104 mēģinājumos ar vienādām avotos pārskatītām sākuma figūrām. Abi režīmi abos budžetos pārbaudīja tos pašus trīs Latvijas uzdevumu kopumus. ASV izlasē abos budžetos pārbaudīto kopumu skaits bija nulle. Sākuma figūru vienādība un avotu nosacījumi pārbaudīti automātiski. Pilnās izdrukas ir nepublicētajā `geo-lm/runs/evidence/2026-12-23/scanner-budget-reports.tar.gz` ar SHA-256 `5439073f527f1b349caf8e49250b84573d9893227a713d006e5a9e997a73b55b`. [Rezultāti un atkārtošana](../../results/difficulty/dec23/scanner-budget-analysis.md)

Skeneris tagad pārbauda izdrukā minēto punktu atšķirību arī tad, ja to pamato precīzs izvietojums attiecībā pret sākuma trijstūri. Regresijas pārbaude aptver viduspunkta atšķirību no nogriežņa gala un gadījumu, kurā uz taisnes novietots punkts var sakrist ar viduspunktu.

15 sekunžu dedukcijas pārbaudē atļāva līdz trim sekundēm soļu atgūšanai no apļveida atkarībām. Pārbaudīto Latvijas uzdevumu kopumu skaits pieauga no trim līdz pieciem, saglabājot sākotnējos trīs. Četru mērķu pārbaudē trīs un sešas atgūšanas sekundes deva vienus un tos pašus trīs pārbaudītos mērķus. Iepriekšējo četru mēģinājumu rezultātus atkārtoti izmantoja pilnās izlases salīdzinājumā. Dati un skripti saglabāti privātajā `geo-lm/runs/evidence/2026-12-23/scanner-recovery-reports.tar.gz` ar SHA-256 `a911f57243adbe02c539c680eb4fa923b969cc28bdf2a5062eeb5337fffd77f9`. Pēc izmaiņām projekta testos bija 369 sekmīgi un divi izlaisti. Abi izlaistie bija sekmīgi atsevišķā izpildē.

No sākotnējā darba koka atjaunoti vienkodola mērījuma 492 mēģinājumu reģistri, četras iepriekš fiksētās ievades un kopsavilkuma rīks. Visu astoņu reģistru un četru ievadu kontrolsummas sakrita ar saglabāto plānu. No arhīva atjaunotais kopsavilkums precīzi sakrita ar jau publicēto datni. [Arhīvs un pārbaudes komandas](../../results/difficulty/dec09-low-resource/)

Atjaunoti arī ARM atkārtojuma 48 mēģinājumu reģistri un abas ievades. No tiem neatkarīgi pārrēķināja 12 sākotnējo ierakstu iznākumus trīs teorēmu kopās. Sakrita visu 31 salīdzināto pirmkoda failu kontrolsummas un saglabāto pilno izdruku signatūras. [ARM atkārtojuma avoti](../../results/difficulty/dec09-arm/)
