# ZPD rezultāti un turpinājums

[PowerPoint ar 21 slaidu](../zpd_darbs/prezentacija/prezentacija.pptx) · [Darba LaTeX avots](../zpd_darbs/darbs/zpd.tex)

Pirmie desmit slaidi paredzēti priekšaizstāvēšanas mutiskajam ziņojumam. Pārējie vienpadsmit ir pierādījumu un mērījumu pielikums.

**Skeneris ar mazu resursu budžetu.** Vienā procesora kodolā un ar 1 GiB atmiņas robežu katram mēģinājumam salīdzināja trīs likumu kopas un divus palīgpunktu režīmus. 64 Latvijas arhīva ierakstiem bija 82 mērķi, kopā 492 mēģinājumi. Divos no 32 atlasītajiem uzdevumiem pilnu vienas tēmas izdruku ieguva tikai ar riņķa līniju likumu kopu. Abos izdrukātajos izvedumos pietika ar vienādsānu trijstūru likumiem. Neatkarīgais pārbaudītājs nevienam ierakstam neapstiprināja visus soļus. SS2 ARM atkārtojumā 12 iepriekš izvēlētiem ierakstiem abās ierīcēs sakrita gan soļu ieguves iznākumi, gan iegūto izdruku signatūras. [Mērījuma apraksts un dati](../results/difficulty/dec09-low-resource/) · [ARM atkārtojums](../results/difficulty/dec09-arm/)

**Viegla ceļa kritēriji.** Skeneris meklē minimālo izmantoto likumu tēmu pārklājumu un salīdzina arī algebras veidus, pievienotos punktus un garāko pamatojuma ķēdi. Vienā uzdevumā var saglabāt vairākus ceļus ar dažādām priekšrocībām. [Arhīva profili](../results/difficulty/archive-profiles.json) · [Minimālais kopu pārklājums](https://optimization.cbe.cornell.edu/index.php?title=Set_covering_problem) · [Pareto metode](https://link.springer.com/article/10.1007/s42979-020-00265-1)

**Atliktā GenesisGeo testkopa.** Visus četrus saņemtos kontrolpunktus vērtēja 1983 vienādos piemēros. Pārtrauktā Medium 5750. soļa kontrolpunkts deva 1255 precīzas sakritības starp četriem piedāvājumiem. Sadalījums pēc atsauces konstrukcijā pievienoto punktu skaita parāda, ka viena punkta paraugus atkārtot izdevās biežāk. Atšķirīgās sēklas un nepabeigtā Medium apmācība ierobežo arhitektūru salīdzinājumu. [Mērījumi pa palīgpunktu grupām](../results/difficulty/dec09-model-test/top-four-by-reference-points.json)

**Kaggle apmācības atkārtojums.** Abi Medium varianti ar sēklu 2 un FP32 pabeidza 10 000 soļus un tika pārbaudīti vienā 1983 piemēru kopā. Parauga konstrukcija starp četriem ieteikumiem sakrita abiem 1244 piemēros, tikai Medium 134 un tikai Medium ar SwiGLU 131 piemērā. Prezentācijas testu diagrammā lietoti šie abi pabeigtie kontrolpunkti, kā arī arhīva Small un Large rezultāti. [T4 apmācības žurnāli un testu dati](../results/compare-cloud/dec09-t4-training/) · [Dati prezentācijas diagrammai](../results/difficulty/dec09-model-test/top-four-current.json)

**Modeļa darbības piemērs.** JGEX L058-9 atkārtojumā dedukcijas kontrole izsmēla meklējumu, bet Geo-LM mini ieteica AB viduspunktu F. Newclid pēc šī ieteikuma izvadīja soļus līdz CD = CE. [Vietējā atkārtojuma dati](../results/difficulty/dec09-model-test/jgex-midpoint-replay.json)

**Jauno svaru pārbaude skenerī.** No Kaggle lejupielādēja abus pabeigtos kontrolpunktus un pārbaudīja to kontrolsummas. Astoņās iepriekš izvēlētās Latvijas ievadēs katram modelim un tā kontrolei bija divas kopīgas izdrukas ar dotajiem punktiem un seši kopīgi laika robežas iznākumi. Jaunās apmācības devumu risinājumu skaitā šajā izlasē neizdevās konstatēt. [Pāru mērījumi](../results/difficulty/dec09-model-test/t4-pc-replay/)

**Latvijas uzdevuma matemātiskais pamatojums.** Atklātās olimpiādes 1976/77 10. klases 1. uzdevumā apzīmē pirmās, otrās un trešās riņķa līnijas centru ar O₁, O₂ un O₃. Otrās un trešās līnijas otrais krustpunkts P ir A atspoguļojums pret O₂O₃. Pirmās un trešās līnijas otrais krustpunkts Q ir A atspoguļojums pret O₁O₃. Tā kā A, Q un O₃ atrodas uz pirmās riņķa līnijas, vienādās hordas O₃A un O₃Q dod vienādus orientētus ievilktos leņķus pie O₂. Taisne O₂O₃ tādēļ atspoguļo O₂A uz O₂Q, un O₂, P un Q atrodas uz vienas taisnes. Šis pamatojums ir izstrādāts no uzdevuma nosacījumiem. Skenera soļu izdrukas pārbaudītājs šajā mērījumā palika ārpus sava pārbaudes tvēruma. [Oriģinālais uzdevuma pieraksts](../problems/latvia/all/open/1976-77_04/grade10/p1.md)

**Pieskares uzdevuma matemātiskais pamatojums.** Valsts olimpiādes 1982/83 11. klases 5. uzdevumā veic inversiju ar centru abu riņķa līniju saskares punktā P. Riņķa līnijas pāriet paralēlās taisnēs. Mazākās riņķa līnijas attēls atrodas tālāk no P. Tās pieskares attēls ir riņķa līnija, kas iet caur P un pieskaras mazākās riņķa līnijas attēlam punktā A′. Tādēļ horda B′C′ ir paralēla attēla pieskarei punktā A′ un A′ ir tās nogrieztā loka viduspunkts P pretējā pusē. Vienādās hordas A′B′ un A′C′ dod vienādus ievilktos leņķus pie P. Inversijā stari no P saglabājas, tātad ∠BPA = ∠CPA. [Oriģinālais uzdevuma pieraksts](../problems/latvia/all/national/1982-83_33/grade11/p5.md)

**Dalībnieku sniegums.** Oficiālie IMO dati dod sešus divu uzdevumu pārus ar kopīgu dalībnieku grupu. Pagaidām nevienam pārim skenerī nav abu uzdevumu profilu. [Punktu sadalījumi](../results/difficulty/imo-score-distributions.json)

## Ko parāda 7. decembra apmācība

`best.7z` satur četrus vienādi nosauktus `best.pt` un datni `SEND-RESULTS.zip` ar 15 skrējienu iestatījumiem un žurnāliem. Pabeigti visi četri 1000 soļu izmēģinājumi un 10 no 11 uzsāktajiem 10 000 soļu skrējieniem. Rindas reģistrā ir 5 h 38 min 22 s aktīva laika no paredzētajām 12 stundām. Pēdējās rindas ieraksts ziņo par pārtraukumu. `medium` trešās sēklas pēdējais dokumentētais validācijas mērījums ir 5750. solī.

Visās apmācībās izmantots tas pats ģenerēto GenesisGeo piemēru dalījums pa normalizētām sākuma figūrām. Apmācībā bija 94 091 rinda, validācijā 1934 un atliktajā testkopā 1983. Apmācība izmantoja AdamW un BF16 uz NVIDIA GeForce RTX 5060 Ti. Garajiem skrējieniem pirmie 300 soļi palielināja mācīšanās ātrumu līdz 0,0003, pēc tam kosinusa grafiks to samazināja līdz 0,00003. Svaru izvēlei validācijas zudumu mērīja ik pēc 250 soļiem. [Sadalījuma un apmācības kods](../geo-lm/scripts/palaist.py) · [Arhīva žurnāli pēc importa](../geo-lm/runs/best-import/SEND-RESULTS.zip)

Sameklētajiem svariem profilu un sēklu noteicu, salīdzinot modeļa uzbūvi, kontrolpunkta soli un precīzo zudumu ar žurnālu. Faila nosaukums arhīvā visiem četriem ir vienāds.

| Saņemtie svari | Kontrolpunkta solis | Pēdējais validācijas solis | Zudums kontrolpunktā | Gala zudums |
| --- | ---: | ---: | ---: | ---: |
| Small, 3. sēkla | 9750 | 10 000 | 0,14724 | 0,14772 |
| Medium, 3. sēkla | 5750 | 5750 | 0,16662 | 0,16662 |
| Medium SwiGLU, 3. sēkla | 9250 | 10 000 | 0,12626 | 0,12679 |
| Large, 2. sēkla | 10 000 | 10 000 | 0,12694 | 0,12694 |

Pabeigtajiem otrās sēklas skrējieniem, kas salīdzināti prezentācijas diagrammā, no 9000. līdz 10 000. solim validācijas zudums vēl mainījās. `medium` un `large` šajā salīdzinājumā savu zemāko zudumu sasniedza pēdējā mērījumā. `small` un `medium-gated` zemāko zudumu sasniedza 9750. solī. Otrās sēklas `small` mēģinājums līdz gala validācijai ilga 16,34 min, `medium` 30,16 min, `medium-gated` 32,05 min un `large` 74,03 min. Katrā no šīm sesijām žurnāls uzrādīja aptuveni 1715 MiB PyTorch piešķirtās CUDA atmiņas maksimumu un 1880 MiB rezervētās CUDA atmiņas maksimumu. Tie ir attiecīgo sesiju mērījumi. Validācijas zudums mēra parauga konstrukcijas simbolu paredzēšanu. Lai izmērītu ģeometrijas risināšanas ieguvumu, vajag pāru skenēšanu.

`WEIGHTS.txt` iesaka pabeigto skrējienu ar mazāko validācijas zudumu katram profilam. No tiem arhīvā ir `full-large-seed2/attempt-001/run/best.pt`. Lai atgūtu pārējos trīs ieteiktos kontrolpunktus, apmācības datorā vajadzīgas šādas datnes.

- `full-medium-seed1/attempt-001/run/best.pt`
- `full-medium-gated-seed2/attempt-001/run/best.pt`
- `full-small-seed2/attempt-001/run/best.pt`

Ja mērķis ir salīdzināt visas arhitektūras ar vienādu otro sēklu uz sākotnējās RTX 5060 Ti, papildus vajadzīgs `full-medium-seed2/attempt-001/run/best.pt` pirmās sēklas svaru vietā. Lai turpinātu pārtraukto apmācību, uz sākotnējā datora palaiž to pašu `ZPD-OVERNIGHT.cmd` tajā pašā darba mapē. Atsākšanai vajadzīgs tur saglabātais pilnais `last.pt` ar optimizatora stāvokli. [Palaišana un atsākšana](apmacibas-palaisana.md) · [Saņemto svaru SHA-256 un atbilstība](../geo-lm/runs/best-import/import.json)


## Atlikušās pārbaudes

**Jaunas ievades.** Skaitlisko pārbaudi visos astoņos zīmējumos izturēja 13 no 19 sagatavotiem mērķiem. Pārējie seši jāizskata pirms neatkarīgā mērījuma. Papildu skaitliskajā pārbaudē USAMO 2005. gada 3. uzdevuma skice atbilda avota novietojumiem septiņos no 32 zīmējumiem. Visos šajos septiņos apstiprinājās mērķa sakarība. Pēc avotu atbilstības pārbaudes sagatavotais 20 Latvijas un 10 USAMO grupu pētījums izmanto savu fiksēto protokolu. [Ievades, avoti un protokols](../results/scanner-evaluation/) · [Skaitliskās pārbaudes](../results/scanner-evaluation/dec09-numerical-preflight.json) · [Novietojumu pārbaudes](../results/scanner-evaluation/dec09-placement-checks.json)

**Salīdzinājums ar citiem modeļiem.** CPU pētījumā izpildīti 978 modeļu mēģinājumi. Pēc ārējo modeļu ieteikumiem šajā CPU mērījumā pierādījumu skaits nepieauga. Abi Kaggle T4 piegājieni sasniedza laika robežu. Turpinājuma arhīvā ir 46 dedukcijas kontroles no 72 paredzētajām un 223 ieteicēju mēģinājumi. Visu sešu ieteicēju mēģinājumi saglabāti 37 nesekmīgiem kontroles gadījumiem. Ar pievienotu palīgpunktu soļu virkni līdz mērķim neieguva. No visiem ieteicēju mēģinājumiem tikai 11 pabeidza meklēšanu 15 sekundēs pēc ielādes un paspēja pārbaudīt vismaz vienu kandidātu. [CPU rezultāti](../results/compare-external/jgex-sixty/) · [T4 turpinājums](../results/compare-cloud/dec09-t4-continuation/) · [Laika robežu audits](../results/compare-cloud/dec09-t4-continuation/limitations.md) · [Kaggle komandas](../kaggle/README.md#9-december-private-gpu-experiments)

No repozitorija saknes var atkārtot reģistru pārbaudes un saņemt Kaggle mērījumus.

```sh
node results/difficulty/dec09-low-resource/summarize.cjs
.venv-newclid/bin/python -m bench.scanner_placement_preflight --seeds 32 --output jauna-novietojumu-parbaude.json
.kaggle/sdk/bin/python kaggle/dec09_jobs.py retrieve training
.kaggle/sdk/bin/python kaggle/dec09_jobs.py retrieve external-resume
```

Ja pieejams repozitorijs un `best.7z`, ar PyTorch un 7-Zip palaiž `python geo-lm/scripts/archive_batch.py --prepare --archive ~/Downloads/best.7z`, vajadzības gadījumā norādot faktisko arhīva ceļu. Jaunākā raksta redakcija ir LaTeX avotā. Esošais darba PDF atspoguļo iepriekšējo redakciju.
