# Geo-LM apmācība savā datorā

Šeit vari apmācīt modeli, kas skenerim iesaka palīgkonstrukcijas, un vēlāk novērtēt tā ieteikumus. Izvēlnē ir mazs kontroles modelis un trīs lielāki varianti. Lielāko variantu precizitāte, izpildes laiks un atmiņas patēriņš jāizmēra tavā aparatūrā. [Iestatījumi](../geo-lm/configs/hardware.json)

## Ātrais sākums

**Windows 10/11.** Saglabā [ZPD-OVERNIGHT.cmd](https://github.com/Sweeeeeeeee/zpd/raw/refs/heads/main/geo-lm/runs/ZPD-OVERNIGHT.cmd?download=1) mapē, kurā vēlies glabāt modeļus, un atver to ar dubultklikšķi. Pirmajā reizē vajadzīgs internets privātās PyTorch vides sagatavošanai. Ja trūkst Python, palaidējs piedāvā to instalēt ar WinGet. Parādās atrastā ierīce, un apmācība sākas automātiski. Ja dators jau apmāca modeli ar veco palaidēju, vispirms ļauj tam pabeigt darbu vai apturi to pēc kontrolpunkta saglabāšanas. Jaunais komplekts izmanto savu mapi.

Vispirms katra no četrām arhitektūrām saņem īsu, pabeidzamu 1000 soļu apmācību. Tad katram modelim paredzēti 10 000 soļu skrējieni ar jaunām sēklām. Vienā salīdzinājuma kārtā arhitektūras lieto to pašu sēklu un datu dalījumu. Rinda seko kopējam 12 stundu darba budžetam. Pārtraucot pēc piecām vai sešām stundām, jau pabeigtos modeļus var paņemt uzreiz. Ar **Ctrl+C** apturi rindu, bet ar to pašu failu tajā pašā mapē vēlāk atsāc. Pēc strāvas zuduma var atkārtoties soļi kopš pēdējās saglabāšanas.

Katra skrējiena mapē ir `last.pt` darba atsākšanai, pēc validācijas zuduma izraudzītais `best.pt` un numurētas svaru kopijas. Īsajā skrējienā kopiju veido ik pēc 250 soļiem un patur četras. Garajā skrējienā to veido ik pēc 1000 soļiem un patur pēdējās piecas. Pilnos atsākšanas kontrolpunktus saglabā arī starp numurētajām kopijām. Diska patēriņš pieaug līdz ar pabeigto skrējienu skaitu.

Pēc pabeigta skrējiena programmas izvadē norādītajā `geo-lm/runs/overnight` mapē ir **SEND-RESULTS.zip**. Nosūti šo datni, lai dalītos ar iestatījumiem un validācijas rezultātiem. Arhīva `WEIGHTS.txt` norāda, kuru `best.pt` pievienot atsevišķi katram modelim. Rinda automātiski vērtē validācijas zudumu. Atlikto testkopu vari izmantot vēlāk, kad būsi izraudzījies modeli.

Izpakotajā komplektā `START-WINDOWS.cmd` atver to pašu automātisko rindu. Ar `START-WINDOWS.cmd --setup` sagatavo tikai vidi, bet ar `START-WINDOWS.cmd --wizard` izvēlies vienu modeli pats. PowerShell vidē pirms faila nosaukuma raksti `.\`. Lai novērtētu izraudzīto modeli, lieto `.\START-WINDOWS.cmd --test --out "CEĻŠ-UZ-PABEIGTĀ-SKRĒJIENA-MAPI"`, aizstājot pēdiņās norādīto tekstu ar mapi, kur atrodas izvēlētais `best.pt`.

1. Izpako ZIP datni savā datorā vai atver projekta sakni. Vajadzīgs Python 3.11 vai jaunāks ar `venv`. Ja vēlies lietot GPU, datorā jābūt tā draiverim. GPU pakalpojumā var izmantot jau sagatavoto PyTorch vidi.
2. No izpakotās mapes palaid zemāk esošo komandu. Ja PyTorch vēl nav pieejams, palaidējs piedāvās to lejupielādēt mapē `.venv-zpd`. Linux un Windows vidē `uv` izvēlas PyTorch pakotni pēc atrastās aparatūras. macOS izmanto platformas PyTorch pakotni. Pēc tam izvēlies modeli. Pirms apmācības redzēsi atrasto ierīci un iestatījumus. Ievadot **j**, sākas apmācība. Tā pati komanda ar to pašu profilu vēlāk turpina skrējienu no jaunākā pilnā kontrolpunkta. [PyTorch pakotnes izvēle ar uv](https://docs.astral.sh/uv/guides/integration/pytorch/) · [PyTorch instalēšana](https://pytorch.org/get-started/locally/)

```sh
python geo-lm/scripts/palaist.py
```

Ja serveri šodien tikai sagatavo, lieto `python geo-lm/scripts/palaist.py --setup`. Šis režīms pārbauda PyTorch pieejamību un vajadzības gadījumā izveido privāto vidi. Lejupielādei vajadzīgs internets un atkarībā no paātrinātāja var būt vajadzīgi vairāki gigabaiti diska. Ar `--plan` iestatījumus joprojām var apskatīt arī bez PyTorch un bez lejupielādes.

Komplektā ir no Zhu un līdzautoru GenesisGeo datiem atlasītie ģeometrijas uzdevumi. Projektā pārveidots to pieraksts, atstājot figūru, mērķi un parauga palīgkonstrukciju. [Autoru datu kopa](https://huggingface.co/datasets/ZJUVAI/GenesisGeo) · [Datu atlase](../data/genesisgeo/meta.json) · [Datu licence](../datagen/GenesisGeo-LICENSE.txt)

Palaišana pārbauda datu arhīva kontrolsummu, sadala rindas pēc sākuma figūras un izvēlas PyTorch redzamo ierīci. Pēc noklusējuma svarus un žurnālus glabā mapē `geo-lm/runs/apmaciba/PROFILS-SEKLA`. Notebook vidē norādi pastāvīgu izvades mapi ar `--out`. Jauna datora sagatavošanai no projekta esošajā datorā komplektu var izveidot vēlreiz.

```sh
python geo-lm/scripts/palaist.py --pack zpd-apmaciba.zip
```

## Ko salīdzināt

| Profils | Slāņi | Platums | Parametri | Ko ar to var pārbaudīt |
|---|---:|---:|---:|---|
| `small` | 6 | 384 | 11 211 648 | Iepriekš lietotais modeļa izmērs. Jaunajā salīdzinājumā sāk no nejaušiem svariem. |
| `medium` | 8 | 576 | 32 745 024 | Vai lielāks standarta transformeris palīdz pie tā paša piemēru budžeta? |
| `medium-gated` | 8 | 576 | 32 745 024 | Vai mainās ieteikumi, ja starpslānī GELU vietā lieto SwiGLU? |
| `large` | 12 | 768 | 86 133 504 | Vai vēl lielāka modeļa ieguvums attaisno ilgāku apmācību un vēlāku ieteikumu aprēķināšanu? |

Abiem vidējiem modeļiem ir vienāds parametru skaits. GELU variantā paplašinātais slānis ir 2 304 vienības plats. SwiGLU variantā divas projekcijas pa 1 536 vienībām nosaka, cik lielu katras vērtības daļu nodot tālāk. To rezultātus var salīdzināt pie vienāda piemēru un svaru atjauninājumu budžeta. Vienāds budžets negarantē vienādu laiku. [SwiGLU uzbūve](https://arxiv.org/abs/2002.05202)

Visi četri profili izmanto vienu sēklu un vienu datu dalījumu. AdamW optimizatoram β₁ ir 0,9, β₂ ir 0,95 un matricu svaru dilšana ir 0,1. Normalizācijas parametriem svaru dilšana ir izslēgta. Gradienta normu ierobežo līdz 1. Pirmajos 300 soļos mācīšanās ātrums lineāri pieaug līdz 0,0003. Atlikušajos 9 700 soļos to pēc kosinusa grafika samazina līdz aptuveni 0,00003. Šie ir sākuma iestatījumi salīdzināmam eksperimentam. Modeļa izmēru un arhitektūru izvēlies pēc validācijas kopas. [Optimizatora, grafika un saglabāšanas kods](../geo-lm/geo_lm/train.py)

Vienā svaru atjaunināšanā izmanto līdz 64 piemēriem. Ja tie visi uzreiz neietilpst atmiņā, gradientus uzkrāj no mikropartijām. Katras mikropartijas ieguldījumu sver pēc tās atbildes tokenu skaita. Mazāka mikropartija samazina aktivācijām nepieciešamo atmiņu. Atbalstītā CUDA ierīcē izmanto jaukto precizitāti ar BF16, pārējās ierīcēs FP32. Skrējiens izmanto vienu GPU. Vairāku GPU datorā ierīci var izvēlēties ar `CUDA_VISIBLE_DEVICES`.

## Atkārtojama palaišana serverī

Pirmā komanda pārbauda avota arhīvu un parāda plānu. Tai pietiek ar Python. Otrā sagatavo apmācības, validācijas un testkopas tekstus. Trešā sāk apmācību konkrētā CUDA ierīcē ar astoņu piemēru mikropartijām. Izvēlnē programma sākuma mikropartiju pielāgo pieejamajai ierīces atmiņai. Pirms starta tā pārbauda arī vietu kontrolpunktiem. Plānā norādītais atmiņas minimums aptver svarus, gradientus un abus AdamW momentus. Papildu atmiņu aizņem aktivācijas, bibliotēkas un ierīces darba buferi.

```sh
python geo-lm/scripts/palaist.py --plan --profile medium
python geo-lm/scripts/palaist.py --prepare
python geo-lm/scripts/palaist.py --run --profile medium --device cuda --microbatch 8 --out runs/medium
```

CPU lietošanai norādi `--device cpu`, Apple ierīcē ar Metal atbalstu var norādīt `--device mps`. Ja GPU atmiņas pietrūkst, jaunam skrējienam izvēlies mazāku `--microbatch`, piemēram, 4 vai 2, un citu `--out` mapi. Lai salīdzinātu abus vidējos modeļus, lieto vienādu mikropartiju, skaitļošanas precizitāti, sēklu un aparatūru. Nomaini vienīgi `--profile` un izvades mapi.

`run.json` saglabā modeļa un apmācības iestatījumus, datu un pirmkoda kontrolsummas. `hardware.jsonl` reģistrē katras palaišanas aparatūru un programmu versijas. Reizi 250 soļos validācijas zudumu nosaka visā validācijas kopā. `best.pt` satur šādi izvēlētos svarus un vārdnīcu lietošanai skenerī. `last.pt` satur arī optimizatoru, datu lasīšanas pozīciju un nejaušo skaitļu ģeneratora stāvokli apmācības turpināšanai. Pēc pārtraukuma atkārto to pašu palaišanas komandu. Žurnālā `log.jsonl` pie validācijas un apmācības beigās reģistrē sesijas ilgumu un procesora patērēto laiku. Linux un macOS vidē reģistrē arī procesa operatīvās atmiņas maksimumu. CUDA ierīcei papildus reģistrē PyTorch piešķirtās un rezervētās GPU atmiņas maksimumu. Pēc pārtraukuma pēdējās sesijas ilgums aptver tikai šo atsākšanu.

## Kā pats vari pārbaudīt rezultātu

**Konstrukcijas ieteikums.** Jaunajā sadalījumā ir 94 091 apmācības, 1 934 validācijas un 1 983 testa piemēri. Tie iegūti no agrākā 98 008 rindu apmācības arhīva. Vienai atpazītai sākuma figūrai visi jautājumi un palīgkonstrukcijas nonāk vienā kopā. Grupējot punktus pārdēvē ieviešanas secībā un sakārto to nosacījumus. Divas ģeometriski līdzvērtīgas figūras ar citādu ieviešanas secību joprojām var nonākt dažādās kopās. Vecie publicētie svari apmācībā jau redzēja šā arhīva piemērus. Tādēļ arī mazo kontroles modeli šim salīdzinājumam apmāci no sākuma.

Kad validācijā izraudzīts modelis, novērtē tā `best.pt` visā atliktajā testkopā. Zemākā komanda ir atsevišķa operatora izvēle pēc apmācības. Skrējiena laikā testkopu modeļa izvēlē neizmanto.

```sh
python geo-lm/scripts/palaist.py --test --device cuda --out runs/medium
```

Kopsavilkums ir `runs/medium/test.json`. Datnē `test-predictions.jsonl.gz` katram piemēram var apskatīt paraugu un visus ieteikumus to sākotnējā secībā. `top1_hits` skaita piemērus, kuros pirmajā vietā ierindotā kandidātvirkne ir pabeigta un precīzi atkārto pilno parauga konstrukciju. `beam_hits` rāda gadījumus, kad tā ir jebkurā no četrām kandidātvirknēm. Nepabeigts ieteikums saglabā savu ranga vietu un sakritību nesaņem. `with_translatable` rāda, cik ievadēm vismaz vienu ieteikumu varēja pārrakstīt skenera konstrukciju valodā. Likmi procentos iegūst, attiecīgo skaitu dalot ar `problems` un reizinot ar 100. Kopā ar rezultātu saglabā svaru un testkopas kontrolsummas, ierīci un ģenerēšanas robežu. Šis mērījums vērtē visu konstrukcijas tekstu. Iepriekšējās publikācijas rādītājs attiecās uz pirmā punkta nosacījumiem.

**Palīdzība skenerim.** Ģeometrijas secināšanai vajadzīga pilnā projekta vide ar Newclid. Pirms pārbaudes saglabā jaunus uzdevumus ar identificējamiem sākuma nosacījumiem un mērķiem. Katrā uzdevumā ar vienādu laika, atmiņas, teorēmu un palīgpunktu budžetu salīdzini ieteikumus ar modeli un bez tā. Lieto jauno `best.pt` un atstāj pārējos ieteicējus abos režīmos vienādus. Saskaiti, cik iepriekš neiegūtu risinājumu modelis pievienoja un cik kontroles risinājumu pazuda. Saglabā arī neizdevušos mēģinājumus. Atsevišķi uzrādi izdrukātas soļu virknes un tās, kurās izdevies pārbaudīt katru soli. Atlikto uzdevumu saraksts, pāru secība un panākuma kritēriji ir pilnā repozitorija datnē `results/scanner-evaluation/README.md`.

Pilnā projekta Python vidē var sagatavot divas atkārtojamas konfigurācijas. Tās izmanto riņķa līniju un leņķu likumus ar algebru, vienu palīgkonstrukcijas meklēšanas līmeni un 60 sekunžu budžetu. Lai rezultāti būtu salīdzināmi ar CPU eksperimentu, modelis pēc noklusējuma arī dod ieteikumus uz CPU. Pievienojot konfigurāciju sagatavošanas komandai `--device cuda`, var novērtēt GPU izpildi. Skenera procesa atmiņas mērījums aptver datora operatīvo atmiņu, tāpēc GPU atmiņu šādā salīdzinājumā reģistrē atsevišķi. Vienā režīmā darbojas ieprogrammētie paņēmieni, otrā tiem pievieno tavu apmācīto modeli. Robežas abiem ir vienādas. Modeļa datnes kontrolsumma ir konfigurācijas nosaukumā.

```sh
python geo-lm/scripts/palaist.py --scanner-configs --out runs/medium
python -m bench run problems/examples --config runs/medium/scanner/kontrole.json runs/medium/scanner/modelis-*.json
python -m bench table problems/examples
```

`problems/examples` te pārbauda darbību ar jau zināmiem piemēriem. Jaunam mērījumam šīs mapes vietā abās komandās norādi savu iepriekš fiksēto uzdevumu mapi ar atšķirīgu nosaukumu un vienu formālā pieraksta `.txt` datni katram uzdevumam. Mapē `results/UZDEVUMU_MAPES_NOSAUKUMS/` saglabājas katra mēģinājuma iestatījumi, laiks, atmiņa, priekšlikumi, soļi vai apstāšanās iemesls. Ja ir vairāku svaru konfigurācijas, komandas aizstājējzīmes vietā norādi tieši izvēlēto datni. Šis 60 sekunžu izmēģinājums atšķiras no atsevišķā 15 sekunžu protokola jaunajām Latvijas un ASV izlasēm.
