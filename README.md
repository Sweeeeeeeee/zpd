# Vieglu ģeometrijas risinājumu skeneris

Skeneris palīdz izvēlēties olimpiādes uzdevumu pēc tā, kā to var risināt. Izvēloties tēmu un atļauto algebru, iegūst sarakstu ar atbilstošiem uzdevumiem, var salīdzināt atrastos ceļus un pārbaudīt katra soļa pamatojumu. [Atvērt skeneri](https://zpd.aniwe.me/#atlase) · [Skeneris lejupielādētajā repozitorijā](docs/results/index.html#atlase)

**Pilnās teorēmu kopas vēsturiskajā pārbaudē risinājuma soļus ieguva 19 no 64 Latvijas olimpiāžu ierakstiem jeb 30 %.** Ar riņķa līniju un leņķu likumiem soļus ieguva 11 ierakstos. Divos no tiem noderēja viens palīgpunkts. Daļai soļu vēl vajadzīgs neatkarīgs pamatojums. [Pārbaudes nosacījumi un rezultāti](docs/rezultati.md)

## Ko var atlasīt

- **Eksperimentā iegūtos risinājumus.** Parāda, kuri uzdevumi padevās konkrētā mērītajā režīmā. I līmenī pietika ar dotajiem punktiem, II līmenī atrastais ceļš izmantoja vienu meklēšanā pievienotu punktu.
- **Risinājumus, kuros izmanto tēmu.** Noder, ja vajag piemēru, kurā redzama, piemēram, trijstūra viduslīnijas īpašība. Arī citu tēmu soļi var būt noderīgi.
- **Risinājumus tikai ar šiem likumiem.** Noder, ja skolēni apguvuši noteiktus paņēmienus. Izvēloties leņķu metodi riņķa līnijā un tikai leņķu algebru, sešu ierakstu izdrukas iekļaujas šajā izvēlē. Atverot vienu ierakstu, redzams, kuras teorēmas atkārtojas un kuras veido ceļu līdz mērķim. [Kā interpretēt atlasi](docs/apraksts.md)

| Ko vēlies darīt? | Materiāli |
|---|---|
| Parādīt skeneri auditorijai | [Pārlūka prezentācija](https://zpd.aniwe.me/prezentacija/) · [Lokālā prezentācija](docs/results/prezentacija/index.html) · [Slaidi, plakāts un runātāja piezīmes](zpd_darbs/README.md) |
| Lasīt pētījumu | [Darbs PDF formātā](zpd_darbs/darbs/zpd.pdf) · [LaTeX avots](zpd_darbs/darbs/zpd.tex) · [Dati un to interpretācija](docs/rezultati.md) |
| Lasīt rakstu angļu valodā | [Raksts PDF formātā](zpd_darbs/darbs/zpd-en.pdf) · [Grūtības analīze un mērījumi](results/difficulty/dec19/) |
| Lasīt atjaunināto rakstu latviski | [Raksts PDF formātā](zpd_darbs/darbs/zpd-lv.pdf) · [LaTeX avots](zpd_darbs/darbs/zpd-lv.tex) |
| Atsākt darbu pie projekta | [Darba stāvoklis un materiāli pārskatīšanai](docs/review-start.md) |
| Pārbaudīt savus uzdevumus | [Iesniegt sarakstu vietnē](https://zpd.aniwe.me/#savs-krajums) · [Lokālā servera palaišana un testi](docs/README.md) · [Formālais pieraksts](docs/translation_guide.md) · [Teorēmu un algebras izvēle](docs/domains.md) |
| Apmācīt vairākus modeļus Windows datorā | [Lejupielādēt automātisko palaidēju](https://github.com/Sweeeeeeeee/zpd/raw/refs/heads/main/geo-lm/runs/ZPD-OVERNIGHT.cmd?download=1) · [Kontrolpunkti un rezultātu nodošana](docs/apmacibas-palaisana.md) |
| Turpināt pētījumu | [Atliktie darbi](docs/tasks.md) · [Ievades nākamajai pārbaudei](results/scanner-evaluation/) |

## Kods un avota dati

[problems](problems/) glabā uzdevumu avotus un formālos pierakstus. [ddar](ddar/) nosaka ģeometrijas likumus, [pipeline](pipeline/) vada meklēšanu, bet [bench](bench/) veido skenera saskarni un eksperimentus. [datagen](datagen/) sagatavo apmācības datus, un [geo-lm](geo-lm/) satur palīgkonstrukciju modeli. Oriģinālo Latvijas mērījumu pilnais komplekts ir [results/latvia-domains/completed](results/latvia-domains/completed/).
