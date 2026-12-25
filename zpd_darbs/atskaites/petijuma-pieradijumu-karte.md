# Pētījuma pierādījumu karte

Darba centrā ir ģeometrijas risinājumu skeneris un jautājums par to, kādu grūtību drīkst secināt no ierobežotas meklēšanas. Viena darba latviešu un angļu tekstā, slaidos un plakātā jālieto vienādas definīcijas un saucēji. Šeit apkopoti avoti un šo secinājumu robežas.

| Jautājums | Drošs apgalvojums | Kur pārbaudīt |
| --- | --- | --- |
| Kā skeneris atšķir divus risinājumus? | Skeneris rāda lietotās teorēmu grupas, algebru, palīgpunktus un garāko atrasto pamatojuma ķēdi. Šie rādītāji raksturo atrasto ceļu noteiktā režīmā. Sešstūra gadījums ir pārbaudīts demonstrācijas piemērs ar diviem mērķiem un tikai dotajiem punktiem. | [Apskates ceļvedis](../../docs/review-start.md) · [Sešstūra ieraksts](../../results/difficulty/dec17-evening/convex-hexagon-demo.json) |
| Vai šaurāka likumu kopa palīdz? | Sākotnējā 32 riņķa līniju uzdevumu izstrādes izlasē specializētais režīms deva divas papildu izdrukas ar līdz vienai teorēmu grupai. Šajā salīdzinājumā pārbaudītājs neapstiprināja nevienu pilnu izvedumu. | [Skolas darba sākuma redakcija](../darbs/zpd.tex) · [Izstrādes mērījumi](../../results/scanner-evaluation/) |
| Kā pārbaudīta pārnese? | Avotos pārskatītajā salīdzinājumā uzņemti 16 no 20 Latvijas uzdevumu kopumiem un 8 no 10 ASV kopumiem, kopā 26 formālie mērķi. Ar kopīgiem sākuma zīmējumiem un to pašu pārbaudītāju abi režīmi pierādīja trīs Latvijas uzdevumu kopumus un nevienu ASV kopumu. | [Latvija](../../results/difficulty/dec19/latvian-policy-final-summary.json) · [USAMO](../../results/difficulty/dec19/usamo-policy-final-summary.json) |
| Vai pārbaudītāja uzlabojums mainīja iznākumu? | Ārējās JGEXDiv izlases pāra izpildē abi režīmi apstiprināja 27 no 83 pieņemtajiem pierakstiem. Vēlākā 29 no 37 pārbaude ir jau saglabātu izdruku atkārtota pārbaude ar citu pārbaudītāja versiju. | [Pāra izpilde](../../results/difficulty/dec19/scanner-jgexdiv-paired.json) · [Saglabāto izdruku pārbaude](../../results/difficulty/dec19/scanner-trace-audit-expanded.json) |
| Vai soļu atgūšana palīdz arī citā izlasē? | Vienā ARM kodolā tās pašas 83 JGEXDiv ievades deva 29 apstiprinājumus abiem režīmiem un vienu papildu apstiprinājumu tikai atgūšanas režīmā. Visi 30 atšķirīgie pierādījumi atkārtoti izturēja pārbaudi. | [Mērījums un atkārtošana](../../results/difficulty/dec25/) |
| Ko modeļa tests mēra? | Visos 63 noteikta protokola novērtējumos parauga konstrukcija netika atrasta 49 no 1479 viena punkta piemēriem un 132 no 504 vairāku punktu piemēriem. Vērtēta atbilstība zināmai konstrukcijai uz fiksētās testa kopas. Cita derīga konstrukcija var dot citu rezultātu. | [Sākotnējā izlase un atkārtota analīze](../../results/difficulty/dec17-evening/) |
| Cik daudz deva ilgāka apmācība? | Astoņām vienādām Small sēklām 6000, 8000 un 10 000 atjauninājumu režīmos vairāku punktu paraugu sakritība bija 15,6%, 20,0% un 24,1%. Otrā pieauguma 95% intervāls ietvēra nulli. Katram režīmam lietoja tam atbilstošu mācīšanās soļa grafiku. | [Budžetu pārbaude](../../results/difficulty/dec23/targeted-budget-results.json) |
| Vai lielāks meklēšanas budžets palīdz? | 73 sarežģītajos piemēros precīza atbilstība pieauga no 1,14% līdz 8,22% ar otra soļa piedāvājumiem trīs modeļu sēklām. Pāru pierādīšanas mēģinājumos nevienā režīmā nebija jaunu pārbaudītu pierādījumu. | [Trīs sēklu atkārtojums](../../results/difficulty/dec19/fleet-routing-cross-seed.json) · [Pārbaudes nosacījumi un iznākums](../../results/difficulty/dec19/README.md) |
| Vai skeneris nosaka grūtību dalībniekam? | Uzdevumu vieta atbilda punktu secībai visos 18 iepriekš analizētajos pāros. Skenerim trūka pārbaudītu ceļu, lai šos 18 pārus sakārtotu. Vēlākie seši IMO salīdzinājumi un otrās dienas punktu korelācijas ir atsevišķi novērojumi. | [Pētījuma raksta nodaļa par dalībnieku punktiem](../arhivs/zpd-lv.tex) · [2026. gada punktu pārbaude](../../results/difficulty/dec15/imo-order-2026.json) |
| Cik precīzi var paredzēt grupas vidējos punktus? | Septiņās gadu pārbaudēs šāgada punktus paredzēja pēc pārējo sešu gadu rezultātiem. Kļūda pēc uzdevuma vietas bija vidēji 1,21 punkts, bet pēc vietas un otrās dienas punktu grupas 0,51 no septiņiem. Tā ir grupu vidējo vērtību pārbaude visās IMO tēmās. | [Aprēķins pa gadiem](../../results/difficulty/dec23/imo-score-prediction.md) |

## Ko nozīmē negatīvs iznākums

- Resursu robeža nozīmē, ka būtu vajadzīga ilgāka vai citāda meklēšana, lai zinātu vairāk. Matemātisku neiespējamību no tā secināt nevar.
- Pilna izdruka dod pārbaudītājam kandidātu. Apstiprināts pierādījums prasa atsevišķu pārbaudi. Tiešs secinājums no konstrukcijas ir jānošķir no pierādījuma ar jauniem dedukcijas soļiem.
- Modeļa precīza sakritība ar etalonu mēra ieteikumu kvalitāti instrumenta valodā. Lai to uzskatītu par pierādīšanas uzlabojumu, nepieciešams vēl viens eksperiments ar pārbaudītiem pierādījumiem kā rezultātu.
- Dalībnieku punkti ir konkrētā dalībnieku sastāva novērojums. Olimpiādes uzdevuma vieta ir noderīga bāze, kuras salīdzinājumā skenera pārākums nav parādīts.

## Nolēmums par galveno tekstu

Skolas darbā saglabāt pārbaudītu skenera piemēru, paredzēto salīdzinājumu un nošķirtās grūtības mērauklas. Garās modeļu arhitektūru un dekodēšanas tabulas izmantot tehniskajā pārskatā. Akadēmiskam iesniegumam izmantot to pašu galveno tekstu attiecīgajā valodā, ja pasākuma apjoms, veidne un atkārtotas iesniegšanas noteikumi to pieļauj.
