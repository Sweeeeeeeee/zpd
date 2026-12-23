# Vieglu ģeometrijas risinājumu skeneris

Skeneris palīdz izvēlēties olimpiādes uzdevumu pēc tā, kā to var risināt. Izvēloties tēmu un atļauto algebru, iegūst sarakstu ar atbilstošiem uzdevumiem, var salīdzināt atrastos ceļus un pārbaudīt katra soļa pamatojumu. [Atvērt skeneri](https://zpd.aniwe.me/#atlase) · [Skeneris lejupielādētajā repozitorijā](docs/results/index.html#atlase)

**Pilnās teorēmu kopas vēsturiskajā pārbaudē risinājuma soļus ieguva 19 no 64 Latvijas olimpiāžu ierakstiem jeb 30 %.** Ar riņķa līniju un leņķu likumiem soļus ieguva 11 ierakstos. Divos no tiem noderēja viens palīgpunkts. Daļai soļu vēl vajadzīgs neatkarīgs pamatojums. [Pārbaudes nosacījumi un rezultāti](docs/rezultati.md)

## Ko var atlasīt

- **Eksperimentā iegūtos risinājumus.** Parāda, kuri uzdevumi padevās konkrētā mērītajā režīmā. I līmenī pietika ar dotajiem punktiem, II līmenī atrastais ceļš izmantoja vienu meklēšanā pievienotu punktu.
- **Risinājumus, kuros izmanto tēmu.** Noder, ja vajag piemēru, kurā redzama, piemēram, trijstūra viduslīnijas īpašība. Arī citu tēmu soļi var būt noderīgi.
- **Risinājumus tikai ar šiem likumiem.** Noder, ja skolēni apguvuši noteiktus paņēmienus. Izvēloties leņķu metodi riņķa līnijā un tikai leņķu algebru, sešu ierakstu izdrukas iekļaujas šajā izvēlē. Atverot vienu ierakstu, redzams, kuras teorēmas atkārtojas un kuras veido ceļu līdz mērķim. [Kā interpretēt atlasi](docs/apraksts.md)

## Darbs un aizstāvēšana

| Ko meklē? | Materiāli |
| --- | --- |
| Lasīt vienu ZPD latviski vai angliski | [Latviešu PDF](zpd_darbs/darbs/zpd-review.pdf) · [English PDF](zpd_darbs/darbs/zpd-school-en.pdf) |
| Prezentēt vai drukāt | [Slaidi, plakāti un nodošanas pārbaude](zpd_darbs/README.md) |
| Saprast rezultātus | [Pārskats autoram](zpd_darbs/atskaites/parskats-autoram.md) · [Tehniskais pārskats](zpd_darbs/atskaites/tehniskais-parskats.md) |
| Gatavoties konferencei | [Konferenču izvērtējums](zpd_darbs/atskaites/konferences.md) · [Pašvērtējums](zpd_darbs/atskaites/pasvertejums.md) |
| Izlasīt literatūru | [Lasīšanas secība līdz 86 lappusēm](zpd_darbs/literatura/) |
| Atkārtot eksperimentu vai palaist skeneri | [Tehniskā dokumentācija](docs/README.md) · [Galveno rezultātu avoti](zpd_darbs/atskaites/petijuma-pieradijumu-karte.md) |

## Kods un avota dati

[problems](problems/) glabā uzdevumu avotus un formālos pierakstus. [ddar](ddar/) nosaka ģeometrijas likumus, [pipeline](pipeline/) vada meklēšanu, bet [bench](bench/) veido skenera saskarni un eksperimentus. [datagen](datagen/) sagatavo apmācības datus, un [geo-lm](geo-lm/) satur palīgkonstrukciju modeli. Oriģinālo Latvijas mērījumu pilnais komplekts ir [results/latvia-domains/completed](results/latvia-domains/completed/).

Apmācības palaidēji un atjaunošana aprakstīti [Windows rokasgrāmatā](docs/apmacibas-palaisana.md). [Atliktie darbi](docs/tasks.md) un [decembra mērījumu arhīvs](results/difficulty/dec19/) palīdz turpināt pētījumu.
