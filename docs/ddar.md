# Ģeometrijas secinājumu dzinējs

Skeneris izmanto Newclid 3.0.1. Latvijas eksperimentā bija jāmaina pieļaujamās teorēmas, tāpēc izmantoja **Python dzinēju** ar projekta labojumiem. **Yuclid** ir ātrāks C++ dzinējs ar fiksētu likumu kopu. To atsevišķi izmēģināja uz iepriekš nepierādītiem uzdevumiem. Abu dzinēju rezultāti raksturo atšķirīgus meklēšanas apstākļus. [Likumu kopas](domains.md) · [Yuclid mērījumi](../results/latvia-domains/yuclid-followup/)

## Palaišana

Komandas palaiž no repozitorija saknes ar aktivizētu [projekta vidi](README.md). Ja vide vēl jāsagatavo, `ddar/setup_newclid.sh` pieņem Python 3.11–3.13 un instalē `newclid[yuclid]==3.0.1` un `pyyaml`. Mainīgais `PYTHON` ļauj izvēlēties interpretu, bet `ZPD_VENV` — atsevišķu virtuālās vides mapi. Aktivizētajā vidē Yuclid izpildprogramma ir pieejama meklēšanas ceļā `PATH`. [Vides sagatavošanas skripts](../ddar/setup_newclid.sh)

```sh
source .venv-newclid/bin/activate
python -m ddar.run_examples
python -m ddar.run_examples --config ddar/configs/default.json
python -m ddar.run_examples --file third_party/Newclid/newclid/problems_datasets/imo.txt
```

Pirmā pārbaude izmanto Yuclid, otrā — Python ar noklusējuma likumiem. Katrs uzdevums tiek palaists atsevišķā procesā. Laika robežu maina ar `--timeout`, noklusējums ir 60 sekundes. Rezultātus saglabā `ddar/results/`. Tikai noteiktam piemēram var lietot `--only UZDEVUMA_ID`. [Palaišanas programma](../ddar/run_examples.py)

## Kā dzinējs izvēlas secinājumus

Katram Python likumam ir identifikators, priekšnosacījumi un secinājumi. Likumi glabājas Newclid modulī `newclid/all_rules.py`. No 87 aprakstītajiem likumiem 58 ietilpst šīs versijas noklusējuma kopā. `GeometricSolverBuilder` sakārto likumus pēc identifikatora. `with_rules` ļauj iedot konkrētu sarakstu, bet `with_rules_from_file` pieņem arī noteikta formāta YAML un teksta datnes. [Visi likumi, to nosacījumi un secinājumi](rules.md)

Vienā dedukcijas kārtā Python algoritms `DDARN` izmēģina atļautos likumus un pēc tam algebriskos secinājumus. Tas turpina, kamēr atrod mērķi vai kārtā vairs neiegūst jaunus faktus. Laika un resursu robežas nodrošina projekta risinātāja palaišanas programma. Ja mērķis iegūts, no apskatītajiem faktiem atlasa tos, kuri vajadzīgi izdrukātajā pamatojumā. Tādēļ visu meklējumā pielietoto likumu skaits un gala izdrukas soļu skaits mēra dažādas lietas. [Risinātājs un skaitītāji](../ddar/runner.py) · [Skenera meklēšanas kārtība](ddar.md#paligpunktu-meklesana)

Yuclid likumi ir iekļauti izpildprogrammā. Adapteris `py_yuclid/yuclid_adapter.py` sasaista izdrukātos soļus ar 37 zināmiem likumiem. Ar Python argumentu `with_rules` tos mainīt nevar. Piemēram, Yuclid izmanto `r13`, `r14`, `r55`, `r72` un `r73`, kuru nav Python noklusējuma kopā. Savukārt Python kopa ietver arī Pappa teorēmas likumu `r44`. Salīdzinājumā ar vienu un to pašu ievadi tādēļ jāpieraksta gan dzinējs, gan faktiskā likumu kopa. [Dzinēju salīdzinājums ar vienādiem sākuma nosacījumiem](../results/latvia-domains/native-rule-replay/)

## Algebriskā spriešana

Python dzinējs ar `use_sympy_ar=True` uztur leņķu un attiecību tabulas, kurās jau iegūtās sakarības kombinē ar lineāru vienādojumu izslēgšanu. No tām iegūst, piemēram, paralelitāti, perpendikularitāti, vienādus leņķus, garumus un attiecības. Ar `ar: false` šo darbību var izslēgt. Yuclid adapteris vienmēr atstāj ieslēgtu leņķu un attiecību apstrādi. Tas izsauc izpildprogrammu ar `--mode ddar --disable-ar-dist --disable-ar-squared --disable-eqn-statements --disable-ar-sin`. ZPD izmantotajā Python saskarnē šī izvēle ir fiksēta. [Izmantotie iestatījumi](../ddar/rule_config.py) · [Algebrisko soļu pārbaude](../results/latvia-domains/printed-ar-audit/)

## Likumu izvēle un piemēra pārbaude

`enabled_rules` var norādīt ar identifikatoru sarakstu, `"default"` vai `"all"`. No šīs kopas izņem sarakstā `disabled_rules` norādītos likumus. Lauks `ar` pieņem `true` (abas algebras tabulas), `false` (bez algebras), `"angles"` (tikai leņķi) vai `"ratios"` (tikai garumu attiecības). Laukā `engine` izvēlas `python` vai `yuclid`. Konfigurācijas ielādes laikā programma pārbauda likumu identifikatorus. Yuclid pieņem vienīgi tam paredzēto noklusējuma režīmu ar ieslēgtu algebru. [Konfigurācijas](../ddar/configs/) · [Fiksētā Latvijas eksperimenta konfigurācijas](domains.md#frozen-latvian-scan-design)

`RuleCoverageWarning` norāda, ka pēc likumu izņemšanas kādu konstrukcijas pieņēmumu vairs neizmanto neviens atļautais likums vai ka neviena likuma secinājums nevar tieši dot noteikta veida mērķi. Aprēķinā atsevišķi ievēro algebras atbalstītās sakarības un skaitliski pārbaudāmos nosacījumus. Brīdinājums raksturo likumu kopu. Konkrētam uzdevumam mērķis jau var būt dots vai arī risinājums var iztikt bez attiecīgā soļa.

```sh
python -m ddar.compare_rules -p orthocenter_consequence_aux ddar/configs/*.json
python -m ddar.compare_rules -s 'a b c = triangle a b c; h = on_tline h b a c, on_tline h c a b ? perp a h b c' ddar/configs/*.json
```

Pirmajā komandā salīdzina arhīva piemēru, otrajā tieši ievada trijstūri un divu augstumu krustpunktu. Mērķis ir trešā augstuma perpendikularitāte pret pretējo malu. Rezultātos `fired` uzskaita meklēšanā iegūtos faktus, `proof` — gala pierādījuma soļus. Vienkāršajā salīdzinātājā Yuclid ailē `rules` redzams konfigurācijas noklusējuma skaitlis 58, lai gan izpildprogramma lieto savu kopu. [Salīdzināšanas programma](../ddar/compare_rules.py)

## Ko atklāja 74 sākotnējie piemēri

Vispirms pārbaudīja Newclid piemēru krājumu ar sēklu 0. Yuclid atrada 60 risinājumus, septiņos gadījumos beidza darbu ar kļūdu un septiņos nesasniedza mērķi. Četri negatīvie piemēri `breaking_cc_*` ir apzināti neuzbūvējamas figūras. Trīs citi uzdeva Yuclid neatbalstītu mērķi (`npara`, `ncoll` vai `acompute`). Pirmajā Python izmēģinājumā ar vienu labojumu izdevās atrisināt 37 uzdevumus. Pēc pieciem labojumiem ar noklusējuma likumiem atrisināto skaits pieauga līdz 50. [Sākotnējā Python izdruka](../ddar/results/examples_python.txt) · [Python pēc labojumiem](../ddar/results/examples_python_fixed.txt) · [Yuclid izdruka](../ddar/results/examples_yuclid.txt) · [Salīdzinājums visām kopām](domains.md)

Projektā laboja šādus gadījumus, saglabājot izmantotās Newclid pakotnes versiju.

- Likumu priekšnosacījumos `diff A B C` prasa visus trīs punktus savstarpēji atšķirīgus. Ielādējot likumus, pierakstu izvērš trīs pāru pārbaudēs.
- Attiecību tabulā laboja konstanta garuma iegūšanu, kas varēja beigties ar `cannot unpack non-iterable Symbol`.
- Trijstūru līdzības likumu `r52` un `r53` piemērošanā izlaiž nederīgas virsotņu atbilstības.
- Sagatavojot izdruku, dzinējs atgūst saglabātajā algebras faktā trūkstošos priekšnosacījumus, ja algebras modulis tos var pamatot. Trijstūru vienādības likumus `r77` un `r78` piemēro arī iespējamiem atbilstošo virsotņu pārsaukumiem.
- Vēlāk Latvijas skenējumā izdalīja taisņu apvienošanas kļūdas. Labotais dzinējs pamato, ka līnijām ir vajadzīgie kopīgie punkti. Sākotnējie un atkārtotie mēģinājumi saglabāti atsevišķi. [Dzinēja labojumi](../ddar/engine.py) · [Taisņu un riņķa līniju sakritības pārbaude](../ddar/incidence.py) · [Atkārtojumu arhīvs](../results/latvia-domains/completed/)

## Versijā fiksētās skaitliskās izvēles

Newclid 3.0.1 skaitliskai salīdzināšanai izmanto `ATOM = 1e-7`, `REL_TOL = 1e-3` un daļas saucēja robežu `MAX_DENOMINATOR = 1_000_000`. Pēc noklusējuma vienu konstrukcijas klauzulu mēģina izveidot līdz piecām reizēm, bet figūras būvēšana līdz mērķa skaitliskai izpildei var aizņemt līdz 100 mēģinājumiem. Koordinātu sēklas fiksēšana palīdz atkārtot zīmējumu. Dzinējā ir 88 JGEX konstrukciju definīcijas un 33 sakarību tipi. Konstrukcijas nosaka Python objekti `JGEXDefinition`, kurus var nomainīt ar `JGEXProblemBuilder.with_defs`. Skaitliski izdevies zīmējums ir noderīga ievades pārbaude. Vispārīgam apgalvojumam vajadzīgs pamatojums visiem avotā pieļautajiem gadījumiem. [Avotu un zīmējumu pārbaudes robežas](apraksts.md)

<a id="paligpunktu-meklesana"></a>

## Kā skeneris meklē palīgpunktus

Ja sākuma figūrā neizdodas iegūt mērķi, meklētājs secīgi pieprasa atļauto rīku priekšlikumus, atmet atkārtojumus un izveido atsevišķu meklēšanas zaru katrai jaunai konstrukcijai. Katrā zarā dedukciju sāk no papildinātās figūras. [Meklēšanas algoritms](../pipeline/search.py) · [Eksperimenta metode](apraksts.md)

### Kas piedāvā un kas pārbauda

| Rīks | Darbība |
|---|---|
| `DDARTool` | Darbina Newclid ar izvēlēto likumu kopu un algebriskajiem iestatījumiem. Saglabā meklēšanas iznākumu, pierādījuma tekstu un izmantotos likumus. |
| `HeuristicsTool` | Piedāvā viduspunktus, apvilktās riņķa līnijas centrus un perpendikulu pamatus. Vispirms aplūko konstrukcijas, kas saistītas ar vairākiem mērķa punktiem. [Rīku kods](../pipeline/tools.py) |
| `TransformerTool` | Geo-LM izvēlas iespējamos konstrukcijas turpinājumus. Atbildes pārveido par risinātājam saprotamiem soļiem. [Vietējais modelis](models.md#geo-lm) |
| `HFLMTool` un `AG1Tool` | Ārējo modeļu atbildes nodod tam pašam konstrukciju pārbaudes procesam. AlphaGeometry valodas modelis darbojas savā programmas vidē. [Modeļu salīdzinājums](models.md) |

Vietējam modelim vajag nosacījumus par katru punktu (GenesisGeo pierakstu). Tāpēc skeneris pārveido konstrukciju, ievada to modelī un mēģina atbildi pārvērst atpakaļ. Piemēram, sakarība `coll` ļauj piedāvāt jaunu punktu uz taisnes ar `on_line`. Vienāda attāluma nosacījumam var atbilst atšķirīgas konstrukcijas atkarībā no tā, kuros argumentos ir jaunais punkts. Ja atbildei nevar izveidot atbalstītu konstrukciju, to neizmēģina kā risinātāja ievadi. [Pārveidošanas kods](../pipeline/translate.py)

### Meklēšanas robežas

`max_depth` nosaka, cik secīgus priekšlikumus atļauts pieņemt vienā zarā. `branching` ierobežo vienā reizē mēģināmo atšķirīgo konstrukciju skaitu. `max_frontier` ierobežo nākamajā kārtā turpināmo zaru skaitu. Atsevišķi norāda maksimālo dedukcijas izsaukumu skaitu (`max_ddar_calls`) un laiku sekundēs (`time_limit`). Secība, kādā rīki piedāvā punktus, ietekmē to, kuri priekšlikumi iekļūst ierobežotajā meklējumā. [Konfigurācijas](../pipeline/configs/) · [Latvijas mērījuma konkrētie nosacījumi](../results/latvia-domain-plan.json)

Lai apstrādātu vienu ievadi aktivizētā vidē, no repozitorija saknes var darbināt, piemēram, šādu komandu. Ar `--json` iegūst arī izmantotos rīkus, likumus, palīgkonstrukcijas, izpildes laiku un apstāšanās iemeslu.

```sh
python -m pipeline.search --config pipeline/configs/default.json \
  -s "a b c = triangle a b c; h = on_tline h b a c, on_tline h c a b ? perp a h b c"
```

Ja izveido jaunu priekšlikumu rīku, tas manto `Tool` saskarni. Metode `run(state)` var atgriezt `AuxConstruction` sarakstu ar konstrukcijām un to avotu. Rīku konfigurācijā norāda klasi un iekļauj tās nosaukumu sarakstā `proposer_order`. Savukārt pierādījumam, kuru lietotājs redz skenerī kā neatkarīgi pārbaudītu, papildus meklējumam vajadzīga mērķa un soļu pārbaude. [Rīku saskarne](../pipeline/tools.py) · [Skenera pārbaude](../bench/scanner_replay.py)
