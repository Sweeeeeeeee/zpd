# Latvijas olimpiāžu uzdevumu krājums

Krājumā apkopoti Latvijas matemātikas olimpiāžu uzdevumi no 1973./74. līdz 2025./26. mācību gadam un Latvijas atlases uz Baltijas ceļa un Starptautisko matemātikas olimpiādi. Katram uzdevumam saglabāts teksts latviski un saite uz LU A. Liepas Neklātienes matemātikas skolas avotu. Skenera eksperimentam no krājuma atlasīja 80 kandidātus. Datoram saprotamā pierakstā pieņemti 65 sacensību ieraksti. [NMS olimpiāžu arhīvs](https://www.nms.lu.lv/arhivs-un-materali/uzdevumu-arhivs/olimpiazu-uzdevumu-arhivs/) · [Starptautisko sacensību atlases](https://www.nms.lu.lv/arhivs-un-materali/uzdevumu-arhivs/starptautisko-sacensibu-uzdevumu-arhivs/) · [Atlases lēmumi](geometry_translated/status.csv)

| Sacensības | Visi uzdevumi | Ģeometrija |
|---|---:|---:|
| Valsts olimpiāde | 1 275 | 374 |
| Novada jeb agrāk rajona olimpiāde | 1 847 | 425 |
| Skolas jeb sagatavošanās olimpiāde | 1 125 | 227 |
| Atklātā matemātikas olimpiāde | 1 956 | 432 |
| Atlase uz Baltijas ceļu un IMO | 130 | 40 |
| **Kopā** | **6 333** | **1 498** |

## Kā atrast uzdevumu

[Visā krājumā](all/) uzdevumi sakārtoti pēc sacensībām, gada, klases un uzdevuma kārtas numura. [Ģeometrijas atlasē](geometry/) ir relatīvās saites uz atzīmēto uzdevumu failiem. Katra uzdevuma tekstu glabā vienā vietā — mapē `all/`. Ja sistēma neatbalsta simboliskās saites, teksta atrašanai var izmantot [rādītāja](index.csv) aili `path` un filtru `geometry`. Gan plaknes ģeometrijas, gan stereometrijas ieraksti ietilpst šajā atlasē. [Risinātāja ievadēs](geometry_translated/) ir tikai eksperimentam sagatavotie uzdevumi un materiāli to pārbaudei. [Rādītājā](index.csv) ir viens ieraksts par katru uzdevumu, tā avotu un atzīmēm par teksta ieguves kvalitāti.

Piemēram, [2022. gada Atklātās matemātikas olimpiādes sešstūris](all/open/2021-22_47/grade09/p3.md) atrodams mapē `open`, mācību gada un olimpiādes numura mapē `2021-22_47`, 9. klases mapē `grade09`. Lejupielādētajā tekstā uzdevumam ir arī sākotnēji drukātais numurs 9.3. Ja pasākuma gads un mācību gads atšķiras, par pamatu ņem avota lauku `season`.

Dažām valsts olimpiādēm ir otrā diena (`day2`) vai papildsacensības (`extra`). Kopīgas klašu grupas apzīmē, piemēram, ar `grade08-09`. Atlases uzdevumi ir mapē `tst`. Starptautisko sacensību uzdevumi ārpus Latvijas atlases šajā krājumā nav iekļauti.

## Avotu kvalitāte

Uzdevumi automātiski nolasīti no pusgadsimta laikā veidotiem PDF un Word dokumentiem. Veco Word failu formulu attēli tekstā var parādīties kā `[formula]`. Zīmējumi jāskatās oriģinālā. Automātiskās pārbaudes atzīme ir 1 392 uzdevumiem, tostarp 283 ģeometrijas uzdevumiem. Katra faila sākumā lauki `originals` un `solutions` ved uz rīkotāju publicētajiem materiāliem. Divi ieskenētie dokumenti bez teksta slāņa krājumā izlaisti. 2023. gada Baltijas ceļa atlases teksts ņemts no atrisinājumu faila bojāto fontu dēļ.

Ģeometrijas klasifikācija sākas ar atslēgvārdiem. Dažus kombinatorikas uzdevumus ar ģeometrisku zīmējumu pēc atslēgvārdiem nevar droši atšķirt. Labojumus saglabā [klasifikācijas izņēmumu tabulā](geometry_overrides.csv). Pēc salīdzināšanas ar avotiem labots arī 2008./09. gada valsts olimpiādes divu sleju sajaukums un 2007./08. gada sagatavošanās olimpiādes uzdevumā atjaunota perpendikula zīme. Sākotnējā klasifikācijā bija 1 499 ģeometrijas ieraksti. [Salīdzinājums ar avotiem](geometry_translated/REVIEW.md#findings-for-the-six-selected-translations)

## Krājuma atjaunošana

No repozitorija saknes var apskatīt jau sagatavotā krājuma apjomu. Lejupielāde un salikšana vajadzīga tad, ja atkārtoti iegūst avota dokumentus. PDF nolasīšanai izmanto Poppler, vecajiem Word failiem arī LibreOffice. `build` vispirms sagatavo visu jauno krājumu blakus esošajam. Ja jaunajā izdevumā trūkst kaut viena iepriekš reģistrēta uzdevuma, programma nosauc trūkstošos identifikatorus un saglabā iepriekšējo krājumu. Ja avota fails trūkst, cits izdevums var to aizstāt, ja tajā atrasti visi trūkstošā avota agrākie uzdevumi. Pēc sekmīgas izveides programma nomaina `all/`, `geometry/` un `index.csv`. Risinātāja ievades glabājas atsevišķā mapē. [Apstrādes kods](../../bench/latvia/build.py) · [Teksta ieguves un klasifikācijas testi](../../tests/test_latvia.py)

```sh
python -m bench.latvia report
python -m bench.latvia fetch
python -m bench.latvia build
```
