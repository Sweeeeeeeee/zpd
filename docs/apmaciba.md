# Kā apmācīja ģeometrijas skenera palīgpunktu modeli

Skenerim ir vajadzīgs padoms brīdī, kad ar dotajiem punktiem un atļautajām teorēmām vairs neizdodas virzīties uz pierādāmo apgalvojumu. Šim nolūkam projektā apmācīja nelielu modeli Geo-LM. Tas pēc figūras un mērķa pieraksta iesaka, kuru punktu pievienot un kā to konstruēt. Pēc tam ģeometrijas programma mēģina atrast risinājumu. Latvijas olimpiāžu eksperimentā ieteikumus deva modelis `mid`, bet garākajā apmācības mēģinājumā pārbaudīja lielāku modeli `small`. [Apmācīto modeļu uzbūve](models.md) · [Latvijas eksperimenta iestatījumi](../results/latvia-domain-plan.json)

**Visi četri apmācības mēģinājumi sasniedza paredzēto pēdējo soli.** Lielākajam modelim bija ieplānoti 20 000 soļi. Līdz tam tas biežāk iemācījās ieteikt to pašu konstrukciju, kas izmantota paraugā. Vai tāpēc izdevās atrisināt vairāk uzdevumu? Atsevišķā 26 ģeometrijas uzdevumu pārbaudē agrīnie un gala svari katri deva sešus risinājumus. Četri no tiem bija kopīgi. [Gala apmācības žurnāls](../results/local-cpu/small-training.jsonl) · [Saglabātie mēģinājumi pa uzdevumiem](../results/local-cpu/jgex_ag_231/)

Mazākā modeļa atkārtojums ilga 32 minūtes un 45 sekundes ar diviem CPU pavedieniem. Lielākā `small` modeļa pilnajai apmācībai no žurnāla aprēķinātas aptuveni 9 stundas un 21 minūte. Aplēse aptver laiku līdz pēdējam apmācības soļa ierakstam. Pēdējās validācijas un saglabāšanas laiks jāskaita papildus. Šie skaitļi raksturo konkrēto CPU vidi. [Laika aprēķins un avota žurnāls](training_setup.md)

Nākamajam salīdzinājumam sagatavoti 32,75 un 86,13 miljonu parametru modeļi. Viens no diviem vienāda izmēra vidējiem modeļiem izmanto SwiGLU starpslāni. Par šo modeļu kvalitāti būs iespējams spriest pēc apmācības un pārbaudes. [Palaišana savā datorā un testēšanas kārtība](apmacibas-palaisana.md)

## Ko modelim mācīja

No GenesisGeo autoru publicētā datu krājuma atlasīja 100 000 sintētisku piemēru, kuru parauga risinājumā bija palīgkonstrukcija. Vienam sākuma figūras pierakstam atļāva līdz trim piemēriem un ievietoja tos visus vienā kopā. Apmācībai izmantoja 98 008 piemērus, progresa novērtēšanai jeb validācijai — 1 992. Katrā rindā atstāja sākuma nosacījumus, pierādāmo apgalvojumu un palīgkonstrukciju. Pierādījuma soļus izlaida. Skolēnu punkti apmācībā nepiedalījās. [GenesisGeo datu avots](https://huggingface.co/datasets/ZJUVAI/GenesisGeo) · [Izlases metadati](../data/genesisgeo/meta.json) · [Atlases programma](../datagen/genesisgeo.py)

Geo-LM ir transformera dekoders. Tas lasa uzdevuma pierakstu pa vienībām jeb *tokeniem*. Piemēram, taisnes paralelitātes apzīmējums un katrs punkta vārds ir atsevišķas vienības. Uzmanības mehānisms katrā jaunajā pozīcijā ļauj izmantot informāciju no iepriekšējām pozīcijām. Apmācībā modelim atklāj pareizo konstrukcijas sākumu un prasa paredzēt nākamo vienību. Svarus koriģē pēc parauga konstrukcijai un beigu zīmei piešķirtās varbūtības. Lietošanas laikā modelis turpina paša iesākto pierakstu, katrā solī paturot līdz četriem ticamākajiem variantiem. [Modeļa uzbūve](../geo-lm/geo_lm/model.py) · [Apmācība un zuduma aprēķins](../geo-lm/geo_lm/train.py) · [Ieteikumu pārbaude](../bench/eval_proposers.py)

## Kur beidzās apmācība

Kreisajā pusē katrs punkts ir saglabāts mērījums tajos pašos 1 992 validācijas piemēros. Līkne sākas ar pirmo mērījumu un beidzas tieši tur, kur pabeigta attiecīgā apmācība. `mini` beidzās pie 1 600 soļiem, `mini_long` un `mid` pie 9 000, `small` pie 20 000. Jo lielāku varbūtību modelis piešķir pareizajam nākamajam apzīmējumam, jo zemāks ir zudums. Apzīmējumi uz horizontālās ass skaita modeļa svaru atjaunināšanas reizes.

![Pa kreisi četru apmācību validācijas zudums līdz to pēdējam solim. Pa labi lielākā modeļa pēdējie 5 000 soļi. Validācijas zudums beigās ir 0,1524, izlīdzinātais apmācības zudums ir 0,1327.](../zpd_darbs/figures/training_loss.svg)

Labajā pusē palielināti iekrāsotie pēdējie 5 000 soļi modelim `small`. Zaļā līkne rāda validācijas zudumu ik pēc 500 soļiem. Brūnā līkne rāda izlīdzināto zudumu tajās piemēru partijās, ar kurām tajā brīdī atjaunināja svarus. Kreisajā pusē tukšais aplītis ir papildu mērījums no 6 300. solī saglabātajiem svariem. [Diagrammas dati un kods](../zpd_darbs/scripts/make_figures.py)

No 18 000. līdz 20 000. solim validācijas zudums samazinājās no 0,1569 līdz 0,1524. Tas bija zemākais no 40 plānotajiem mērījumiem. Apmācību beidza, kad programma bija izpildījusi visus paredzētos soļus. Līdz pēdējam mērījumam zudums vēl samazinājās. Lai noteiktu, vai turpināšana būtu noderējusi, būtu vajadzīgi vēlāki mērījumi un pārbaude ar ģeometrijas uzdevumiem. [Gala svaru kopsavilkums](../results/local-cpu/small-final.json)

## Ko mainīja ilgāka apmācība

| Pārbaude | Pēc 6 300 soļiem | Pēc 20 000 soļiem |
| --- | ---: | ---: |
| Parauga palīgpunkts bija pirmais ieteikums | 1 018/1 992 (51,1 %) | 1 315/1 992 (66,0 %) |
| Parauga palīgpunkts bija starp četriem ieteikumiem | 1 352/1 992 (67,9 %) | 1 565/1 992 (78,6 %) |
| Papildus atrisinātie JGEX uzdevumi | 6/26 | 6/26 |
| Papildus atrisinātie starptautiskās olimpiādes (IMO) uzdevumu ieraksti | 1/14 | 0/14 |

Pirmajās divās rindās vērtēja pirmā palīgpunkta vārda un nosacījumu sakritību ar paraugu. Saucējā ir arī 80 piemēri, kuros parauga pirmajam punktam nav nosacījumu un vērtētājs piešķir nesakritību. Salīdzinājumam aprēķināja, cik bieži varētu uzminēt atbildi, zinot tikai sākuma punktu skaitu. No apmācības datiem katram punktu skaitam izvēlējās četrus biežākos palīgpunktu pierakstus. Kāds no tiem sakrita ar paraugu 308 no 1 992 reizēm (15,5 %). [Prognozes un stingrās sakritības definīcija](../results/proposers/local-cpu/validation-repeat/) · [Biežāko konstrukciju salīdzinājums](../bench/construction_frequency.py)

Salīdzinot abas versijas rindu pa rindai, paraugs parādījās abu versiju četros ieteikumos 1 276 reizes, tikai gala versijā 289 reizes un tikai agrīnajā versijā 76 reizes. Pārējā 351 piemērā to neieteica neviena. Šādi var redzēt gan apgūtās, gan zaudētās konstrukcijas. [Abu svaru kopiju prognozes katram piemēram](../results/proposers/local-cpu/validation-repeat/predictions.jsonl.gz)

Pēdējās divās rindās salīdzināja vienus un tos pašus uzdevumus, kuros Yuclid sākotnēji nebija atradis pierādījumu. Katrai modeļa versijai atvēlēja 60 sekundes uz uzdevumu un iespēju pievienot līdz diviem palīgpunktiem. JGEX kopā četrus uzdevumus atrisināja abās versijās, divus tikai ar agrīno modeli un citus divus tikai ar gala modeli. Vienā uzdevumā abām versijām radās dzinēja kļūda. IMO 2015. gada 3. uzdevumā agrīnais modelis palīdzēja atrast AB un AH viduspunktus. Pēc to pievienošanas Yuclid ieguva pārbaudāmu izvedumu. Ar gala modeli tajā pašā budžetā izvedumu neieguva. [JGEX ieraksti](../results/local-cpu/jgex_ag_231/) · [IMO iegūtais izvedums](../results/local-cpu/imo/small_paired_interim_proofs.jsonl) · [IMO gala svaru mēģinājumi](../results/local-cpu/imo/small_final_model.jsonl)

## Vai priekšlikumu ietekmē pierādāmais apgalvojums?

Vienai un tai pašai figūrai var uzdot dažādus jautājumus. Lai pārbaudītu, vai modelim tas ir svarīgi, validācijas kopā atrada 21 figūru, kurai bija atšķirīgi jautājumu pieraksti un atšķirīgi parauga palīgpunkti. Kopā bija 31 šāds uzdevumu pāris. Katru pāri pārbaudīja abos virzienos. Vispirms skatījās, vai starp četriem ieteikumiem ir attiecīgā uzdevuma palīgpunkts. Tad skatījās, vai tas joprojām ir starp četriem ieteikumiem, ko modelis tai pašai figūrai devis uz otru jautājumu.

Gala modelim paraugs bija starp ieteikumiem 49 no 62 salīdzinājumiem ar sākotnējo jautājumu un 36 no 62 ar apmainīto jautājumu. Agrīnajam modelim attiecīgie skaitļi bija 37 un 38. Šajos pāros gala modelis spēja labāk pielāgot priekšlikumu jautājumam. Pārbaude ir veikta pēc apmācības, izmantojot jau saglabātās prognozes. Vairāki salīdzinājumi attiecas uz vienu figūru, un rezultāts raksturo tieši atlasītos pārus. [Pāru atlase un atkārtošanas komanda](training_setup.md#mērķa-apmaiņa-vienai-figūrai)

## Pārbaudes robežas

Sākotnējais dalījums nodalīja precīzi vienādus figūru pierakstus. Pēc punktu pārdēvēšanas un nosacījumu sakārtošanas 31 validācijas rindā tomēr atrada apmācībā sastopamu sākuma figūru. No tām 19 sakrita arī mērķis, bet 15 — arī parauga konstrukcija. Pēc visu atpazīto kopīgo figūru izslēgšanas četru ieteikumu sakritība agrīnajam modelim bija 1 324/1 961 (67,5 %), gala modelim 1 535/1 961 (78,3 %). Pārbaude var palaist garām ģeometriski līdzvērtīgas figūras ar citādu punktu ieviešanas secību. Turklāt visas validācijas rindas izmantoja svaru izvēlē. Nākamajai apmācībai pirms darba sākuma jāatliek atsevišķa testkopa ar citām figūrām. Ja svaru izvēles mērķis ir iegūt pierādījumus, tos var izvēlēties pēc sekmēm izstrādes uzdevumos ar vienādu meklēšanas laiku. Tad izvēlēto modeli vienreiz novērtē atliktajā testkopā. [Pārklāšanās noteikšana](../datagen/audit_genesisgeo_split.py) · [Rindu numuri un prognozes](../results/proposers/local-cpu/validation-repeat/)

Latvijas uzdevumos `mid` deva vienu konkrētu ieguvumu. Meklējot ar riņķa līniju un leņķu likumiem, modelis ieteica punktu, kuru pārbaudītie ieprogrammētie paņēmieni šajā uzdevumā nedeva. Pievienojot hordas viduspunktu, Newclid ieguva soļus līdz prasītajai rādiusu vienādībai. Ieslēdzot visas teorēmas, soļus tam pašam mērķim ieguva jau dotajā figūrā. Šis piemērs rāda, kurā meklēšanas situācijā noderēja modelis. [Pārbaude ar ieteikto punktu](../results/latvia-domains/circle-replays.json) · [Skenera novērtējums](rezultati.md)

## Apmācības iestatījumi un atkārtošana

| Apmācība | Parametri | Slāņi × galvas | Platums | Soļi | Gala validācijas zudums | Paraugs starp četriem ieteikumiem pirmajās 200 rindās |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mini` | 2 066 112 | 4 × 4 | 192 | 1 600 | 0,5721 | 57/200 |
| `mini_long` | 2 066 112 | 4 × 4 | 192 | 9 000 | 0,2713 | 125/200 |
| `mid` | 5 115 136 | 6 × 4 | 256 | 9 000 | 0,2350 | 129/200 |
| `small` | 11 211 648 | 6 × 6 | 384 | 20 000 | 0,1524 | 143/200 |

Četrās apmācībās izmantoja trīs izmēru modeļus. Katru sāka ar nejauši iestatītiem svariem. Visās izmantoja CPU, sēklu 0, partijas līdz 32 piemēriem, kontekstu līdz 512 tokeniem un AdamW optimizatoru (β₁ = 0,9, β₂ = 0,95, svaru dilšana matricām 0,1). Platums tabulā ir skaitļu skaits viena tokena iekšējā attēlojumā. Pēc 50, 100, 100 un 200 iesildīšanas soļiem maksimālais mācīšanās ātrums bija attiecīgi 0,002, 0,002, 0,001 un 0,0003. Turpmāk to samazināja pēc kosinusa grafika. Vienīgi `small` izmantoja nejaušu aktivāciju atmešanu ar varbūtību 0,1. Vienlaikus mainījās gan arhitektūra, gan apmācības ilgums un iestatījumi. [Konfigurācijas](../geo-lm/configs/) · [Sākotnējie žurnāli](../results/transformer/)

No piecām saglabātajām svaru kopijām atkārtoti izmērīja zudumu visos 31 017 validācijas atbildes tokenos. Noapaļojot līdz četrām zīmēm aiz komata, visi četri gala rezultāti sakrita ar attiecīgo žurnālu vērtībām. Ar divām `small` svaru kopijām var atjaunot prognozes. Precīzai apmācības turpināšanai trūkst tā brīža optimizatora un partiju stāvokļa. Sākotnējās GenesisGeo avota datnes revīzija un kontrolsumma nav fiksēta, taču atlasītās datnes ir saglabātas. Atsevišķi pilnībā atkārtojot `mini` apmācību ar to pašu sēklu citā programmatūras vidē, ieguva zudumu 0,5311, salīdzinot ar 0,5721 sākotnējā skrējienā. [Kontrolpunktu pārbaude](../results/proposers/local-cpu/validation-repeat/summary.json) · [Atkārtojuma žurnāls](../results/transformer/mini-repeat.jsonl) · [Komandas apmācībai un pārrēķinam](training_setup.md)
