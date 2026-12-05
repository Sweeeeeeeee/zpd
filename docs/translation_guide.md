# No olimpiādes teksta līdz ģeometrijas skenera ievadei

Vispirms no oriģinālā uzdevuma pieraksta dotos nosacījumus un mērķi. Tikai tad izvēlas Newclid (JGEX) konstrukcijas. Datoram jāsaņem tie paši pieņēmumi, ar kuriem drīkst sākt risinātājs. Zīmējums un iepriekš zināms skaitlisks iznākums palīdz atrast kļūdas. Tie nevar aizstāt salīdzinājumu ar uzdevuma tekstu. [Avotu pārbaudes procedūra](translation_guide.md#avota-parbaude) · [Sešu pierakstu pārbaude pret avotiem](../results/latvia-audit/delegated-review/)

## Konstrukcija un mērķis

```text
a b c = triangle a b c; h = orthocenter h a b c; d = reflect d h b c ? cyclic a b c d
```

Šeit sāk ar brīvi izvēlētu trijstūri ABC. Pēc tam konstruē ortocentru H un tā atspulgu D pret taisni BC. Aiz jautājuma zīmes prasa parādīt, ka A, B, C un D atrodas uz vienas riņķa līnijas. Punktus nosauc ar mazajiem burtiem. Katrs jaunais punkts drīkst izmantot jau uzbūvētos punktus. Klauzulas atdala ar semikolu. Vairāki nosacījumi vienas klauzulas labajā pusē var definēt krustpunktu. [Piemēra datne](../problems/examples/orthocenter_reflection.txt)

Par sākuma figūru izvēlas vispārīgu trijstūri, četrstūri vai brīvus punktus, ja vien avots tieši neprasa īpašu formu. Piemēram, ievadot vienādsānu trijstūri vispārīga trijstūra vietā, var iegūt patiesu secinājumu tikai īpašā gadījumā. Pirms pārrakstīšanas ir vērts atsevišķi saskaitīt figūras brīvos formas parametrus un salīdzināt tos ar datora pierakstu. [Faila formāts un sākotnējā atlase](#arhiva-procedura)

## Biežāk lietotās konstrukcijas

| Uzdevumā dotais | Newclid pieraksts |
|---|---|
| Nogriežņa AB viduspunkts | `m = midpoint m a b` |
| No A pret taisni BC novilkta perpendikula pamats | `d = foot d a b c` |
| Trijstūra ortocentrs, apvilktās vai ievilktās riņķa līnijas centrs | `h = orthocenter h a b c`, `o = circle o a b c`, `i = incenter i a b c` |
| Punkts uz taisnes AB | `on_line x a b` |
| Punkts uz taisnes caur A, kura ir perpendikulāra vai paralēla BC | `on_tline x a b c` vai `on_pline x a b c` |
| Punkts uz riņķa līnijas ar centru O caur A | `on_circle x o a` |
| Punkts uz ABC apvilktās riņķa līnijas | `on_circum x a b c` |
| Punkts uz riņķa līnijas ar diametru AB | `on_dia x a b` |
| Punkts uz AB vidusperpendikula | `on_bline x a b` |
| Taisņu AB un CD krustpunkts | `x = on_line x a b, on_line x c d` |
| A atspulgs pret taisni BC vai pret punktu B | `x = reflect x a b c` vai `x = mirror x a b` |
| Punkts X, kuram ∠XAB = ∠EDC, ievērojot orientāciju | `on_aline x a b c d e` |
| Pieskaršanās punkti no A riņķa līnijai ar centru O caur B | `x y = tangent x y a o b` |
| A pārnese par vektoru no C uz B | `x = shift x a b c` |
| Paralelograma ABCX ceturtā virsotne | `x = parallelogram x a b c` |
| Norādīts virzīts leņķis starp BA un BX | `x = s_angle a b x 45o`. Jaunais punkts argumentu sarakstā ir pēdējais. |
| Punkts ar prasītu orientētu leņķu sakarību uz loka caur A, B | `eqangle3 x a b d e f` |
| Fiksēts punkts uz pieskares punktā T riņķa līnijai ar centru M | `u = psquare u t m` |
| Otrs taisnes AB un riņķa līnijas ar centru O caur B krustpunkts | `x = intersection_lc x a o b` |
| Vienādsānu trapece ABCD, kurai AB ∥ CD un AD = BC | `a b c d = iso_trapezoid a b c d` |

Pirms neparasta argumentu izkārtojuma izmantošanas salīdzina to ar konkrētās versijas definīciju. Pieejamās konstrukcijas un to argumentus var izdrukāt šādi.

```sh
.venv-newclid/bin/python -c 'from newclid.jgex.constructions import ALL_JGEX_CONSTRUCTIONS as A; [print(d.name.value, *d.args) for d in A]'
```

## Kā izteikt mērķi

| Pierādāmais apgalvojums | Mērķis |
|---|---|
| A, B un C atrodas uz vienas taisnes | `coll a b c` |
| Taisnes AB un CD ir paralēlas vai perpendikulāras | `para a b c d` vai `perp a b c d` |
| AB un CD ir vienāda garuma | `cong a b c d` |
| A, B, C un D atrodas uz vienas riņķa līnijas | `cyclic a b c d` |
| Leņķis no AB uz CD vienāds ar leņķi no EF uz GH | `eqangle a b c d e f g h` |
| AB/CD = EF/GH | `eqratio a b c d e f g h` |
| M ir AB viduspunkts | `midp m a b` |
| Trijstūri ABC un PQR ir līdzīgi atbilstošajā virsotņu secībā | `simtri a b c p q r` |

Newclid leņķus starp taisnēm salīdzina pēc moduļa π. Tas nepasaka, uz kuru pusi vērsts stars vai vai punkts ir nogriežņa iekšienē. Vairākus faila mērķus atdala ar semikolu. Vietējā skenera ievades laukā jaunam risināšanas pieprasījumam paredzēts viens mērķis. Krājuma un arhīva režīms saglabā arī vairākmērķu uzdevumus. [Skenera režīmi](../results/scanner-live/)

## Izvēles, kuras var izmainīt uzdevumu

- **Divi krustpunkti.** Taisnei un riņķa līnijai var būt divi krustpunkti. Ja zināms pirmais, otru var uzbūvēt kā otro krustpunktu. Dažkārt vajadzīgo punktu viennozīmīgi nosaka atspoguļojums, paralēlā pārnese vai perpendikula pamats. Izvēli pamato ar dotajiem nosacījumiem.
- **Izliekums, staru virziens un atrašanās vieta.** Uz taisnes novietots punkts var atrasties ārpus nogriežņa. Kvadrāts var atrasties trijstūra iekšpusē, lai gan avots prasa to būvēt ārpusē. Pat `acute_triangle` šajā versijā mēdz uzbūvēt platleņķa trijstūri. Šādas prasības pārbauda neatkarīgi no mērķa. Ja nosacījuma ievadē trūkst, to atzīmē un noskaidro, ko var pierādīt iesniegtajam pierakstam. [Šaurleņķa trijstūru pārbaude](../results/latvia-audit/acute-drawings/)
- **Līdzvērtīga konstrukcija.** Pieskari var uzbūvēt kā taisni caur pieskaršanās punktu perpendikulāri rādiusam. Vienādību AT = TB var izteikt, novietojot T uz AB vidusperpendikula. Ja aizstājumā jau ietverta risinājuma būtiskā ideja, to nevar piedēvēt skenerim. Brīvi izvēlēts punkts palīgtaisnes nosaukšanai var ieviest lieku parametru.
- **Vairākdaļīgs apgalvojums.** Ja avots prasa ekvivalenci, atsevišķi pieraksta un izvērtē abus virzienus. Ja prasa, ka četras virsotnes veido paralelogramu, no vienas pretējo malu paralelitātes vien nepietiek. Arī abu paralelitāšu pārbaudē jāievēro atšķirīgie punkti un avota prasības par neizvirtušu figūru. Vienā Latvijas uzdevumā abi paralelitātes mērķi izpildījās arī četriem punktiem uz vienas taisnes. [Precīzais pretpiemērs](../results/latvia-audit/delegated-review/)
- **Kļūda vai neskaidrība avotā.** Pieraksta gan drukāto versiju, gan pamatoto labojumu un tā iemeslu. Piezīmes `iff:` un `typo:` sākotnējā procedūrā šādus gadījumus novirzīja atsevišķai pārbaudei. Mainītu apgalvojumu rezultātos nedrīkst uzdot par oriģinālo mērķi. [Pārbaudītās avotu atšķirības](../results/latvia-audit/translation-adjudication/)

## Zīmējuma pārbaude

```sh
.venv-newclid/bin/python -m pipeline.check_figure -f problems/examples/varignon.txt --seeds 6
.venv-newclid/bin/python -m pipeline.check_figure -f problems/examples/tangent_chord.txt --seeds 10 --svg /tmp/pieskare.svg
```

Programma veido zīmējumus ar vairākām nejaušības sēklām un pārbauda mērķi tikai pēc zīmējuma izvēles. Ja mērķis neizpildās visos zīmējumos, pārskata konstrukciju, argumentu secību un pašu mērķi. Ja tas izpildās tikai dažos, pārbauda abas iespējamās krustpunkta izvēles un novietojuma prasības. Ja figūru nevar uzbūvēt, pārbauda konstrukciju savietojamību un punktu ieviešanas secību. Sakritušus punktus atzīmē atsevišķi. `--svg` saglabā zīmējumu salīdzināšanai ar oriģinālu. [Skaitliskās pārbaudes programma](../pipeline/check_figure.py)

Desmit izmēģinājuma uzdevumu vēlākajā pārbaudē no 1 280 mēģinājumiem izdevās uzbūvēt 1 222 zīmējumus. Visos tajos izpildījās ievadītais mērķis, bet tikai 758 izpildījās arī pārbaudītie avota novietojuma un punktu atšķirības nosacījumi. Tādēļ secinājumam par olimpiādes uzdevumu pārbauda arī pašus sākuma nosacījumus. [Mērījumi pa uzdevumiem](../results/latvia-audit/translation-adjudication/pilot.md)

## Uzdevumu mapes pārbaude

Katram uzdevumam saglabā atsevišķu failu ar komentāru un vienu konstrukcijas un mērķa rindu. Ar `--check` palaišanas programma izlaiž pierakstus, kuri neiztur skaitlisko pārbaudi. JSON rezultātos reģistrē iznākumu, laiku, lielāko atmiņas patēriņu, meklēšanas dziļumu, rīkus un izmantotās konstrukcijas vai apstāšanās iemeslu.

```sh
.venv-newclid/bin/python -m pipeline.run_folder my_problems/ --config pipeline/configs/default.json --time 120 --memory 3000 --check
```

<a id="arhiva-procedura"></a>

## Kā sagatavoja Latvijas krājuma pierakstus


Katram gadījumam ir sava `.txt` datne. Ceļš zem `problems/latvia/geometry_translated/` saglabā pētījuma identifikatoru. Pirmajā komentārā ir identifikators, nākamajā — no avota teksta novērtētais brīvo formas parametru skaits līdz līdzībai un tā pamatojums. `# notes:` paredzēts nosacījumiem vai pārveidojumiem, kas jāņem vērā, vērtējot datorpierakstu. Ja derīgu rindu nevar izveidot, `# untranslatable:` ļauj saglabāt iemeslu.

```text
# latvia/national/2024-25_75/grade09/p2
# dof: 2 (trijstūrim ABC ir divi formas parametri, pārējos punktus nosaka konstrukcijas)
# notes: nogriezni AB sadala trīs vienādās daļās, punkts D ir tuvākais punktam B
a b c = triangle a b c; e d = trisegment e d a b; m = midpoint m a c; f = on_line f b m, on_line f c d ? cong b f f m
```

Šeit svarīga ir attiecība AD : DB = 2 : 1. Sadalīšanas konstrukcija dod divus punktus. Nosacījumam atbilst otrais, D. M ir AC viduspunkts, F ir BM un CD krustpunkts, mērķis ir BF = FM. Burtu nosaukumus salīdzina ar konstrukciju secību. [Arhivētais pētījuma pieraksts](../problems/latvia/geometry_translated/national/2024-25_75/grade09/p2.txt) · [Avotu un klašu metadati](../problems/latvia/geometry_translated/metadata/)

### Ko pārbaudīja sākotnējā atlasē

| Pārbaude | Kā to veic | Ko tā ļauj pamanīt |
|---|---|---|
| Skaitliski zīmējumi | `python -m pipeline.check_figure -f FAILS --seeds 6` | Vai konstrukciju var uzbūvēt, vai mērķis izpildās visos iegūtajos zīmējumos un vai iznākumu maina krustpunkta izvēle. |
| Brīvās formas parametri | `python -m pipeline.dof FAILS` | Vai datorpierakstā figūrai var būt tikpat daudz brīvības kā avota uzdevumā. Papildu nosacījums vai lieks brīvs punkts var skaitu izmainīt. |
| Apraksts pēc datorpieraksta | Atsevišķs vērtētājs dabiskā valodā apraksta redzamās konstrukcijas, dotos faktus un mērķi. | Vai pieraksts izsaka citu, iespējams, arī patiesu uzdevumu. |
| Salīdzinājums ar avotu | Cits vērtētājs pārbauda iegūto aprakstu pret latviešu tekstu. | Izmainītu secinājumu, sašaurinātu gadījumu vai trūkstošu nosacījumu. |

Sākotnēji vienu uzdevumu atsevišķi pārrakstīja divi MI tulkotāji (arhīvā versijas `A` un `B`). Katram bija jāsaskaita brīvie parametri pirms tulkošanas, jāsagatavo pārbaudāms fails un jāpamato neatrisinātās grūtības. Trešais MI saņēma tikai datorpierakstu un to atstāstīja angliski. Ceturtais salīdzināja šo aprakstu ar olimpiādes tekstu un atzīmēja `same` vai aprakstīja atšķirību. Sākotnējie MI uzdevumu teksti un seši toreiz izmantotie piemēri saglabāti [procedūras versijā, ar kuru strādāja tulkotāji](https://github.com/Sweeeeeeeee/zpd/blob/0d4016206d3fcc6fde067c1d5c86e1197211b3e8/docs/translation_kit.md). Vietējā darba kopijā to var izlasīt ar `git show 0d4016:docs/translation_kit.md`.

Sākotnējā automātiskā pieņemšana prasīja abu versiju pārbaudes, apraksta sakritību un vienādu risinātāja iznākumu. Atšķirīgi gadījumi nonāca vērtēšanas rindā. Arhīvs glabā katras versijas izcelsmi, mērījumu un lēmumu. [Lēmumu piemērošanas programma](../bench/latvia/translation_status.py) · [Sākotnējo kandidātu reģistrs](../problems/latvia/geometry_translated/status.csv)

### Kas jāņem vērā nākamajos uzdevumos

Daļu nosacījumu var atjaunot ar viennozīmīgu konstrukciju. Citos gadījumos vajadzīgs atsevišķs zīmējuma novietojuma vai neizvirtušas figūras nosacījums. Piemēram, divu taisņu krustpunktu var atrast arī tad, ja vajadzīgais krustpunkts neatrodas prasītā nogriežņa iekšienē. Ar zīmējumu skaitu, atbilstošu brīvības pakāpju skaitu vai diviem sakritušiem MI atzinumiem vien teorēmas atbilstība vēl nav pierādīta. [Desmit izmēģinājuma pierakstu mērījumi](../results/latvia-audit/translation-adjudication/pilot.md)

Ja oriģinālā ir laukumi, perimetrs, nogriežņu summa vai ekvivalence ar algebrisku nosacījumu, vispirms pārbauda, vai to vispār iespējams saglabāt ar atbalstītajām konstrukcijām un mērķiem. Piemēram, garumu summu dažkārt var realizēt ar pagarinājumu un riņķa līniju. Aizstājumam jābūt izskaidrojamam no dotā un jāaptver sākotnēji prasītie gadījumi. Atteikumam un atsevišķi labotai teorēmai katrai saglabā savu pamatojumu. [Lēmumi par turpmāko lietošanu](../results/latvia-audit/delegated-review/dispositions.json)

<a id="avota-parbaude"></a>

## Avota pārbaudes ceļvedis

Šī ir procedūra cilvēkam, kurš grib patstāvīgi pārbaudīt agrāk sagatavotās formalizācijas. 2026. gada 29. novembrī projekta autors atlikušo pārbaudi uzticēja MI. Divi MI vērtētāji vispirms atsevišķi izlasīja avotus. Viņu atzinumi par sešiem iepriekš atlasītiem ierakstiem un vēlāk pieņemtie lēmumi par desmit izmēģinājuma un desmit atliktajiem ierakstiem ir saglabāti [pārbaudes arhīvā](../results/latvia-audit/delegated-review/).

No repozitorija saknes ar Python 3.11 vai jaunāku versiju palaiž interaktīvo ceļvedi. Tam pietiek ar pētījuma datnēm. Oficiālo nosacījumu var atvērt pēc saites vai lasīt iepriekš saglabātā dokumentā.

```sh
python -m bench.latvia.human_review guide
python -m bench.latvia.human_review status
```

Ceļvedis lūdz ievadīt vārdu un apliecināt, ka atzinumu sniedz pats vērtētājs. Pēc katra pabeigta avota lasījuma vai atzinuma tas privāti saglabā padarīto datnē `~/.local/state/zpd/human-review.json`. Ar `:q` var iziet un nākamajā reizē turpināt ar `guide`. Ar `:skip` var atlikt atsevišķu gadījumu. Cita vērtētāja darbam vai citai pētījuma versijai atsevišķu datni norāda ar `--draft` pirms apakškomandas.

<a id="source-first"></a>

### Vispirms izlasa uzdevumu

Ceļvedis aptver 24 uzdevumu identifikatorus. Tajos apvienoti desmit sākotnējā izmēģinājuma ieraksti, desmit atliktie pieraksti un seši neatkarīgai pārbaudei iepriekš izvēlēti ieraksti. Diviem gadījumiem ir divi pārbaudes mērķi. To avota piezīmes ir kopīgas, atzinumu par katru mērķi glabā atsevišķi. Klašu un sacensību apzīmējumi seko avotu reģistram, kurā diviem valsts olimpiādes uzdevumiem izlabota klase. [Avotu reģistrs](../problems/latvia/geometry_translated/metadata/)

1. Izlasa oficiālo uzdevumu, norāda lappusi un uzdevuma numuru vai līdzvērtīgu norādi Word dokumentā. Saviem vārdiem pieraksta dotos nosacījumus un precīzo mērķi. Pārbauda leņķu virzienu, punktu secību, atrašanos figūras iekšienē, nosacījumus par atšķirīgiem punktiem un citus ierobežojumus. Ja jāpierāda ekvivalence, pieraksta abus virzienus.
2. Neatkarīgajai pārbaudei pirms datorpieraksta atvēršanas norāda iepriekšējo saskari ar uzdevumu. `unseen` nozīmē, ka vērtētājs nav piedalījies pieraksta veidošanā vai vērtēšanā un nav redzējis piedāvāto tekstu, iepriekšējos MI atzinumus vai dzinēja rezultātu. Ja pieraksts jau redzēts vai neatkarību nevar noteikt, izvēlas `seen` vai `unsure`. Šajā posmā ceļvedis rāda tikai izvērtējamo Newclid rindu.
3. Salīdzina pieņēmumus, konstrukcijas, palīgpunktus, secinājumus un figūras eksistences nosacījumus. `ok` nozīmē, ka atšķirības saglabā avotā paredzēto saturu. `issue` norāda uz būtisku neatbilstību, piemēram, izmainītu mērķi, lieku ierobežojumu vai jau ievadē pievienotu nozīmīgu pierādījuma soli. `unsure` atstāj jautājumu atvērtu. Atzinumā nosauc konkrēto punktu, nosacījumu vai mērķi.
4. Izmēģinājuma gadījumam piedāvātos pierakstus un agrāk pārbaudītos zīmējumus salīdzina ar savām avota piezīmēm. Norāda, vai konstrukcija un izvēlētā pārbaude atbilst avotam, kur vajadzīgs labojums un kas vēl paliek neskaidrs.
5. Atliktajiem gadījumiem pēc patstāvīgā avota lasījuma atver iepriekš savāktos materiālus. Var izvēlēties palaižamu pierakstu, pieprasīt labojumu, noraidīt pierakstu vai atlikt lēmumu. Pieraksta iemeslu. [Formalizēšanas paņēmieni](#konstrukcija-un-mērķis)

Ceļvedis vispirms piedāvā sešus neatkarīgi vērtējamos uzdevumus. Ja ieraksts sakrīt ar izmēģinājuma uzdevumu, iepriekšējās piezīmes kļūst pieejamas pēc patstāvīgā atzinuma saglabāšanas. Vārdu, avota lasīšanu un iepriekšējo saskari apliecina pats vērtētājs.

Komanda `status` neatkarīgi novērtēto gadījumu skaitā iekļauj tos ierakstus, kuri atzīmēti `unseen` un kuriem ir noteikts iznākums. Pietiek ar vienu noteiktu būtisku neatbilstību, lai konstatētu problēmu. Ja būtiska neatbilstība nav atrasta un kaut viens jautājums palicis `unsure`, atzinums paliek atvērts. Kopsavilkumā norāda, par cik no sešiem gadījumiem izdevies iegūt neatkarīgu atzinumu un kuri vēl palikuši atvērti.

<a id="keep-or-export-the-result"></a>

### Kā saglabāt un eksportēt lēmumus

Privātajā datnē paliek vērtētājs, laiks pēc UTC, norādes uz avotiem, atzinumi, lēmumi un vērtēto ievades datņu SHA-256 kontrolsummas. Saglabāšana aizstāj datni tikai pēc sekmīga ieraksta. Vienu melnrakstu vienā brīdī var labot viena ceļveža sesija. Komandas `status` un `export` pārbauda, vai datnes joprojām atbilst vērtētajai pētījuma versijai.

```sh
python -m bench.latvia.human_review export ~/zpd-proposed-decisions.csv
```

Eksportā par atliktajiem pierakstiem ir reģistra ailes `id`, `reviewer`, `decision` un `reason`. Izlaisti gadījumi vai atlikti lēmumi paliek privātajā datnē. Tajā saglabājas arī visi datētie atzinumi par izmēģinājuma uzdevumiem. Ja pieņemtos labojumus pārnes uz krājumu ar `translation_status`, to dara atsevišķā pētījuma darba kopijā, lai vēlāk varētu atkārtot sākotnējos mērījumus.
