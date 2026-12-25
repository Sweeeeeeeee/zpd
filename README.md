# Vieglu ģeometrijas risinājumu skeneris

Skeneris palīdz izvēlēties olimpiādes uzdevumu pēc tā, kā to var risināt. Izvēloties tēmu un atļauto algebru, iegūst sarakstu ar atbilstošiem uzdevumiem, var salīdzināt atrastos ceļus un pārbaudīt katra soļa pamatojumu. [Atvērt skeneri](https://zpd.aniwe.me/#atlase) · [Skeneris lejupielādētajā repozitorijā](docs/results/index.html#atlase)

**Pilnās teorēmu kopas vēsturiskajā pārbaudē risinājuma soļus ieguva 19 no 64 Latvijas olimpiāžu ierakstiem jeb 30 %.** Ar riņķa līniju un leņķu likumiem soļus ieguva 11 ierakstos. Divos no tiem noderēja viens palīgpunkts. Daļai soļu vēl vajadzīgs neatkarīgs pamatojums. [Pārbaudes nosacījumi un rezultāti](docs/rezultati.md)

## Ko var atlasīt

- **Eksperimentā iegūtos risinājumus.** Parāda, kuri uzdevumi padevās konkrētā mērītajā režīmā. I līmenī pietika ar dotajiem punktiem, II līmenī atrastais ceļš izmantoja vienu meklēšanā pievienotu punktu.
- **Risinājumus, kuros izmanto tēmu.** Noder, ja vajag piemēru, kurā redzama, piemēram, trijstūra viduslīnijas īpašība. Arī citu tēmu soļi var būt noderīgi.
- **Risinājumus tikai ar šiem likumiem.** Noder, ja skolēni apguvuši noteiktus paņēmienus. Izvēloties leņķu metodi riņķa līnijā un tikai leņķu algebru, sešu ierakstu izdrukas iekļaujas šajā izvēlē. Atverot vienu ierakstu, redzams, kuras teorēmas atkārtojas un kuras veido ceļu līdz mērķim. [Kā interpretēt atlasi](docs/apraksts.md)

## Viens ZPD divās valodās

Abu izdevumu pamatdaļa ir 16 lappuses. Vienā pielikumā apkopoti modeļu iestatījumi. Pēc avotu pārbaudes skeneris ar abām sākotnējām politikām apstiprināja trīs no 20 Latvijas uzdevumu kopumiem. Atsevišķā pārbaudē ar soļu atgūšanu izdevās pieci. Ārējā JGEXDiv izlasē ieguvums bija viens pieraksts no 83. [Pāru salīdzinājums](results/difficulty/dec25/) · [Pierādījumu karte](zpd_darbs/atskaites/petijuma-pieradijumu-karte.md)


| Ko meklē? | Materiāli |
| --- | --- |
| Lasīt vienu ZPD latviski vai angliski | [Latviešu PDF](zpd_darbs/darbs/zpd-review.pdf) · [English PDF](zpd_darbs/darbs/zpd-school-en.pdf) |
| Uzstāties | [Slaidi latviski](zpd_darbs/prezentacija/zpd-aizstavesana-lv.pptx) · [English slides](zpd_darbs/prezentacija/zpd-aizstavesana-en.pptx) · [PDF un runas materiāli](zpd_darbs/README.md) |
| Drukāt A0 | [Plakāts latviski](zpd_darbs/plakats/zpd-plakats-lv.pdf) · [English poster](zpd_darbs/plakats/zpd-plakats-en.pdf) |
| Sagatavot iesniegumu | [Nodošanas pārbaude](zpd_darbs/atskaites/nodosanas-parbaude.md) · [VIAA vadlīnijas](zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf) |
| Saprast rezultātus | [Pārskats autoram](zpd_darbs/atskaites/parskats-autoram.md) · [Tehniskais pārskats](zpd_darbs/atskaites/tehniskais-parskats.md) |
| Gatavoties konferencei | [Konferenču izvērtējums](zpd_darbs/atskaites/konferences.md) · [Pašvērtējums](zpd_darbs/atskaites/pasvertejums.md) |
| Izlasīt literatūru | [Ceļvedis un lasāmviela līdz 100 lappusēm](zpd_darbs/literatura/) |
| Atkārtot eksperimentu vai palaist skeneri | [Tehniskā dokumentācija](docs/README.md) · [Galveno rezultātu avoti](zpd_darbs/atskaites/petijuma-pieradijumu-karte.md) |

## Kods un avota dati

[problems](problems/) glabā uzdevumu avotus un formālos pierakstus. [ddar](ddar/) nosaka ģeometrijas likumus, [pipeline](pipeline/) vada meklēšanu, bet [bench](bench/) veido skenera saskarni un eksperimentus. [datagen](datagen/) sagatavo apmācības datus, un [geo-lm](geo-lm/) satur palīgkonstrukciju modeli. Oriģinālo Latvijas mērījumu pilnais komplekts ir [results/latvia-domains/completed](results/latvia-domains/completed/).

Apmācības palaidēji un atjaunošana aprakstīti [Windows rokasgrāmatā](docs/apmacibas-palaisana.md). [Pārbaudes stāvoklis](docs/tasks.md) un [decembra mērījumu arhīvs](results/difficulty/dec23/) un [374 jaunu pāru pārbaude](results/difficulty/dec25/later-paired-results.md) palīdz turpināt pētījumu.
