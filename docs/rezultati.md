# ZPD ģeometrijas risinātāja rezultāti

Sākotnējā Latvijas olimpiāžu skenēšanā 18 konfigurācijas pierādīja 21 uzdevumu no 65 sacensību ierakstiem. Labotais dzinējs 190 mērķētos atkārtojumos ieguva trīs pierādījumus vienam papildu uzdevumam. Abu dzinēja versiju ierakstos kopā ir 22 uzdevumi ar pierādījuma transkriptu. Riņķa līniju jomā heiristikas atrada vienu pierādījumu papildus dedukcijas rezultātiem, un modelis kopā ar heiristikām atrada vēl vienu. [Metode](apraksts.md) · [Ieraksti un pierādījumi](../results/latvia-domains/) · [Skenera lapa](results/index.html)

## Latvijas olimpiāžu uzdevumi

### Likumu un meklēšanas stratēģiju salīdzinājums

Katras rindas un stratēģijas saucējs ir tie paši 65 sacensību ieraksti. Sākotnējā skenēšana ar Newclid 3.0.1 Python dzinēju (`c5ae501`) aptver visas 1 170 ierakstu un konfigurāciju kombinācijas. Katrā mēģinājumā atvēlēja 60 s pēc rīku ielādes, 2 048 MiB atmiņas un ne vairāk kā vienu palīgkonstrukcijas priekšlikumu katrā meklēšanas zarā. Visi atrastie pierādījumi izmantoja ne vairāk kā vienu meklēšanā pievienotu punktu. Divu nepierādīto dažādu gadu uzdevumu formalizācijas teksti sakrīt. Skaitot identiskos pierakstus vienreiz, sākotnējā skenēšana pierādīja 21 no 64, un kopā ar labotā dzinēja atkārtojumiem pierādīja 22 no 64. [Konfigurāciju manifests](../results/latvia-domain-plan.json) · [Sākotnējie ieraksti un kopsavilkums](../results/latvia-domains/completed/) · [Atkārtotā uzdevuma avoti](../problems/latvia/geometry_translated/metadata/#source-identity-and-repeated-items)

Vēlāk pārbaudīja vienu sekmīgu 2001./02. gada atklātās olimpiādes formalizāciju. Taisņu leņķis tajā pieļauj arī 120° leņķi starp stariem. Šādā zīmējumā abi pierādāmie apgalvojumi ir aplami. Iepriekš norādītie skaitļi raksturo dzinēja atgrieztos pierādījumu pierakstus. [Precīzais pretpiemērs](../results/latvia-domains/paired-ar/context-followup/construction-audit/)

Izslēdzot šo ierakstu, sākotnējās skenēšanas transkripti aptver 20 no 64 sacensību ierakstiem, bet kopā ar atkārtojumiem — 21 no 64. Atsevišķā eksperimentā 43 iepriekš nesekmīgos ierakstus pārbaudīja ar Yuclid standarta likumiem un algebrisko spriešanu bez jaunu punktu pievienošanas. Astoņu sekunžu budžetā dzinējs ieguva transkriptus 30 ierakstiem (29 dažādiem uzdevumu tekstiem). Pārējos 13 gadījumos dedukcija izsmēla piemērojamos likumus. Šajā salīdzinājumā vienlaikus mainījās dzinējs un likumi. [Yuclid transkripti un atkārtotās pārbaudes](../results/latvia-domains/yuclid-followup/)

| Likumu kopa | Algebriskā spriešana | Dedukcija | Ar heiristikām | Ar `mid` un heiristikām | Dažādi uzdevumi kopā |
| --- | --- | ---: | ---: | ---: | ---: |
| Pilnā (70) | Ieslēgta | 20 | 20 | 20 | 20 |
| Bez 11 līdzības likumiem (59) | Ieslēgta | 15 | 14 | 14 | 15 |
| Riņķa līniju (29) | Ieslēgta | 10 | 11 | 12 | 12 |
| Pilnā (70) | Izslēgta | 0 | 0 | 0 | 0 |
| Bez 11 līdzības likumiem (59) | Izslēgta | 0 | 0 | 0 | 0 |
| Riņķa līniju (29) | Izslēgta | 0 | 0 | 0 | 0 |

Pilnajā kopā visas trīs stratēģijas pierādīja tos pašus 20 uzdevumus no sākotnējiem punktiem. Bez līdzības likumiem abām palīgpunktu stratēģijām bija 14 kopīgi pierādīti uzdevumi, kas visi bija arī starp 15 dedukcijas pierādījumiem. Riņķa līniju kopā 10 dedukcijas pierādījumi saglabājās abās palīgpunktu stratēģijās. Riņķa līniju dedukcija pierādīja arī vienu uzdevumu, kam pilnā dedukcija sasniedza laika limitu. Šis 2021. gada Baltic Way atlases 9. uzdevums dod divdesmit pirmo atšķirīgo pierādīto uzdevumu. Visas trīs riņķa līniju stratēģijas izdrukāja tos pašus 16 soļus. Formalizācijā izlaisti uzdevuma izliektības un punktu secības nosacījumi. [Iznākumi un pierādījumu rādītāji pa uzdevumiem](../results/latvia-domains/domain-proofs/) · [Baltic Way formalizācija](../problems/latvia/geometry_translated/tst/2021_bw/p9.txt)

Sekmīgo dedukcijas mēģinājumu soļu skaita mediāna bija 7 pilnajā kopā, 6 bez līdzības likumiem un 6,5 ar riņķa līniju likumiem. Kopējā ilguma mediāna, ieskaitot ielādi, bija attiecīgi 7,11, 7,85 un 1,89 s. Katras mediānas pamatā ir attiecīgās konfigurācijas sekmīgie mēģinājumi. Katrā likumu kopā atrada atšķirīgu uzdevumu izlasi. [Katras konfigurācijas resursi un salīdzinājumi vienam uzdevumam](../results/latvia-domains/domain-proofs/)

No 1 170 sākotnējiem ierakstiem 136 satur pierādījumu. 569 sasniedza 60 s limitu, 190 beidzās ar taisņu apvienošanas kļūdu, 151 izsmēla dedukciju bez palīgpunktiem un 124 pabeidza viena līmeņa meklēšanu bez pierādījuma. Labotais dzinējs atkārtoja visus 190 kļūdas gadījumus. Tajos bija 125 taimauti, 28 izsmeltas dedukcijas, 34 pabeigtas viena līmeņa meklēšanas bez pierādījuma un trīs pierādījumi vienam uzdevumam. Labotā dzinēja pārklājums visās 18 konfigurācijās paliek atvērts, jo atkārtojumiem atlasīja tikai kļūdas gadījumus. Izsmeltā meklēšana un taimauts raksturo konkrēto mēģinājumu. Visiem 43 sacensību ierakstiem, kas palika bez pierādījuma, vismaz viens mēģinājums sasniedza laika limitu. [Mēģinājumu iznākumu analīze](../results/latvia-domains/failure-audit/) · [Sākotnējie un labotie ieraksti](../results/latvia-domains/completed/)

Pieciem ierakstiem bez pierādījuma sākotnējā riņķa līniju heiristiku meklēšana bija pabeigta viena līmeņa dziļumā. Ar laboto dzinēju katru no tiem atkārtoja pie dziļuma ierobežojuma 1 un 2, saglabājot to pašu 60 s laika un 2 048 MiB atmiņas budžetu. Ar 1. līmeņa ierobežojumu vienu meklēšanu pabeidza bez pierādījuma, un četras sasniedza laika limitu. Ar divu līmeņu ierobežojumu visas piecas sasniedza laika limitu. Taimautu ieraksti neuzrāda izpētīto dziļumu. [Atlases kritērijs un desmit mēģinājumu ieraksti](../results/latvia-domains/depth-followup.json)

1988./89. gada valsts olimpiādes 8. klases 3. uzdevuma atkārtojumā abiem dziļumiem atvēlēja 180 s pēc ielādes un ne vairāk kā 20 DD-AR izsaukumus. Viena līmeņa meklēšana beidzās bez pierādījuma pēc 9 izsaukumiem un 20,938 s meklēšanas, savukārt divu līmeņu meklēšana sasniedza otro līmeni un apstājās bez pierādījuma pie 20 izsaukumu ierobežojuma pēc 70,808 s meklēšanas. [Abu pagarināto mēģinājumu ieraksti](../results/latvia-domains/depth-followup-180.json)

### Ko deva viens palīgpunkts

Abos riņķa līniju jomas ieguvumos atrasto punktu pievienoja sākuma konstrukcijai un palaida dedukciju ar izslēgtiem palīgpunktu rīkiem. Abi atkārtojumi deva to pašu pierādījuma izdruku. Sākotnējā skenēšanā pilnā likumu kopa pierādīja abus uzdevumus arī ar sākotnējiem punktiem. Tabulā ir sākotnējo sekmīgo meklēšanu mērījumi. Kopējais laiks ietver rīku ielādi. [Punktu konstrukcijas un dedukcijas atkārtojumi](../results/latvia-domains/circle-replays.json)

| Uzdevums | Atrastais punkts | Stratēģija | Soļi | Kopējais laiks, s | Maks. atmiņa, MiB |
| --- | --- | --- | ---: | ---: | ---: |
| 2002./03. g. atklātā olimpiāde, 7. kl., 4. uzd. | Trijstūra BCE apvilktās riņķa līnijas centrs | Heiristikas | 11 | 2,213 | 191,2 |
| Tas pats uzdevums | Tas pats centrs | Modelis un heiristikas | 11 | 6,591 | 470,5 |
| 1999./2000. g. skolas olimpiāde, 10. kl., 4. uzd. (00.29) | Nogriežņa AB viduspunkts | Modelis un heiristikas | 16 | 7,441 | 476,7 |

Abos 7. klases pierādījumos centra avots bija heiristika. Dzinējs izmantoja centru, lai sasaistītu ievilktos un centra leņķus un iegūtu EE₁ ⟂ BC. Šī uzdevuma sākotnējie nosacījumi dod arī tiešu pamatojumu. Četri dotie vidusperpendikuli dod AC = AD = DB = BE un AC = CE. No BE = CE seko, ka E atrodas uz BC vidusperpendikula, kas iet caur E₁. [Uzdevuma teksts](../problems/latvia/geometry/open/2002-03_30/grade07/p4.md) · [Centra pierādījuma izdruka](../results/latvia-domains/circle-replays.json)

10. klases uzdevumā punktu piedāvāja `mid` modelis. Izmantojot viduspunktu, dzinējs secina, ka tas un abi riņķa līniju centri atrodas uz vienas taisnes. Tad ar leņķu vienādojumiem iegūst vienādus leņķus pie pamata trijstūrī, ko veido A un abi centri. Vienādās malas ir abu riņķa līniju rādiusi. [Sākotnējās sekmīgās meklēšanas](../results/latvia-domains/completed/circles-combined.jsonl) · [Viduspunkta pierādījums](../results/latvia-domains/circle-replays.json)

No desmit iepriekš izraudzītiem izmēģinājuma uzdevumiem deviņus iekļāva pilnajā skenēšanā, kopā 162 mēģinājumos. Ar ieslēgtu AR dedukcija, heiristikas un kombinētā stratēģija pierādīja attiecīgi 3, 3 un 3 uzdevumus ar pilnajiem likumiem, 3, 2 un 2 bez līdzības likumiem un 1, 1 un 1 ar riņķa līniju likumiem. Nevienā izmēģinājuma uzdevuma pierādījumā meklēšana nepievienoja punktu. Abas tabulā parādītās konstrukcijas atrada ārpus šīs apakškopas. Kombinētajā stratēģijā modeļa izsaukumu apstiprina 10 no 54 ierakstiem. Desmit ieraksti uzrāda nulli izsaukumu, bet 34 taimautiem skaitītāji nav pieejami. [Izmēģinājuma uzdevumu iznākumi](../results/latvia-domains/pilot/)

Atsevišķā skaitliskā pārbaudē priekšlikumu rīkus izsauca tieši uz astoņām izmēģinājuma sākuma konstrukcijām, ko izdevās uzbūvēt ar sēklu 0. Ar šo sēklu izdevās uzbūvēt 27 no 32 modeļa priekšlikumiem un 62 no 64 heiristiku priekšlikumiem. Viens modeļa priekšlikums definēja divus punktus. Piecās pārbaudītajās sēklās 27 modeļa un 52 heiristiku priekšlikumus izdevās uzbūvēt ikreiz, kad izdevās uzbūvēt attiecīgā uzdevuma sākuma konstrukciju. Visos sekmīgajos paplašinātajos zīmējumos izpildījās sākotnēji formalizētais mērķis. Četros derīgajos parauga uzdevumos uzbūvēja visus desmit modeļa un visus 32 heiristiku priekšlikumus katrā sēklā. Šis izmēģinājums mēra priekšlikumu uzbūvējamību, izsaucot rīkus neatkarīgi no dedukcijas iznākuma. [Zīmējumu pārbaudes dati](../results/latvia-domains/pilot/root-probe.json)

### Ko mainīja līdzības likumi un algebriskā spriešana

No 20 pilnās dedukcijas pierādījumiem septiņos lietoja kādu no 11 izņemtajiem likumiem. Trijos no šiem septiņiem sašaurinātā kopa atrada citu ceļu. Piemēram, 2021./22. gada Atklātās matemātikas olimpiādes 9. klases 3. uzdevumā pilnā konfigurācija izmantoja trijstūru līdzību un attiecības septiņos soļos. Sašaurinātā konfigurācija piecos soļos ieguva vajadzīgās malu vienādības, izmantojot AE = BD un divas leņķu vienādības, lai pierādītu trijstūru vienādību pēc pazīmes leņķis–mala–leņķis. To pašu izvēlas oficiālais risinājums. Triju alternatīvo pierādījumu pārbaudē uz divām papildu zīmējumu sēklām visi seši atkārtojumi atkārtoja numurētos secinājumus. [Salīdzinājums pa uzdevumiem](../results/latvia-domains/#removing-similarity-rules) · [Oficiālais risinājums, 8. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2020-2030/2022_AMO_uzd_atr.pdf#page=8)

No pieciem uzdevumiem, ko pilnā konfigurācija pierādīja, bet sašaurinātā nepierādīja, trijos sašaurinātā dedukcija izsmēla likumus un divos sasniedza limitu. Abus taimautus atkārtoja ar sākotnējo dzinēju un 180 s budžetu. Atklātās olimpiādes 2001./02. gada 10. klases 4. uzdevumā izdevās iegūt pilnās konfigurācijas 21 soļa pierādījumu. Otrajā, 2002./03. gada 7. klases 4. uzdevumā, dedukcija izsmēla likumus. Pagarinātā budžeta rezultāti ir atsevišķi no 60 s mērījumiem. [Abu atkārtojumu ieraksti](../results/latvia-domains/restricted-budget-180.json)

Trīs gadījumos, kuros sākotnējā 59 likumu dedukcija izsmēla likumus, labotajā dzinējā pārbaudīja abas likumu pamatkopas un visas sākotnējā pilnajā pierādījumā citēto izņemto likumu apakškopas. Kopā veica 13 mēģinājumus ar AR un 60 s budžetu. 2015./16. gada novada olimpiādes 11. klases 3. uzdevumā pietika atjaunot līdzības pazīmi pēc diviem leņķiem (`r34`). Iegūtā izdruka sakrita ar sākotnējo pilnās dedukcijas izdruku. 1987./88. gada sagatavošanās olimpiādes 7. klases uzdevumā 88.17 pietika ar pretējas orientācijas līdzīgo trijstūru īpašību likumu `r53`. Šajā alternatīvajā pierādījumā saglabātais likums `r78` izsecināja līdzību no trijstūru vienādības. 2015./16. gada valsts olimpiādes 9. klases 2. uzdevums visos piecos jaunajos mēģinājumos sasniedza laika limitu, arī ar 70 likumiem. Rezultāti parāda, ar kuriem atjaunotajiem likumiem šajos mēģinājumos pietika pierādījumam. [Likumu atjaunošanas mērījumi, nosacījumi un pierādījumi](../results/latvia-domains/rule-addback/)

Visos 136 sākotnējos pierādījumu ierakstos izmantota algebriskā spriešana (AR). Ar izslēgtu AR deviņas konfigurācijas 585 mēģinājumos neieguva pierādījumu. No 20 pilnās dedukcijas uzdevumiem, kas bija pierādīti ar AR, bez AR 16 izsmēla likumus un četri sasniedza laika limitu. No tiem pašiem 20 uzdevumiem labotais dzinējs ar AR sākotnējā budžetā atkārtoja 19 izdrukas burtiski. Vienam uzdevumam beidzās laiks. Atkārtojumā ar 180 s budžetu tam ar AR ieguva alternatīvu 17 soļu pierādījumu, savukārt bez AR dzinējs izsmēla likumus. [Pāru salīdzinājums un atkārtojumi](../results/latvia-domains/paired-ar/) · [Pierādījumu rādītāji visās konfigurācijās](../results/latvia-domains/domain-proofs/)

Divdesmit sākotnējos pilnās dedukcijas pierādījumos bija 161 numurēts solis. Pierādījumu garums bija no 3 līdz 21 solim, mediāna 7. Katru numurēto soli var sasniegt, sekojot izdrukātajām atsaucēm atpakaļ no mērķa. Algebriskā pielikuma pārbaudē 14 no 48 soļiem izrietēja no pašā solī uzskaitītajiem vienādojumiem. Vēl desmit izdevās pamatot, pievienojot tiešus vienādojumus no sākuma konstrukcijas. Atlikušajos 24 soļos ar šiem vienādojumiem nepietika. [Pierādījumu uzskaite](../results/latvia-domains/#read-a-numbered-proof) · [Algebras soļu pārbaude](../results/latvia-domains/paired-ar/#how-much-of-each-transcript-can-be-checked)

Papildu pārbaudē no šiem 24 soļiem četrus varēja pamatot, izmantojot arī agrāk izdrukātos vienādojumus. Vēl diviem vajadzēja vienādojumus, kas izriet no iepriekš minētas punktu piederības vienai taisnei vai riņķa līnijai. Četri no sešiem pamatojumiem ir atkarīgi no agrākiem AR soļiem, kuru atvasinājumu no izdrukātās informācijas joprojām nevarēja atjaunot. Pētot atlikušos 18 soļus, 11 pamatoja ar konstrukcijas vienādojumiem, vienā gadījumā izmantojot arī divas iepriekšējas dedukcijas par viduspunktiem. Vēl četrus pamatoja ar papildu ģeometriskām sakarībām. Pārējiem trim apgalvojumiem atrada pretpiemērus citā formalizācijas pieļautā staru vai vienādmalu trijstūra novietojumā. [Precīzās pārbaudes un pretpiemēri](../results/latvia-domains/paired-ar/context-followup/construction-audit/) [Vienādojumi, premisu atsauces un pārbaudes kods](../results/latvia-domains/paired-ar/context-followup/)

### Piemērs pēc dzinēja labojuma

2024./25. gada valsts olimpiādes 9. klases 2. uzdevumā punkts D dala trijstūra ABC malu AB attiecībā AD : DB = 2 : 1. Mediāna BE krusto CD punktā F. Jāpierāda BF = FE. Apzīmēsim AD viduspunktu ar T. Tad AT = TD = DB, tātad D ir BT viduspunkts. Trijstūrī ADC nogrieznis TE savieno malu viduspunktus, tāpēc TE ∥ DC. Trijstūrī BTE taisne caur BT viduspunktu D ir paralēla TE, un tā krusto BE viduspunktā F. Tātad BF = FE.

Formalizācijā sākotnējās malas trīsdaļīgais dalījums jau dod T. Pēc taisņu apvienošanas labojuma visas trīs pilnās likumu kopas stratēģijas ieguva pierādījumu bez jauna punkta. Oficiālajā pirmajā atrisinājumā izmanto CD viduspunktu un divus vienādus trijstūrus. Otrais atrisinājums izmanto laukumu attiecības. Kopā ar šo uzdevumu pētījumā salīdzinātas piecu uzdevumu izdrukas ar oficiālajiem atrisinājumiem. [Piemērs un forma, ko saņem dzinējs](../results/latvia-domains/#recovered-grade-9-proof) · [Pieci salīdzinājumi](../results/latvia-domains/paired-ar/#comparison-with-official-solutions) · [Oficiālie atrisinājumi, 1.–2. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_75_uzd_ATR_9_12_klase.pdf#page=1)

### Formalizāciju kvalitāte un dalībnieku vērtējumi

No 4 160 zīmēšanas mēģinājumiem ar 64 jaunām sēklām katrai no 65 formalizācijām izdevās uzbūvēt 3 940 figūras. Visās uzbūvētajās figūrās izpildījās visi formalizētie mērķi. Atlikušajās 220 konstruktoram neizdevās izveidot figūru. Sešus automātiski pieņemtus uzdevumus pārbaudīja arī pret oficiālo tekstu, reģistrējot atšķirības ģeometrisko nosacījumu pierakstā. Avotu izlasi pārbaudīja ar MI palīdzību. [Zīmējumu dati](../results/latvia-audit/) · [Avotu salīdzinājums](../problems/latvia/geometry_translated/REVIEW.md#findings-for-the-six-selected-translations)

No 57 automātiski pieņemtajiem gadījumiem četros vismaz vienai sākotnējā pieraksta versijai bija tikai četri sekmīgi zīmējumi. Paplašinot pārbaudi līdz 16 sēklām, katrai no astoņām šo gadījumu versijām izdevās uzbūvēt 10 līdz 14 figūras, no tām vismaz sešas ar sēklām 6–15. Visās uzbūvētajās figūrās izpildījās formalizētie mērķi. Vēl piecos automātiski pieņemtajos gadījumos vismaz vienai versijai sākotnēji bija taisņu apvienošanas kļūda. Ar laboto dzinēju pilnajā konfigurācijā abas versijas visos piecos gadījumos sasniedza 60 s laika limitu. Formālā pieraksta atbilstību uzdevuma tekstam joprojām vērtē avotu pārbaudē. [Atlase un abu versiju mērījumi](../results/latvia-audit/acceptance-followup.json)

1998./99. gada valsts olimpiādes 12. klases 2. uzdevumā punktam M jāatrodas nogriežņa AB iekšpusē. Formalizācija sākotnēji izvietoja M uz visas taisnes AB. Abos pārbaudes sēklu blokos punktu ārpus nogriežņa nevarēja izmantot vajadzīgo hordu konstrukcijai. Pievienojot nogriežņa iekšpuses nosacījumu, turpmākajā blokā sekmīgo zīmējumu skaits pieauga no 32 līdz 62 no 64. Abas versijas labotajā pilnajā dedukcijā sasniedza 60 s limitu. [Konstrukciju pāru pārbaude](../results/latvia-audit/#why-the-two-circle-construction-failed-most-often)

Oficiālos punktus sasaistīja ar trim skenētajiem 9. klases uzdevumiem. Katra ranga pamatā ir attiecīgās dalībnieku grupas pieci uzdevumi. Vidējos vērtējumos iekļāva visus publicētos dalībniekus. 2024./25. gada failā 2. uzdevumam ir 359 punkti 73 rindās, tostarp 29 pilni vērtējumi. Četrās rindās norādītais kods `n` kopvērtējumam deva nulli. [Oficiālās 2015./16. gada tabulas, 147.–148. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Gramatas/Uzd_krajumi/Mat_Sac_4-9_15-16_2016.pdf#page=147) · [Oficiālie 2024./25. gada rezultāti](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Dazadi/VOL_2025_rezultati_publicet_atlase.xlsx) · [Punktu sadalījums un uzdevuma avots](../results/latvia-audit/official-scores/national-2025-grade09.json)

| Sacensības un uzdevums | Dalībnieki | Vidēji no 10 | Vieta grupā | Pilnās dedukcijas iznākums |
| --- | ---: | ---: | ---: | --- |
| 2015./16. g. valsts olimpiādes fināls, 2. uzd. | 81 | 3,92 | 2. | Sākotnējais un labotais dzinējs ieguva pierādījumu |
| 2015./16. g. Atklātā olimpiāde, 3. uzd. | 395 | 5,69 | 1. | Sākotnējam dzinējam radās kļūda, labotais sasniedza laika limitu |
| 2024./25. g. valsts olimpiādes fināls, 2. uzd. | 73 | 4,92 | 4. | Sākotnējam dzinējam radās kļūda, labotais ieguva pierādījumu |

Trīs uzdevumi pārstāv atšķirīgas dalībnieku grupas. Šie dati ļauj aprakstīt katru gadījumu, un tie neatbalsta vispārīgu secinājumu par saistību starp skolēnu punktiem un skenera rezultātu Latvijā. [Punkti un salīdzinātie risinātāja iznākumi](../results/latvia-audit/official-scores/) · [Skenēšanas un atkārtojumu ieraksti](../results/latvia-domains/completed/)

Starptautiskajā matemātikas olimpiādē (IMO) bija seši gadi ar diviem dažādiem oficiālajiem uzdevumiem vietējā etalonā. Katra gada pārī abus uzdevumus risināja viena dalībnieku grupa. Trijos pāros dedukcija pierādīja vienu no abiem uzdevumiem. Šajos trijos pāros augstāks vidējais vērtējums bija pierādītajam uzdevumam. Pārējos trijos pāros dedukcijas iznākumi sakrita. Šis salīdzinājums raksturo sešus etalonā pārstāvētos pārus. [Pāru dati un oficiālās punktu tabulas](../results/local-cpu/imo/score-comparison.md)

2025. gada Latvijas IMO komandas atlases 12 dalībniekiem ar pilniem visu triju dienu rezultātiem divu ģeometrijas uzdevumu vidējie vērtējumi bija 0,33 un 1,17 punkti no 7. Abiem pilnā dedukcija sasniedza 60 s limitu. Pirmajā uzdevumā lietoja oficiālajā atrisinājumā izvēlēto leņķu interpretāciju. Citā grupā 15 dalībniekiem bija atzīmes par visiem astoņiem piektās NNV kārtas mājasdarbu uzdevumiem. Pilnā dedukcija visos astoņos sasniedza laika limitu. Ar riņķa līniju likumiem piecos gadījumos dedukcija izsmēla likumus un trijos sasniedza limitu. Tādēļ šajās divās Latvijas grupās pierādījuma esamība uzdevumus nenošķīra. Starptautiskās olimpiādes trijos pāros ar atšķirīgu risinātāja iznākumu Latvijas delegācijas dalībnieki 15 no 18 salīdzinājumiem vairāk punktu saņēma par pierādīto uzdevumu, bet trijos vērtējumi sakrita. [Latvijas komandas atlase](../results/latvia-audit/official-scores/imo-selection-2025/) · [NNV mājasdarbi](../results/latvia-audit/official-scores/nnv-2025-round5/) · [Latvijas delegācijas IMO](../results/local-cpu/imo/latvian-delegation/)

## 1. Standarta kopas un salīdzinājums ar AlphaGeometry

Newclid standarta kopām lietoja Yuclid ar 60 s un 2 048 MiB budžetu. Papildu konfigurācijas palaida uz tiem etalona ierakstiem, kuros sākotnējā dedukcija neieguva pierādījumu. Meklēšanā atļāva līdz diviem palīgkonstrukcijas līmeņiem. Konfigurāciju kopējais rezultāts skaita katru etalona identifikatoru vienreiz. [Vēsturisko etalonu ieraksti](../results/) · [CPU pārbaudes konfigurācijas un pierādījumi](../results/local-cpu/)

| Sākotnējais etalons | Dedukcija | Papildu ar heiristikām | Papildu ar `mini_long` | Papildu ar `mid` | Pierādīti etalona ieraksti kopā |
| --- | ---: | ---: | ---: | ---: | ---: |
| JGEX-AG-231 | 205/231 | 8/26 | 5/26 | 5/26 | 217/231 |
| IMO-AG-30 (29 pieejamas formalizācijas) | 15/29 | 0/14 | 0/14 | 1/14 | 16/29 |
| `imo_102_requires_aux` | 0/101 | — | 3/101 | 6/101 | 7/101 |

AlphaGeometry autori publicēja DD+AR un pilnās sistēmas rezultātus attiecīgi 198 un 228 JGEX uzdevumiem, kā arī 14 un 25 IMO-AG-30 uzdevumiem. Vietējā IMO komplektā trūkst 2000. gada 1. uzdevuma. Diviem oficiālajiem uzdevumiem ir divas formalizācijas. Atsevišķās formalizācijās jau ir cilvēku izraudzīti konstrukcijas punkti. Atšķiras arī dzinēji, palīgpunktu meklēšana un eksperimenta iestatījumi. Skaitļi raksturo katra publicētā etalona iznākumu. [AlphaGeometry autoru tabula](https://github.com/google-deepmind/alphageometry#results) · [Vietējās IMO formalizācijas](../results/local-cpu/imo/problems.txt)

2026. gada 22. novembra CPU pārbaudē `imo_102_requires_aux` kopā heiristikas pierādīja 4 no 101 etalona ieraksta, `mini_long` un `mid` katrs piecus. Visas trīs metodes kopā pierādīja 11 ierakstus, ieskaitot divus uzdevumus ar diviem pieraksta variantiem katram. Ar fiksētu ģeometrijas sēklu Python jaukšanas sēklas maiņa izmainīja nogriežņu vienādību pieraksta secību modeļa ievadē. Vienam 2022. gada IMO uzdevumu īsā saraksta piemēram `mini_long` ieguva pierādījumu ar divām no trim pārbaudītajām jaukšanas sēklām. [Lokālie uzdevumu ieraksti](../results/local-cpu/imo_102_requires_aux/) · [Jaukšanas sēklu pārbaude](../results/local-cpu/#python-hash-seed-sensitivity)

## 2. Transformera apmācība un precizitāte

`mini` un `mini_long` izmanto to pašu 2,1 miljonu parametru arhitektūru. `mini` apmācīja 1 600 soļus, bet `mini_long` 9 000 soļus. `mid` (5,1 miljoni parametru) apmācīja 9 000 soļus. Pie 9 000 soļiem validācijas zudums bija 0,271 modelim `mini_long` un 0,235 modelim `mid`. Lielāko `small` modeli (11 211 648 parametri) apmācīja ar 98 008 GenesisGeo apmācības piemēriem līdz 20 000 soļiem. Mazākais validācijas zudums 0,1524 tika sasniegts 20 000. solī. Agrīnie skrējieni uz diviem CPU kodoliem ilga apmēram 14 min (`mini`), 1,5 h (`mini_long`) un 3,4 h (`mid`). [Apmācības un modeļu konfigurācijas](geo-lm.md) · [Apmācības reģistrs](../results/local-cpu/small-training.jsonl) · [Precīzs gala kontrolpunkta mērījums](../results/local-cpu/small-final.json)

Uz tiem pašiem 200 atliktajiem GenesisGeo piemēriem vērtēja pirmā palīgpunkta sakritību. Stingrais mērs salīdzina punkta identifikatoru un predikātus, saglabājot argumentu secību un atkārtojumus. Atsauce bez predikātiem skaitās nesakritība. Citādi pierakstīta ģeometriski līdzvērtīga konstrukcija var sekmīgi palīdzēt pierādījumā arī tad, ja tā nesakrīt ar atsauci. [Mēra definīcija un katra piedāvājuma dati](../results/local-cpu/#first-point-prediction)

| Kontrolpunkts | Pirmais piedāvājums sakrīt | Kāds no četriem sakrīt |
| --- | ---: | ---: |
| `mini` (1 600) | 15/200 | 57/200 |
| `mini_long` (9 000) | 81/200 | 125/200 |
| `mid` (9 000) | 99/200 | 129/200 |
| `small` (6 300) | 92/200 | 137/200 |
| `small` (20 000) | 113/200 | 143/200 |

Pie 6 300 soļiem `small` pierādīja 6 no 26 JGEX un 1 no 14 IMO gadījumiem, kuros dedukcija viena pati nebija ieguvusi pierādījumu. Visās septiņās sekmīgajās meklēšanās dedukcija atkārtoja pierādījumu pēc atrasto punktu pievienošanas sākuma konstrukcijai. Šos pašus septiņus uzdevumus bija pierādījusi kāda iepriekšējā konfigurācija. Pēc 20 000 soļiem modelis pierādīja 6 no 26 JGEX un 0 no 14 IMO. Lielāka sakritība ar pirmajiem palīgpunktiem GenesisGeo validācijā šajā pārbaudē nepalielināja pierādīto JGEX vai IMO uzdevumu skaitu. [Starpposma mērījumi](../results/local-cpu/#frozen-geo-lm-small-checkpoint) · [Pabeigtās apmācības mērījumi](../results/local-cpu/#completed-training-run)

## 3. Agrīnie CPU izmēģinājumi

Agrīnajā JGEX pārbaudē dedukcija ar 30 s budžetu pierādīja 71 no pirmajiem 73 uzdevumiem. Heiristikas ar 15 s budžetu ieguva abus atlikušos pierādījumus, pievienojot attiecīgi vienu un divus palīgpunktus. `mini` modelis ar 1 600 apmācības soļiem un 60 s budžetu abos uzdevumos atrada derīgu nogriežņa viduspunktu. `mini_long` kontrolpunkts ar 9 000 soļiem pierādīja vienu no abiem. Šie atšķirīgie budžeti un divi uzdevumi ierobežo modeļu salīdzinājumu. [Abu sākotnējo uzdevumu ieraksti](../results/jgex_ag_231/mini_model.jsonl) · [Heiristiku ieraksti](../results/jgex_ag_231/heuristics_only.jsonl) · [Ilgāk apmācītā modeļa ieraksti](../results/jgex_ag_231/mini_long_model.jsonl)

Komplektā ar pieciem paraugiem pilnā dedukcija pierādīja Varinjona teorēmu, pieskares un hordas leņķi, ortocentra atspoguļojumu un taisnleņķa trijstūra mediānas īpašību. Dzinējs noraidīja sacerēto kļūdaino formalizāciju. Jomu salīdzinājumā ar `mid` un bez tā pierādīja tās pašas 17 no 30 parauga un likumu iestatījuma kombinācijām. Visos šajos pierādījumos meklēšanas dziļums bija nulle. [Paraugu ieraksti](../results/examples/) · [Jomu paraugu salīdzinājums](../results/latvia-domains/pilot/)

## 4. Piedāvātāju salīdzinājums

Vietējā CPU pārbaudē salīdzināja piecu Geo-LM kontrolpunktu un divu ārējo modeļu prognozes vieniem un tiem pašiem 50 GenesisGeo validācijas piemēriem. Tabulā norādīts stingro sakritību skaits un mediānais priekšlikumu ģenerēšanas laiks uz piemēru. Ģenerēšanas tokenu ierobežojums bija 64 Geo-LM modeļiem un 20 ārējiem modeļiem. GenesisGeo modeļa apmācības datu iespējamā pārklāšanās ar pārbaudes piemēriem ierobežo neatkarīgu salīdzinājumu. [Kopīgo 50 piemēru dati un iestatījumi](../results/local-cpu/#first-point-prediction) · [Publicētā datu tabula](../results/local-cpu/summary.json)

| Modelis | Pirmais sakrīt | Kāds no četriem sakrīt | Mediāna, s |
| --- | ---: | ---: | ---: |
| `mini` | 3/50 | 12/50 | 0,08 |
| `mini_long` | 17/50 | 33/50 | 0,12 |
| `mid` | 23/50 | 32/50 | 0,84 |
| `small` (6 300) | 19/50 | 34/50 | 1,15 |
| `small` (20 000) | 28/50 | 35/50 | 0,62 |
| GenesisGeo | 28/50 | 33/50 | 9,88 |
| SmolLM2-360M-Instruct | 1/50 | 4/50 | 13,64 |

2026. gada 12. novembra salīdzinājumā izmantoja atšķirīgu sakritības mēru un dažāda lieluma izlases. `mid` pirmais piedāvājums sakrita 103 no 200 piemēriem, SmolLM2-360M vienā no 50 un GenesisGeo astoņos no 15. Qwen modeļiem pārbaudīja trīs līdz piecus piemērus katram. Vēlākā AlphaGeometry saderības pārbaudē pabeidza trīs piemērus. Šie mērījumi raksturo atsevišķu piedāvātāju darbību. [Sākotnējā salīdzinājuma pilnā tabula](../results/proposers/table.md) · [AlphaGeometry saderības pārbaude](../results/local-cpu/#first-point-prediction)

Atsevišķajā viena līmeņa JGEX eksperimentā pilnā Python dedukcija pierādīja 5 no 60 atlasītajiem uzdevumiem un 32 reizes sasniedza laika limitu. Heiristikas pārbaudīja 31 no 55 atlikušajiem uzdevumiem. No tiem 26 sasniedza limitu, un pierādījumu nebija. Pilns visu piedāvātāju salīdzinājums JGEX uzdevumos visās trijās likumu kopās vēl ir atvērts. [Pabeigto un plānoto mērījumu pārklājums](../results/compare/table.md)

2026. gada 25. novembra papildpārbaudē no šiem 60 ierakstiem reproducējami atlasīja četrus, divus no vēsturiski pierādītās un divus no nepierādītās Yuclid grupas. Visās trijās likumu kopās dedukcija ar 60 s budžetu šiem četriem uzdevumiem neieguva pierādījumu. Tāpēc katrā kopā tos pārbaudīja arī ar heiristikām un modeļiem `mini`, `mini_long` un `mid`. No 60 mēģinājumiem 51 sasniedza laika limitu, pieci izsmēla dedukciju, un četri pabeidza viena līmeņa meklēšanu bez pierādījuma. Šīs mazās izlases iznākumi neļauj salīdzināt piedāvātājus pēc iegūto pierādījumu skaita. [Atlase, iestatījumi un mērījumu tabula](../results/compare-light/)

## Secinājumi

1. Skeneris lieto izvēlēto likumu kopu un resursu budžetu, glabā pierādījuma gaitu un uzrāda meklēšanā pievienoto punktu. Latvijas darba kopā sākotnējais dzinējs pierādīja 21 no 65 sacensību ierakstiem. Labotais dzinējs atlasītos atkārtojumos pievienoja vienu uzdevumu. Apvienojot vienādos formalizācijas tekstus, kopā pierādīja 22 no 64. Vienā no sekmīgajiem ierakstiem precīzs pretpiemērs parādīja, ka abi formalizētie mērķi nav spēkā visiem pieļautajiem zīmējumiem. Izslēdzot šo ierakstu, sākotnēji sekmīgi bija 20 no 64 sacensību ierakstiem, bet kopā ar atkārtojumiem — 21 no 64. [Pretpiemērs un nosacījumi](../results/latvia-domains/paired-ar/context-followup/construction-audit/)
2. Sākotnējā 60 s pārbaudē pierādījumi parādījās visās trijās likumu kopās ar ieslēgtu AR. Noņemot ar līdzību saistītos likumus, 15 uzdevumus pierādīja dedukcija. Trijos gadījumos dzinējs atrada atšķirīgu pamatojumu.
3. Ar riņķa līniju likumiem pierādījumu skaits pieauga no 10 līdz 11 ar heiristikām un līdz 12 ar kombinēto stratēģiju. Katras sekmīgās papildu konstrukcijas ieguldījumu pārbaudīja ar dedukciju un jau pievienotu punktu.
4. Zīmējumu pārbaudē visi 3 940 uzbūvētie zīmējumi atbilda formalizētajiem mērķiem. Algebras pārbaudē 24 no 48 soļiem izrietēja no solī un sākotnējā konstrukcijā tieši uzrakstītajiem vienādojumiem. Sešiem papildu soļiem atrada lokālus pamatojumus, pieņemot agrāk izdrukātos faktus.
5. Trijos IMO pāros ar atšķirīgiem dedukcijas iznākumiem dalībnieku vidējais vērtējums bija augstāks pierādītajam uzdevumam. Divās atsevišķās Latvijas grupās pilnā dedukcija nesniedza pierādījumu nevienam no pārbaudītajiem uzdevumiem, lai gan skolēnu vidējie punkti atšķīrās.

Skenēšanas un publicēto tabulu atjaunošanas komandas ir [jomu dokumentācijā](domains.md#scan-the-accepted-latvian-translations) un [rezultātu arhīvā](../results/latvia-domains/#complete-scan).
