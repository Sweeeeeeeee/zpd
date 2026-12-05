# Kā darbojas ģeometrijas uzdevumu skeneris

Skolotājs, kas gatavo nodarbību par ievilktiem leņķiem, var meklēt pašos risinājumos. Skeneris pārskata pierakstītos Latvijas olimpiāžu uzdevumus un atrod tādus, kuru saglabātajos soļos redzams izvēlētais paņēmiens. Atlasītos uzdevumus var atvērt, salīdzināt vai saglabāt CSV datnē. [Atvērt skeneri](https://zpd.aniwe.me/#atlase)

## Mērījums, tēmas meklēšana un atļautie soļi

| Izvēle | Jautājums un atbildes nozīme |
|---|---|
| Eksperimentā iegūtos risinājumus | Kuros uzdevumos programma atrada soļus, kad tai tieši šādi bija atļauts meklēt? Pieejami trīs vēsturiski pārbaudītie likumu komplekti ar ieslēgtu vai izslēgtu algebru. |
| Risinājumus, kuros izmanto tēmu | Kurās soļu virknēs redzams vismaz viens izvēlētās tēmas likums? Citu tēmu teorēmas drīkst parādīties līdzās. Var ierobežot atļauto algebru. |
| Risinājumus tikai ar šiem likumiem | Kuros uzdevumos ir vismaz viena saglabāta soļu virkne, kurā visi nosauktie likumi un algebras paņēmieni ir atļauti? Soļi var būt iegūti citā meklēšanas režīmā. |

Divdesmit šaurākas teorēmu kopas ļauj atšķirt, piemēram, viduspunktu no trijstūra viduslīnijas, rādiusu īpašības no pieskares un hordas īpašības un divus trijstūru līdzības noteikšanas paņēmienus. Katrā kopā izvēlas leņķu algebru, attiecību algebru, abas vai darbu bez algebras. Ar 13 likumu leņķu metodi riņķa līnijā un tikai leņķu algebru atlasei atbilst seši ieraksti. Atļaujot abus algebras veidus, atbilst 11. Tas parāda, kāda daļa **jau iegūto** soļu virkņu iekļaujas atlasē. [Konkrēto kopu sastāvs](domains.md) · [Atlases aprēķins](../bench/scanner/collection.js)

## Ko var nolasīt no risinājuma

- **Līmenis.** I līmenī risinātājs ieguva soļus sākuma figūrā. II līmenī atrastais ceļš izmantoja vienu pievienotu punktu, bet ar šo iestatījumu sākuma figūrā soļus neieguva. Kad soļu trūkst, līmenis ir nenoteikts.
- **Paņēmienu dažādība un atkārtošanās.** Kartītē atsevišķi uzskaitīti izmantotie ģeometrijas likumi un algebras veidi. Ja vienu likumu izmanto trīs reizes, tas dod vienu atšķirīgu likumu un divus atkārtojumus. Garākā atsauču ķēde parāda, cik no cita atkarīgu soļu vajadzēja parādītajā ceļā līdz mērķim.
- **Cik ierasts ir paņēmiens.** Retākā redzamā paņēmiena biežumu aprēķina visos derīgajos arhīva ierakstos, kam kādā sākotnējā režīmā ir nolasāma soļu virkne. Katru uzdevumu skaita vienreiz. Leņķu algebra parādījās 20 no 20 šādiem ierakstiem, attiecību algebra desmit.
- **Alternatīvas.** Skeneris salīdzina atlasē palikušo ceļu izmantoto paņēmienu kopas. Vienas un tās pašas teorēmas citā secībā var dot citādu soļu virkni, bet abu paņēmienu kopas ir vienādas. Četros no 20 derīgajiem ierakstiem ar soļiem sākotnējie režīmi deva vismaz divas dažādas kopas. Šis skaits aptver arhīvā saglabātos mēģinājumus.

## Ko rīks ir sasniedzis

No 65 sākotnējiem sacensību ierakstiem vienu izslēdza pēc avota nosacījuma pārbaudes. Publicētā atlase tādēļ aptver 64 ierakstus jeb 63 atšķirīgus ievades tekstus. Pilnā teorēmu komplektā ar algebru soļus ieguva **19 no 64 ierakstiem (30 %)**. Riņķa līniju un leņķu komplektā soļus ieguva 11 ierakstos, divos no tiem ar vienu palīgpunktu. Visos sākotnējos režīmos kopā soļi bija 20 ierakstiem. Visus sākotnējos mērķus neatkarīgi pamatoja pieciem no 64 ierakstiem. Katra soļa pārbaudes statuss ir atsevišķs jautājums. [Vēsturiskie mērījumi](../results/latvia-domains/completed/) · [Mērķu pārbaudes dati](../results/scanner-live/merku-parbaude.json)

Skenēšana arhīvā pārlasa lokāli saglabātos rezultātus. Svaigam meklējumam jāpatērē procesora laiks. Vēsturiskās pilnās kopas 64 dedukcijas mēģinājumos kopējā laika mediāna, ieskaitot ielādi, bija 50,4 sekundes, un lielākā novērotā atmiņas patēriņa mediāna bija 199 MiB. Palīgpunktus ieteica arī neliels šajā projektā apmācīts modelis. Saglabātajā modeļa `mini` atkārtojumā apmācība ar diviem Intel Core i7-1355U procesora pavedieniem ilga 32 minūtes un 45 sekundes. Lielāko modeļu konfigurācijām vēl jāiegūst to veiktspējas mērījumi. [Sākotnējie izpildes ieraksti](../results/latvia-domains/completed/full-deduction.jsonl) · [CPU apmācības pārskats](apmaciba.md)

Līmeņi raksturo atrasto ceļu ar izraudzītajiem noteikumiem. Cilvēku grūtības vērtēja atsevišķi pēc olimpiāžu dalībnieku punktiem. Sešos IMO pāros vietējais skeneris nedeva divus atšķirīgus līmeņus, tādēļ tā precizitāti šajā salīdzinājumā nevar aprēķināt. [Dalībnieku rezultātu salīdzinājums](../results/local-cpu/imo/score-comparison.md) · [Jaunās izlases pārbaudes plāns](tasks.md)
