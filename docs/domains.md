# Kā skenerī izvēlēties ģeometrijas tēmu

Skenerī var ierobežot divas lietas atsevišķi. **Tēma** nosaka, kuras nosauktās teorēmas drīkst izmantot. **Algebra** nosaka, vai programma drīkst kombinēt jau zināmas sakarības starp leņķiem, starp garumiem un to attiecībām vai abās grupās. Tādējādi iespējams, piemēram, atlasīt riņķa līniju uzdevumus mācību stundai un pārbaudīt, vai saglabātajā risinājumā kādā solī tomēr bija vajadzīga garumu algebra. [Atvērt krājuma atlasi](results/index.html#atlase) · [Likumu definīcijas](rules.md)

## Tēmas

Papildus trim plašajām arhīva kopām katalogā pieejamas 20 šaurākas teorēmu kopas. Katrai ir savs nosaukums, apraksts un precīzs atļauto likumu saraksts. Mazākajā ir viens likums, plašākajā tematiskajā kopā — trīspadsmit. Vienu un to pašu likumu var iekļaut vairākās tēmās, piemēram, viduspunkta īpašība noder gan viduslīnijas, gan hordas pētīšanai.

| Ko grib apskatīt | Ko var izvēlēties |
|---|---|
| Nogriežņu novietojumu un attiecības | Viduspunkts, trijstūra viduslīnija, punkti uz vienas taisnes, paralēles un proporcionāli nogriežņi. |
| Trijstūru īpašības | Vienādsānu trijstūris, leņķa bisektrise, augstumi. Līdzību un vienādību var pārbaudīt atsevišķi ar leņķu vai malu pazīmēm. |
| Riņķa līnijas īpašības | Centrs un rādiusi, ievilktie leņķi, vienādas hordas, pieskare un horda, centra leņķis un hordas viduspunkts, diametrs un taisns leņķis. Atsevišķa kopa apvieno riņķa līnijas leņķu metodes. |
| Četrstūrus | Paralelograma diagonāles, ievilkti četrstūri. |

Sākotnējā figūrā dotās īpašības ir pieejamas jebkurā tēmā. Dzinējs vienmēr var lietot arī savas pamata darbības ar punktiem un taisnēm un pārbaudīt nosacījumus, piemēram, vai divi punkti atšķiras. Katalogs skaidri nosaka atļautos numurētos izveduma likumus. Visas 20 tematiskās kopas izmanto Python dzinējam pieejamus likumus. Vēsturiskajā pilnajā konfigurācijā ir arī astoņi vispārīgo vienādojumu likumi (`r83`–`r90`), kurus šī dzinēja versija izlaiž. [Kataloga pirmkods un komandrindas izvēles](../ddar/domains.py) · [Dzinēja īstenojums](../ddar/engine.py)

## Ko tieši maina algebra

| Izvēle | Iegūstamās algebriskās sakarības |
|---|---|
| Bez algebras (`none`) | Soļus iegūst no dotajām īpašībām, pamata darbībām un izvēlētās tēmas likumiem. |
| Tikai leņķu algebra (`angles`) | Kombinē leņķus un taisņu virzienus; tā var iegūt arī paralelitāti vai perpendikularitāti. |
| Tikai garumu attiecību algebra (`ratios`) | Kombinē nogriežņu garumus, vienādības un to attiecības. |
| Abas tabulas (`all`) | Atļautas abas iepriekšējās darbību grupas. |

Izvēle attiecas gan uz priekšnosacījumu ievadīšanu algebras tabulā, gan uz jaunu faktu iegūšanu, pārbaudi un pamatošanu no šīs tabulas. Arī tad, ja garumu algebra izslēgta, pašas izvēlētās tēmas teorēma drīkst dot sakarību par garumiem. Šos divus iemeslus var atšķirt izveduma soļu pierakstā. [Programmatūras pārbaude ar abām neatkarīgajām tabulām](../tests/test_domains.py)

## Kā lasīt skenera atbildi

**Saglabātā izveduma atlase.** Katram arhīva risinājumam no numurētajām rindām nolasa izmantoto likumu identifikatorus. Algebriskajam solim pielikumā atrod tā numuru, mērķi un tabulu. Izdruka atbilst tēmai, ja visi tajā lietotie likumi un abu veidu algebra ir izvēlētajos ierobežojumos. Par vienu uzdevumu var būt vairāki saglabāti ceļi. Šāds ieraksts parāda ceļu, kura paņēmieni atbilst izvēlei. Vai dzinējs to no jauna atradīs atvēlētajā laikā, noskaidro atsevišķā meklējumā.

Pēc kļūdainās ievades izslēgšanas analīzē palika 64 sacensību ieraksti. Četriem ir saglabāta izdruka, kurai pietiek ar tēmas «Ievilktie leņķi» četru likumu kopu un abām algebras tabulām. Izdrukas iegūtas iepriekš veiktajā plašāko kopu eksperimentā. Ja kādā tēmā saraksts ir tukšs, arhīvā vēl nav šādas izdrukas. [Numurētās izdrukas un to izcelsme](../results/latvia-domains/domain-proofs/) · [Atlases aprēķins](../bench/latvia/scanner_records.py)

**Jauna meklēšana.** Vietējais risinātājs saņem precīzi izvēlēto likumu sarakstu un algebras režīmu. Tas vispirms mēģina atrast soļus sākuma figūrā; viena punkta politikā drīkst izmēģināt arī līdz četriem ieprogrammētiem priekšlikumiem. Meklēšanai paredzētas 15 sekundes pēc ielādes un 1 024 MiB procesu koka atmiņas. Līmenis raksturo faktiski atrasto soļu virkni. Rezultātā atsevišķi redzams, vai izdevās neatkarīgi pamatot mērķi un katru izdrukāto soli. [Vietējā skenera mērījumi un robežas](../results/scanner-live/)

## Sava krājuma pārbaude

Projekta Python vidē sagatavo JGEX teksta datni. Katram uzdevumam paredzētas divas rindas — unikāls nosaukums un figūras konstrukcijas kopā ar pierādāmo apgalvojumu. Ja avotā pēc `|` ierakstīts zināmais palīgpunkts, skeneris to atdala, pirms sāk meklēšanu. Atbildē saglabā arī sākotnējo ievadi. Pirmā komanda pārbauda pierakstu un parāda darba apjomu. Otrā **veic meklēšanu** un rezultātu saglabā norādītajā jaunajā datnē.

```sh
python -m bench.scanner_solver mani-uzdevumi.txt --domain inscribed_angles circle_radii --ar angles none --plan
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m bench.scanner_solver mani-uzdevumi.txt --domain inscribed_angles circle_radii --ar angles none --output rezultati.json
```

Lai salīdzinātu atrastos paņēmienus, skenera sadaļā **Apskatīt sava skenējuma rezultātus** atver `rezultati.json`. Izvēlies režīmu un atver uzdevumu. Redzēsi atkārtojumus, garāko pamatojuma ķēdi un katra izmantotā paņēmiena biežumu savā atlasē. Rezultātu datne paliek pārlūkā.

Ar `--policy deduction one_point` var vienā piegājienā salīdzināt meklēšanu ar dotajiem punktiem un iespēju pievienot vienu punktu. Katrai izvēlei kopsavilkumā redzams, cik uzdevumu iesniegts, cik saņēmuši I vai II līmeni un cik palikuši bez vērtējuma. Atsevišķi uzskaitītas neatkarīgi pārbaudītās soļu virknes. Rezultātu datne satur arī pašas izdrukas, ierobežojumus, kļūdas un kontrolsummas. Pēc pārtraukuma to pašu komandu var palaist vēlreiz, lai turpinātu no saglabātajiem mēģinājumiem. Atkārtotam pabeigtam mērījumam izvēlas citu izvades datni. [Krājuma apstrādes programma](../bench/scanner_solver.py)

Pilno katalogu mašīnlasāmā formā izvada `python -m ddar.domains`. Komanda `python -m ddar.domains --domain tangents --ar angles` izvada tieši «Pieskare un horda» dzinēja konfigurāciju ar leņķu algebru.

## Sākotnējā eksperimenta trīs kopas

| Kopas identifikators | Ieslēgto likumu skaits | Saturs |
|---|---:|---|
| `full` | 70 | Newclid 58 noklusējuma likumi ar 12 papildinājumiem. |
| `circles` | 29 | Hordu, pieskaru, ievilktu un centra leņķu īpašības, vienādsānu trijstūri un palīglikumi. |
| `no_similarity` | 59 | Izņemti 11 līdzības likumi. Divi atstātie likumi ļauj iegūt līdzību no jau zināmas trijstūru vienādības. |

Arhīva eksperiments izmantoja katru no šīm trim kopām ar abām algebras tabulām vai bez tām. Tā meklēšanai atvēlēja 60 sekundes un 2 048 MiB atmiņas. Par dzinēja spēju atrast risinājumu tieši 20 jaunajās tēmās nepieciešami jauni mērījumi. [Nemainītās vēsturisko režīmu datnes](../ddar/configs/domains/) · [Rezultāti un kas tajos ieskaitīts](rezultati.md) · [Agrākie dzinēja pārbaudes rezultāti](../ddar/results/)

<a id="frozen-latvian-scan-design"></a>

## Latvijas skenēšanas plāns

Pirms Latvijas uzdevumu skenēšanas fiksēja 18 konfigurācijas. Katrā no sešiem likumu un algebras variantiem vispirms pārbauda dedukciju sākuma figūrā, tad variantu ar ieprogrammētiem punktiem un visbeidzot variantu ar modeli un ieprogrammētajiem punktiem. Kombinētajā meklēšanā pirmais ieteikumus dod `mid` modelis. Zīmējuma sēkla ir 0. Konfigurāciju, sešu likumu failu un modeļa svaru kontrolsummas glabā plāna manifestā. To var atjaunot ar `python -m bench.latvia.scan_plan /tmp/zpd-domain-plan` un salīdzināt iegūto `manifest.json` ar sākotnējo. [Fiksētais manifests](../results/latvia-domain-plan.json)

<a id="scan-the-accepted-latvian-translations"></a>

## Kā atkārtot skenēšanu

No pārbaudīto tulkojumu tabulas sākotnēji izvēlējās 65 ar `accepted` atzīmētus sacensību ierakstus. Katru pārbaudīja 18 režīmos, kopā iegūstot 1 170 mērījumus. Diviem sacensību ierakstiem bija vienāda formalizācija. Vēlākā salīdzināšana ar avotu atklāja arī neatbilstošu mērķi vienā formalizācijā. Atkārtojot sākotnējo eksperimentu, izmanto tajā fiksēto ievadi. [Sākotnējais arhīvs un vēlākā avotu pārbaude](../results/latvia-domains/)

Sagatavo [norādīto vidi](README.md#reproduce-the-latvian-domain-scan) un palaiž komandu no atbilstošās versijas darba kopijas saknes. `ZPD_OUTPUT` norāda uz mapi, kurā saglabāt mērījumus.

```sh
PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python -m bench.latvia.scan "$ZPD_OUTPUT/latvia-domain-scan"
```

Ar `--prepare-only` pārbauda vidi, svarus un ievadi. Katrs pabeigtais mēģinājums saglabā savu izdruku vai apstāšanās iemeslu, likumu un resursu skaitītājus un pievienotās konstrukcijas. Datnes atrodas zem `records/`, sadalītas pēc konfigurācijas un uzdevuma identifikatora. Pēc pārtraukuma to pašu komandu var palaist vēlreiz. Mainot uzdevumu tekstus, programmas versiju vai iestatījumus, izmanto jaunu izvades mapi. Konkrētu sagatavotu konfigurāciju var nodot arī `bench/sweep.py`, katrai saglabājot atsevišķu rezultātu datni.

## Kā pārbaudīja taisņu un riņķa līniju sakritību

Sākotnējai skenēšanai izmantoja `c5ae501`. Newclid 3.0.1 dažos uzdevumos apstājās ar kļūdu `TypeError: unhashable type: 'LineMerge'`. Citā gadījumā dzinējs izdrukāja vienīgi pēdējo no vairākiem faktiem, kas bija vajadzīgi, lai pamatotu divu taisņu sakritību. Piemēram, no tā, ka A, B, D un A, D, E katrs ir punktu trijnieks uz vienas taisnes, var secināt, ka arī B, D un E atrodas uz vienas taisnes, ja A un D ir dažādi punkti. Labotais dzinējs izdrukā abas sākotnējās sakarības un pamato kopīgo punktu atšķirību. Riņķa līniju sakritībai tas pārbauda trīs kopīgus punktus, kuri neatrodas uz vienas taisnes. [Pāru salīdzinājums](../results/latvia-domains/completed/) · [Precīzu koordinātu pārbaude](../results/latvia-domains/exact-coordinates/)

Atkārtošanas programma atlasa sākotnējos ierakstus ar šo kļūdu vai ar taisņu un riņķa līniju apvienošanas soli izdrukā. Tā pārbauda ievades un vides kontrolsummas, un katram jaunajam mērījumam pievieno sākotnējā ieraksta kontrolsummu. `--limit 4` ļauj izmēģināt ne vairāk kā četrus jaunus gadījumus. Kopsavilkums ir datnē `report.json`. Šo komandu palaiž labotās versijas darba kopijā.

```sh
PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python -m bench.latvia.retry_merges "$ZPD_OUTPUT/latvia-domain-scan" "$ZPD_OUTPUT/merge-retries"
```
