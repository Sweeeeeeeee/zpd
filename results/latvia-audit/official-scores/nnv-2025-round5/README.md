# Vienas dalībnieku grupas astoņi uzdevumi par punkta pakāpi

Latvijas Universitātes Neklātienes nodarbību vidusskolēniem 2024./2025. mācību gada 5. kārtā bija divi mājasdarbi par punkta pakāpi. Katrā bija četri ģeometrijas uzdevumi, izkārtoti pieaugošā grūtības secībā. Katra uzdevuma risinājumu vērtēja ar 0–7 punktiem. Noteikumi prasīja pievienot ar cirkuli un lineālu izpildītu zīmējumu. Bez tā par uzdevumu piešķīra nulli. Dalībnieks drīkstēja iesniegt tikai daļu risinājumu. [Kārtas materiāli un teorija](https://www.nms.lu.lv/arhivs-un-materali/materiali/nnv-materiali/) · [Nolikums](https://www.nms.lu.lv/konkursi/neklatienes-nodarbibas-vidusskoleniem/nolikums/) · [Pirmais mājasdarbs](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_1.pdf#page=1) · [Otrais mājasdarbs](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_2.pdf#page=1)

Visiem astoņiem uzdevumiem rezultātu tabulā ir vienas un tās pašas 15 dalībnieku rindas. Tāpēc var salīdzināt, kurā uzdevumā grupa ieguva vairāk punktu. Pirmajā lapā vidējie rezultāti svārstās no 2,13 līdz 6,13, otrajā no 1,67 līdz 5,60. Pilnās teorēmu kopas dedukcija ar ieslēgtu algebru un dotajiem punktiem visos astoņos uzdevumos sasniedza 60 sekunžu robežu. Šādā režīmā programma nevarēja atšķirt pat tos uzdevumus, kuros grupas vērtējumi būtiski atšķīrās. [Oficiālā punktu tabula, 1. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_rezultati.pdf#page=1) · [Risinātāja mērījumi](comparison.json)

| Mājasdarbs un uzdevums | Punktu summa no 105 | Vidējie punkti no 7 | Pilnā teorēmu kopa ar algebru | Riņķa līniju likumi ar algebru |
|---|---:|---:|---|---|
| 1. lapas 1. uzdevums | 92 | 6,13 | Beidzās laiks | Likumi izsmelti |
| 1. lapas 2. uzdevums | 77 | 5,13 | Beidzās laiks | Likumi izsmelti |
| 1. lapas 3. uzdevums | 70 | 4,67 | Beidzās laiks | Likumi izsmelti |
| 1. lapas 4. uzdevums | 32 | 2,13 | Beidzās laiks | Beidzās laiks |
| 2. lapas 1. uzdevums | 84 | 5,60 | Beidzās laiks | Beidzās laiks |
| 2. lapas 2. uzdevums | 56 | 3,73 | Beidzās laiks | Likumi izsmelti |
| 2. lapas 3. uzdevums | 38 | 2,53 | Beidzās laiks | Beidzās laiks |
| 2. lapas 4. uzdevums | 25 | 1,67 | Beidzās laiks | Likumi izsmelti |

Punktu failā izdevās pārbaudīt visus 15 dalībnieku kopvērtējumus un visas astoņas uzdevumu kopsummas. Atkārtoti saskaitot atzīmes oficiālajā tabulā, visiem astoņiem uzdevumiem sakrita arī skolēnu skaits katrā punktu grupā. Pirmajā lapā pilnu vērtējumu ieguva attiecīgi 13, 11, 10 un 4 dalībnieki, otrajā — 12, 8, 4 un 3. Tātad abās lapās uzdevumu secība palika tā pati, arī salīdzinot pilnībā atrisināto uzdevumu īpatsvaru. Vidējā vērtējumā ieskaitīja arī nulles. No tabulas nevar noteikt, vai dalībnieks uzdevumu neiesniedza, nespēja atrisināt vai nepievienoja zīmējumu. [Punktu sadalījumi un avota kontrolsumma](scores.json)

## Kā sagatavoja ievadi un pārbaudīja risinātāju

Pirms pirmā palaišanas mēģinājuma reģistrēja visus astoņus uzdevumus publicētajā secībā. Formalizācijā saglabāja sākotnējos pieņēmumus un noteica, kuram no iespējamiem punktu novietojumiem jāatbilst zīmējumam. Tekstā dotu riņķa līniju vajadzības gadījumā nosauca pēc tās centra. Zīmējumu vispirms veidoja bez pierādāmā apgalvojuma. No nejaušo skaitļu sākumvērtībām 0–255 izvēlējās pirmo, kura deva nedeģenerētu figūru ar vajadzīgo punktu secību un pārējiem nosacījumiem. Pēc mērķa pievienošanas visos astoņos gadījumos programma ieguva tās pašas koordinātas. Izvēli saglabāja arī pārbaudei tieši pirms meklēšanas. [Sākotnējais protokols](protocol.json) · [Pirmā mājasdarba ievades](homework1/inputs.json) · [Otrā mājasdarba ievades](homework2/inputs.json)

Pamata mēģinājumos izmantoja Newclid Python dzinēju, pilno 70 likumu kopu, algebru un tikai dedukciju. Katram uzdevumam atvēlēja 60 sekundes, vienu loģisko procesora kodolu un 2 048 MiB atmiņas. Abiem mājasdarbiem izmantoja atsevišķus kodolus (10. un 8.). Visos astoņos gadījumos programma uzbūvēja zīmējumu un sāka meklēt izvedumu. Nevienam tā nepagūva to pabeigt. Pirmās lapas trešajā uzdevumā, burtiski lasot tekstu, iespējams izņēmums ar sakrītošām riņķa līnijām. [Pirmā mājasdarba nosacījumi un rezultāti](homework1/) · [Otrā mājasdarba nosacījumi un rezultāti](homework2/)

Papildu mēģinājumu ar 29 riņķa līniju likumiem ieplānoja pēc tam, kad kļuva zināmi astoņi pamata mēģinājumu iznākumi. Saglabāja visas ievades, sākumvērtības, algebru un resursu robežas. Piecos gadījumos programma izsmēla likumus, trijos izbeidzās laiks. Abos režīmos visi astoņi uzdevumi palika bez izveduma. [Papildu pārbaudes protokols](secondary-protocol.json) · [Abu režīmu rezultāti](comparison-circles.json)

Vēlāk šiem pašiem uzdevumiem aprēķināja sākuma figūras konstrukciju dziļumu un pārbaudīja, vai tas palīdz uzdevumus sakārtot. Šim aprēķinam nav vajadzīgs risinātājs. [Dziļuma salīdzinājums ar NNV un IMO punktiem](../../../local-cpu/imo/score-comparison.md#konstrukciju-dzilums)

## Ko noteica vietējais skeneris?

Arī pārlūkā lietojamajam skenerim deva katru no astoņiem pierakstiem. Šoreiz tas varēja lietot riņķa līniju un leņķu likumus ar algebru un pēc vajadzības izmēģināt līdz četriem viena palīgpunkta priekšlikumiem. Skenerim bija 15 sekundes meklēšanai, un visas astoņas reizes laiks beidzās bez soļu izdrukas. Tāpēc skeneris nepiešķīra nevienu līmeni un neizvēlējās vieglāko uzdevumu nevienā no 12 pāriem vienas lapas ietvaros. Starp uzdevumiem bija arī tādi, kuros pilnu punktu skaitu ieguva 13 no 15 skolēniem. [Visu astoņu pieprasījumu ievades, iestatījumi un iznākumi](scanner.json)

Skenera sākumvērtība visiem zīmējumiem bija 0. Piecos uzdevumos tā sakrita ar iepriekšējā eksperimentā pārbaudīto. Pārējos trijos iepriekšējai pārbaudei izvēlētās sākumvērtības bija 2, 1 un 1, lai ievērotu avotā paredzēto punktu novietojumu. Arī piecos uzdevumos ar sakrītošo sākumvērtību skeneris meklēšanu laikā nepabeidza. [Pirmās lapas zīmējumu pārbaudes](homework1/inputs.json) · [Otrās lapas zīmējumu pārbaudes](homework2/inputs.json)

## Atkārtošana

Projekta Python vidē no repozitorija saknes var pārrēķināt punktu summas un salīdzinājumus. Pirmajai komandai vajadzīgs organizētāja rezultātu PDF. Komandas saglabā izvadi pagaidu mapē, lai to var salīdzināt ar arhīvu.

```sh
nnv_avots=results/latvia-audit/official-scores/nnv-2025-round5
nnv_izvade=$(mktemp -d)
python -m bench.latvia.nnv_scores scores /cels/uz/NNV_5_rezultati.pdf "$nnv_izvade/scores.json"
python -m bench.latvia.nnv_scores compare "$nnv_avots" "$nnv_izvade/comparison.json"
python -m bench.latvia.nnv_scores compare-secondary "$nnv_avots" "$nnv_izvade/comparison-circles.json"
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python -m bench.latvia.nnv_scores scan "$nnv_avots" "$nnv_izvade/scanner.json"
```

Skenera mērījumu veica uz viena loģiskā procesora kodola. Lai atkārtotu ar to pašu piesaisti Linux vidē, pirms pēdējās rindas komandas `python` pievieno `taskset -c 8` vai norāda šajā datorā pieejamo kodolu. Pārtrauktu mērījumu var turpināt ar tiem pašiem iestatījumiem un to pašu izvades ceļu.
