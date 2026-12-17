# Skenera pārbaude jaunā uzdevumu izlasē

2026. gada 2. decembrī palīgpunktu meklēšanas pārbaudei atlasīja **20 Latvijas un 10 ASV matemātikas olimpiādes (USAMO) uzdevumu grupas**. Katru pieņemto uzdevumu pārbaudīja divreiz no tās pašas figūras. Vienā mēģinājumā skeneris izmantoja dotos punktus, otrā tas drīkstēja meklēt vienu palīgpunktu. Atlases brīdī reģistrēja uzdevumu identifikatorus un kontrolsummas. Risinātāju atlases laikā neizmantoja. 17. decembra mērījumā neviena izdruka neizturēja visu soļu neatkarīgo pārbaudi. [Atlasītās grupas](cohorts.json) · [Mērījuma dati](dec17-reviewed/README.md) · [Atlases programma](../../bench/scanner_holdout.py)

<a id="selection"></a>

## Kā atlasīja uzdevumus

Latvijas izlasē ir astoņi valsts posma uzdevumi un pa četriem atklātās olimpiādes, novada un skolas posma uzdevumiem. Izvēlējās ierakstus, kurus iepriekšējā šķirošanā ar augstu pārliecību atzina par pierādīšanas uzdevumiem. Tajos nebija norādes uz nepieciešamu zīmējumu vai papildu pārbaudi, apvienotiem tekstiem vai pazudušu formulu. Pirms atlases apvienoja zināmos atkārtojumus un vienādos tekstus pēc pieraksta vienādošanas. Izslēdza grupas, kas jau bija sākotnējā 80 uzdevumu darba sarakstā vai šķirošanas pārbaudes izlasē. Katrā sacensību veidā izvēlējās grupas ar mazāko SHA-256 vērtību, lietojot reģistrā norādīto sēklu. Sākotnējo krājumu jau bija šķirojuši MI rīki. Jauna šajā izlasē ir pārbaude ar risinātāju.

ASV uzdevumu avots ir Newclid datne `usamo.txt` versijā `ac6550732a950564cf7614d605b5bf1eadd29701`. Izslēdza ierakstus, kuru identifikators vai formālais pieraksts sakrita ar citas Newclid komplektā iekļautas kopas ierakstu. Salīdzinājumā vienādoja atstarpes un punktu vārdus nosaukšanas secībā, saglabājot konstrukciju secību, argumentu vietas un mērķi. Līdzvērtīgas teorēmas ar atšķirīgām konstrukcijām var palikt neatklātas. Nav zināms arī viss izmantoto modeļu iepriekšējās apmācības saturs. Ja vēlāk atklāj pārklāšanos, to reģistrē pirms vērtēšanas un sākotnējo rindu saglabā. [Datu avots fiksētajā versijā](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/problems_datasets/usamo.txt)

No repozitorija saknes ar komandu `python -m bench.scanner_holdout` atkārto atlasi un pārbauda reģistru. Tā SHA-256 kontrolsumma ir `4e1c13b799e59e4220bbba83ee05929f8e5022a3d28c9952a7baa8552a95c223`.

## Ievadu sagatavošanas rezultāts

Visiem 20 Latvijas uzdevumiem salīdzināts arhīva teksts ar LU NMS publicēto uzdevumu datni. Saglabāta saite, lapas numurs un oriģinālā dokumenta SHA-256 kontrolsumma. Divi uzdevumi nāk no viena dokumenta, tāpēc pārbaudīti 19 avota dokumenti. Katram uzdevumam atsevišķi uzrakstīti sākotnējie pieņēmumi un tas, kas tieši jāpierāda. Izmantoti uzdevumu formulējumi. [Avotu un ievadu pārbaudes reģistrs](ievadu-parbaude.json)

- **13 Latvijas uzdevumiem ir JGEX melnraksts.** To 15 mērķu pieraksti iztur sintakses pārbaudi. Diviem uzdevumiem jāpierāda abu pretējo malu pāru paralelitāte. Abus mērķus vērtē vienā un tajā pašā figūrā, vienu uzdevumu skaita vienreiz. Melnraksti vēl gaida matemātisku pārbaudi. Piemēram, taisnes un nesaistīta garumu attiecība var pieļaut punktu ārpus avotā noteiktā nogriežņa.
- **Sešiem Latvijas uzdevumiem reģistrēts vēl neatrisināts ievades jautājums.** To vidū ir iekšējo leņķu summa, vienādi laukumi ar prasību par ietveršanu un gadījumi, kuros avots pieļauj viduspunkta sakritību ar citu punktu.
- **Vienam Latvijas uzdevumam konstatēta pārklāšanās.** 2013./14. gada skolas posma 11. klases 3. uzdevumā jau izstrādes piemērā lietotā teorēma par ortocentra spoguļattēlu jāpiemēro trim malām. Vietējā tekstā spoguļattēla definīcijā izkritušas zīmes ⟂ un =. Oriģinālā tās redzamas 7. lappusē. Rinda paliek sākotnējā saucējā ar zināmas pārklāšanās atzīmi, un to izdala atsevišķi no jaunajiem gadījumiem. [Olimpiādes avots](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/SOL/2010-2020/so64_uzd.pdf#page=7) · [Izstrādes piemērs](../../problems/examples/orthocenter_reflection.txt)
- **Par visiem desmit USAMO ierakstiem salīdzināts uzdevuma teksts un sākuma figūra.** Astoņos gadījumos izmantota olimpiādes uzdevumu lapa, 1988. un 2023. gada uzdevumiem pieejamā teksta pārpublicējums. Deviņi no desmit iesaldētajiem pierakstiem iztur sintakses pārbaudi. Nevienā nav risinājuma konstrukciju atdalītāja `|`. Tomēr astoņos ierakstos nosaukti arī avotā vārdā nenosaukti punkti, piemēram, dota apvilktā riņķa līnija apzīmēta ar iepriekš aprēķinātu centru. Vienā ierakstā jaunais punkts vajadzīgs, lai izteiktu, ka trīs taisnes krustojas vienā vietā. Reģistrs norāda atšķirību katram uzdevumam.
- **Sešiem USAMO uzdevumiem sagatavoti koriģēti ievades melnraksti.** Tajos noņemti liekie centri un atjaunoti tie sākotnējie nosacījumi, kurus var uzreiz izteikt. 2005. gada 3. uzdevumā ar labojumu `q = on_line q b c` vien nepietiktu. Oriģinālā dotas arī prasības par punktiem uz nogriežņa, četrstūru izliekumu un pretējām pusplaknēm. Savukārt 1999. gada 6. uzdevuma formālajā mērķī jau norādīts, tieši kurām divām malām jābūt vienādām, lai gan avots prasa pierādīt vienādsānu īpašību. Pirms mērījuma jāapstiprina atļautie novietojumi, secinājuma stiprums un tas, kuri punkti godīgi pienākas abiem meklēšanas režīmiem. [2005. gada 3. uzdevums, 1. lpp.](https://olimpicos.net/files/usamo/USAMO_2005_Q1-6.pdf#page=1) · [1999. gada 6. uzdevums, 2. lpp.](https://olimpicos.net/files/usamo/USAMO_1999_Q1-6.pdf#page=2)


Piecu koriģēto USAMO ievadu novietojumi vēlreiz salīdzināti ar avotu un katrai skicei piesaistīti pārbaudāmi nosacījumi. 1990. gada uzdevumā uz katras augstuma taisnes pārbauda divus dažādus krustpunktus. 2005. gada uzdevumā nozīme ir arī abu četrstūru virsotņu secībai un pusplaknēm. 2013. gada uzdevumā trīs otrie krustpunkti jāmeklē tieši uz nogriežņa AP. 2014. gada uzdevumā pārbauda iekšējās bisektrises staru un no A atšķirīgo krustpunktu. 2023. gada uzdevumā Q jāatrodas uz taisnes BC un jāatšķiras no B. Katras skices kontrolsumma ir laukā `placement_review`. [1990. gada uzdevumu lapa](https://olimpicos.net/files/usamo/USAMO_1990_Q1-5.pdf#page=1) · [2005. gada uzdevumu lapa](https://olimpicos.net/files/usamo/USAMO_2005_Q1-6.pdf#page=1) · [2013. gada uzdevumu lapa](https://f.hubspotusercontent30.net/hubfs/981338/Math%20Competition%20Problems_PDFS/2013USAMO_Day1.pdf) · [2014. gada uzdevumu lapa](https://f.hubspotusercontent30.net/hubfs/981338/Math%20Competition%20Problems_PDFS/2014USAMO_Day2.pdf) · [2023. gada uzdevuma teksts](https://web.evanchen.cc/exams/USAMO-2023-notes.pdf#page=2)

JGEX skicē konstrukcijas nosaukums var ierobežot tikai zīmējuma izveidi. Piemēram, Newclid `acute_triangle` zīmē šaurleņķa trijstūri, bet neievieto pierādījuma nosacījumos nevienu nevienādību. Vērtējot, kas ar doto ievadi ir pierādīts, jāņem vērā arī šī atšķirība. [Lietotā Newclid konstrukcijas definīcija](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/constructions/free.py#L105-L119)

No repozitorija saknes projekta Python vidē palaiž `python -m bench.scanner_holdout --check-inputs`. Komanda salīdzina atlasītās rindas un to kontrolsummas ar iesaldēto reģistru, pēc tam pārbauda konstrukciju un mērķu pierakstu. Tā nepalaiž ģeometrijas risinātāju. Saglabātās avotu datņu kontrolsummas var vēlreiz pārbaudīt, lejupielādējot reģistrā norādīto datni un lietojot `sha256sum`. 2023. gada USAMO pārpublicējumu izlasīja vietnē un pārbaudīja ar otru teksta avotu. Šai datnei lokāla kontrolsumma nav reģistrēta.

<a id="protocol-frozen-before-evaluation"></a>

Pirmajām 12 Latvijas konstrukciju skicēm pārskatīti avotā atļautie figūras novietojumi un formālie mērķi. Trīs skicēs izlabota kļūda, kas ļāva izvēlēties dalījuma punktu nepareizajā pusē. Tagad divi attālumi līdz malas galiem viennozīmīgi nosaka punkta vietu. Piemēram, vienādības AD = AB/3 un DB = 2AB/3 dod AD + DB = AB, tādēļ D ir starp A un B. Komanda `--check-inputs` visiem septiņiem šajās trīs skicēs atliktajiem punktiem no abiem dotajiem attālumiem pārbauda gan piederību taisnei, gan avotā noteikto dalījuma virzienu. Aprēķinā lieto precīzus daļskaitļus. Ceturtajā skicē kvadrāta ģenerators nejauši atspoguļoja figūru, bet leņķa konstrukcija turpināja griezt staru tajā pašā virzienā. Tagad kvadrātu zīmē no dotas malas ar noteiktu orientāciju, kas novieto punktu tā iekšienē. Pārējo skiču piezīmēs norādīts, kad jāpārbauda bisektrises zars, otrā krustpunkta izvēle, punktu dažādība vai figūras izliekums. Laukā `source_domain_review` ir pamatojums un konkrētās skices kontrolsumma. Labotajām skicēm saglabāts arī iepriekšējais pieraksts. Pirms pieņemšanas mērījumam vēl jāpārbauda konstrukcijas izveide un pieņēmumu kodējums dzinējā.

### Trīs ievades, kurām pieņēmumus var pārbaudīt ar roku

Šīs pārbaudes paredzētas ievades autoram, kad viņš salīdzina skici ar uzdevuma tekstu. Abiem meklēšanas režīmiem jādod vienādi avota nosacījumi. Zemāk atvasinātās sakarības nepievieno kā papildu mājienus risinātājam. Visas trīs ievades vēl gaida pārbaudi dzinējā.

**2017./18. gada novada posms, 11. klase, 3. uzdevums.** Trapeces malu garumiem jāizpildās $AB+CD=AD$. Ja ievades pārbaudītājam pieejami attālumu kvadrāti, apzīmē $x=AB^2$, $y=CD^2$ un $z=AD^2$. Nedeģenerētā trapecē avota nosacījums ir līdzvērtīgs **abām** prasībām $(z-x-y)^2=4xy$ un $z-x-y>0$. Pirmā iegūta, kāpinot kvadrātā sakarību $z-x-y=2\sqrt{xy}$, bet otrā nosaka zīmi. To var pārbaudīt ar trapeci $A=(0,0)$, $B=(5,0)$, $C=(2,3)$, $D=(0,3)$. Tās malu garumi ir 5, 2 un 3. Kvadrātu vienādība izpildās, lai gan avotā prasītā summa neizpildās. Skicei šī figūra jānoraida jau pēc sākuma nosacījumiem. Bisektrišu krustpunkta sakritība ar $BC$ viduspunktu paliek pierādāmais mērķis. [Uzdevuma teksts, 7. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/NOV_68_uzd.pdf#page=7)

**2015./16. gada skolas posms, 11. klase, 2. uzdevums.** Izliektā četrstūrī malu $AB$ un $CD$ vidusperpendikulu krustpunkts $X$ atrodas uz $AD$. No tā izriet $XA=XB$ un $XC=XD$. Punkts $X$ nevar sakrist ar $A$ vai $D$, jo tad sakristu arī divas četrstūra virsotnes. Tāpēc stars $AX$ sakrīt ar $AD$, bet $DX$ ar $DA$. Pēc kosinusu teorēmas trijstūrī $ABX$ ir $\cos\angle BAD=AB/(2AX)$, un trijstūrī $DCX$ ir $\cos\angle CDA=CD/(2DX)$. Kosinuss intervālā no 0 līdz 180 grādiem ir stingri dilstošs. Tātad pēc pārējo pieņēmumu pārbaudes abu **iekšējo** leņķu vienādību var pārbaudīt ar $AB\cdot DX=CD\cdot AX$. Tas dod neatkarīgu veidu, kā pamanīt skicē apgrieztu staru. Pārbaudē neizmanto diagonāļu garumus, jo to vienādība ir uzdevuma secinājums. [Uzdevuma teksts, 4. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/SOL/2010-2020/so1516_uzd.pdf#page=4)

**1993./94. gada atklātā olimpiāde, 12. klase, uzdevums 21.38.** Šaurleņķa trijstūrī vienāda garuma ir augstums no $A$, mediāna no $B$ un iekšējā bisektrise no $C$. Lai pamanītu sajauktas virsotnes vai ārējās bisektrises izvēli, apzīmē $a=BC$, $b=CA$, $c=AB$ un ar $S$ apzīmē trijstūra laukumu. No tiem pašiem trim dotajiem punktiem var aprēķināt katra nogriežņa paredzēto garuma kvadrātu.

| Nogrieznis | Garuma kvadrāts | Pamatojums |
|---|---|---|
| Augstums no $A$ līdz $BC$ | $4S^2/a^2$ | Trijstūra laukums ir puse no pamata un augstuma reizinājuma. |
| Mediāna no $B$ līdz $CA$ viduspunktam | $(2a^2+2c^2-b^2)/4$ | Mediānas garuma formula ar pretējo malu $b$. |
| Iekšējā bisektrise no $C$ līdz $AB$ | $ab(1-c^2/(a+b)^2)$ | Bisektrise sadala malu $c$ attiecībā $b:a$, skaitot no $A$ uz $B$. Ievietojot abus garumus Stjuarta teorēmā, iegūst šo izteiksmi. |

Vispirms pārbauda šaurleņķa nosacījumu un katra skicē uzkonstruētā nogriežņa galapunktu. Pēc tam salīdzina augstuma kvadrātu ar mediānas kvadrātu un mediānas kvadrātu ar bisektrises kvadrātu. Tikai viena sakritība atstātu daļu pieņēmuma neizteiktu. Malu vienādība paliek mērķī. [Uzdevuma teksts, 5. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/1990-2000/amo21uzd.doc)

## Pirms mērījuma noteiktā kārtība

1. **Sagatavošana.** Programmas pilnveidošanai izmanto līdzšinējo 65 ierakstu kopu, tajā zināmos 12 uzdevumus ar noderīgām konstrukcijām un atsevišķus izstrādes piemērus. Pirms jaunās pārbaudes fiksē skenera versiju, visu meklēšanas paņēmienu konfigurācijas, aparatūru, atkarības un pierādījumu pārbaudītāja versiju. Latvijas uzdevumus pārraksta pēc oriģinālā teksta, pārbauda mērķi un atļautos figūras novietojumus un saglabā pieņemto ievadu kontrolsummas. USAMO pierakstos pārbauda, vai tajos jau nav iekļauta risinājumu priekšā pasakoša konstrukcija. Izslēgtos un nepārtulkojamos uzdevumus ar pamatojumu atstāj sākotnējās izlases saucējā. Pēc rezultātu uzzināšanas uzdevumus neaizstāj.
2. **Vienāda ievade.** Abos variantos risinātājam dod sākotnējo konstrukciju, avotā noteiktos nosacījumus un mērķi. Meklēšanas pieprasījumā neiekļauj sacensību nosaukumu. Oficiālo risinājumu, ieteiktos palīgpunktus, agrākās izdrukas un vērtēšanas piezīmes glabā atsevišķi. Katru pāri izpilda secīgi vienā datorā ar sēklu 0, pilnu likumu kopu un ieslēgtu algebru. Katram variantam palaiž jaunu risinātāja procesu. Pāros pamīšus maina pirmo variantu.
3. **Laiks un palīgpunkti.** Kontroles variantā izmanto vienīgi dedukciju. Otrā variantā vienā meklēšanas līmenī izmēģina līdz četriem determinētiem priekšlikumiem. Vienā ceļā līdz risinājumam drīkst pievienot vienu punktu. Abos variantos meklēšanai atvēl 15 sekundes, rīku ielādei 15 sekundes, procesora darbam 25 sekundes. Visa procesu koka atmiņas augšējā robeža ir 1 024 MiB. Pēc tam simboliskam apliecinājumam ir atsevišķa sešu sekunžu robeža. Reģistrē kopējo gaidīšanas laiku ar pierādījuma pārbaudi, CPU laiku, atmiņu, faktiski pievienotos punktus, meklēšanas iznākumu un pārbaudītāja lēmumu.
4. **Ieskaitīts risinājums.** Jāspēj neatkarīgi atkārtot iesniegtā mērķa pierādījumu un tā soļus avotam atbilstošajos figūras novietojumos. Ja ar citu metodi apstiprināta vienīgi mērķa sakarība, to reģistrē atsevišķi. Katru atkārtojumu grupu skaita vienreiz. Katrā izlasē atsevišķi salīdzina iegūtos un zaudētos risinājumus ar kontroli, iekļaujot arī pārus, kuros abi mēģinājumi bija nesekmīgi. Pirms rezultātu interpretācijas publicē pāru ierakstus un saucējus.
5. **Izdevuma kritēriji.** Atņemot zaudējumus, salīdzinājumā ar kontroli jāiegūst vismaz divi jauni Latvijas un viens jauns USAMO risinājums. Katram par atrisinātu nosauktam uzdevumam vajag neatkarīgi pārbaudītu izvedumu. Katram iesniegtam pieprasījumam jāsaņem galīgs iznākums. Nedrīkst būt neapstrādātu servera kļūdu. Kopējā gaidīšanas laika 95. procentile katrā variantā drīkst būt līdz 45 sekundēm. To nosaka, sakārtojot laikus un izvēloties elementu ar kārtas numuru ⌈0,95 × n⌉. Laika izbeigšanās ir pabeigts nesekmīgs mēģinājums ar tā faktisko gaidīšanas laiku. Izslēgtie uzdevumi paliek izlases aptvēruma saucējā. Pirms izdevuma pārbauda jaunas ievades arī izvietotajā vietnē.

Šie sliekšņi noteikti skenera nākamās versijas izvērtēšanai. Rezultāts raksturos izmantotās metodes, izvēlētās nelielās izlases un to budžetu. Lai spriestu par uzdevumu grūtību skolēniem, vajadzīgi atsevišķi dati.


## Kā autoram analizēt savu izmēģinājumu

Komanda `python -m bench.scanner_holdout --export-drafts paraugs` sagatavo atsevišķu ievades datni un grupu karti katrai izlasei, kā arī kopīgo melnrakstu priekšskatījumam. Pēc avotu pārbaudes datnē `review-decisions.json` katrai sākotnēji atlasītajai grupai ieraksta lēmumu `include` vai `exclude` un pamatojumu. Komanda `python -m bench.scanner_holdout --export-reviewed paraugs/review-decisions.json pienemtas-ievades` pieņem tikai to melnraksta versiju, kuras kontrolsumma norādīta pie lēmuma. Plānā saglabā katras datnes kontrolsummu, visus lēmumus un sākotnējo saucēju. Mērījuma un analīzes komandās lieto vienas izlases pāri `latvian-inputs.txt` un `latvian-groups.json` vai `usamo-inputs.txt` un `usamo-groups.json`.

Vispirms pabeidz avotu un ievadu atbilstības pārbaudi. Katram ievades pierakstam ir viens mērķis. Krājuma tekstā nosaukumu un JGEX pierakstu raksta secīgās rindās. Ja vienam sacensību uzdevumam ir vairāki mērķi, pirms mērījuma saglabā grupu datni, piemēram, `{"uzdevums-A":["A-1","A-2"],"neparrakstits-B":[]}`. Tukšā grupa saglabā izslēgto uzdevumu saucējā. Izslēgšanas pamatojumu atstāj atlases reģistrā. Ja katrai ievadei atbilst viens uzdevums un visi ir iesniegti, grupu datni var izlaist.

No projekta saknes aktivizē darba vidi. Pirmā komanda pārbauda plānu. Otro palaid, kad esi gatavs abiem meklējumiem. Lokālais viena palīgpunkta režīms izmanto ieprogrammētos priekšlikumus. Atsevišķam salīdzinājumam ar paša apmācīta modeļa priekšlikumiem izmanto [apmācības instrukciju](../../docs/apmacibas-palaisana.md).

```sh
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m bench.scanner_solver pienemtas-ievades/latvian-inputs.txt --reviewed-plan pienemtas-ievades/reviewed-inputs.json --domain full --ar all --policy deduction one_point --plan
python -m bench.scanner_solver pienemtas-ievades/latvian-inputs.txt --reviewed-plan pienemtas-ievades/reviewed-inputs.json --domain full --ar all --policy deduction one_point --output merijums.json
python -m bench.scanner_comparison merijums.json --domain full --ar all --groups pienemtas-ievades/latvian-groups.json --check-figures
```

`--reviewed-plan` pārbauda reģistra, ievades un grupu kartes kontrolsummas un katra mērķa piederību apstiprinātajai grupai. Meklēšanai izvēlas pirmo no līdz 32 zīmējumiem, kas izpilda reģistrētos novietojuma nosacījumus. Mērķi pārbauda pēc atlases. Ja mērķis skaitliski neizpildās, mēģinājums beidzas pie izvēlētās figūras. Papildu punktus konstruē tajā pašā figūrā.

Pēdējā komanda tikai nolasa saglabāto datni. Tā parāda atsevišķi jauniegūtos un zaudētos pierādījumus. Grupai vajag neatkarīgi apstiprinātu mērķi un izdrukātus, pārbaudītus soļus katram grupas mērķim. Ja meklējums pievienoja punktu, vajadzīgs arī tā pastāvēšanas pamatojums. Mēģinājumam jāiekļaujas meklējuma robežās. Nepilnie pāri paliek redzami. Ar `--json` iegūst arī katra uzdevuma iznākumu. Jaunajos vietējos mērījumos glabā visu skenera izsaukuma ilgumu, ieskaitot soļu pārbaudi. Vecām datnēm bez šī laika procentile paliek nenoteikta. Vietnes gaidīšanas laiku mēra atsevišķi no pārlūka pieprasījuma līdz atbildei.

Ar `--check-figures` abiem režīmiem un visiem viena uzdevuma mērķiem jāsakrīt sākuma konstrukcijas tekstam, punktu vārdiem un saglabātajām koordinātām. Punkti drīkst būt sarakstīti citā secībā. Ja figūru nav iespējams salīdzināt, uzdevums paliek izlasē ar atsevišķu iznākumu un iemeslu. Izmantojot reģistra identifikatorus, programma abām izlasēm pārbauda arī avotā noteiktos novietojumus. Ar `--json` redzams, kuriem ierakstiem bija pieejama šī papildu pārbaude.

Lai izskatītu vienu saglabātu figūru vai viena uzdevuma rindas krājuma datnē, lieto `python -m bench.scanner_placements merijums.json 2005_p3`. Programma nolasa ievades kontrolsummu un skenera saglabātās koordinātas. Tā nosauc pārkāpto nosacījumu un atgriež izejas kodu 1, ja kāds novietojums neder vai pārbaudei trūkst datu. Veiksmīga pārbaude attiecas uz konkrēto zīmējumu. Matemātiskam pierādījumam joprojām vajadzīgs pamatojums visiem avotā atļautajiem gadījumiem. 2014. gada uzdevumā pirms salīdzinājuma jāizlemj arī tas, vai abiem meklējumiem drīkst dot centru, ar kuru izteikts rādiuss.

## 9. decembra novietojumu pārbaude

Ar iesaldētajiem pieciem USAMO pierakstiem katru figūru mēģināja uzzīmēt ar sēklām no 0 līdz 31. Pēc zīmēšanas pārbaudīja avota prasītos novietojumus un mērķa sakarību skaitliski. Dedukciju nepalaida. 2005. gada 3. uzdevumā tikai septiņi no 32 zīmējumiem ievēroja visus novietojumus. Visos septiņos izpildījās pārbaudāmais mērķis. Pārējos pieņēmumus un pārējo četru uzdevumu iznākumus var apskatīt pa sēklām. [Novietojumu reģistrs](dec09-placement-checks.json)

## 10. decembra ievadu priekšpārbaude

Pievienoja sesto skici, 2008. gada 2. uzdevumu. Tajā lietoti tikai avotā dotie punkti. Papildu pārbaude meklē šaurleņķa dažādmalu trijstūri, prasa, lai D un E atrastos uz stara AM, un pārbauda, ka F atrodas stingri ABC iekšienē. [Olimpiādes uzdevumu lapa](https://olimpicos.net/files/usamo/USAMO_2008_Q1-6.pdf#page=1) · [Ievades reģistrs](ievadu-parbaude.json)

Katrai sēklai no 0 līdz 31 programma izveidoja līdz 32 zīmējumiem, virzoties pa vienu nejaušo skaitļu virkni. Vispirms izvēlējās pirmo figūru, kas atbilda reģistrā norādītajiem novietojumiem, un tikai tad skaitliski pārbaudīja mērķi. Ja mērķis neizpildās, figūru nemaina. Atteikto mēģinājumu iemeslus, izvēlētās figūras kontrolsummu un skaitlisko rezultātu saglabāja pa sēklām. [Priekšpārbaudes dati](dec10-placement-preflight.json)

| Uzdevums | Atbilda pirmajā mēģinājumā | Atbilda līdz 32. mēģinājumam | Izvēlētais mēģinājums ar sēklu 0 | Lielākais izvēlētais mēģinājums |
|---|---:|---:|---:|---:|
| 1990. gada 5. | 29/32 | 32/32 | 1 | 2 |
| 2005. gada 3. | 7/32 | 32/32 | 1 | 17 |
| 2008. gada 2. | 28/32 | 32/32 | 1 | 2 |
| 2013. gada 1. | 14/32 | 32/32 | 2 | 5 |
| 2014. gada 5. | 16/32 | 32/32 | 1 | 6 |
| 2023. gada 1. | 30/32 | 32/32 | 1 | 2 |

Mērķis skaitliski izpildījās visos 192 izvēlētajos zīmējumos. Ar sēklu 0 atsevišķi pārbaudīja arī skenera lietoto standarta Newclid zīmētāju. Visām sešām skicēm tā koordinātas sakrita ar priekšpārbaudē izvēlētā zīmējuma koordinātām. Pirms pāru mērījuma vēl jāapstiprina ievades un jāizlemj jautājums par rādiusa izteikšanai izmantoto centru 2014. gada uzdevumā.

Trijstūra laukuma un apvilktās riņķa līnijas rādiusa formula 2014. gada uzdevumam dod ekvivalentu mērķi bez atsevišķa centra punkta. Pārbaudīja 32 zīmējumus ar iekšējās bisektrises staru un 32 ar taisni. Ja lietoja taisni, 13 zīmējumos otrais krustpunkts bija aiz bisektrises sākumpunkta. Atrasts arī avotā atļauts taisnleņķa trijstūris, kurā sakrīt vairāki nosaukti punkti. [Precīzā formula, piemēri un pirms vērtēšanas fiksējamās izvēles](dec10-usamo-2014-center.md)

```sh
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python -m bench.scanner_placement_preflight --seeds 32 --attempts 32 --output jauna-novietojumu-parbaude.json
```

### Latvijas skiču novietojumu pārbaude 10. decembrī

Pirmajām 12 skicēm piesaistīja avota prasības par punktu atrašanos uz nogriežņiem vai stariem, iekšējām bisektrisēm, četrstūru izliekumu un riņķa līniju iekšpusi vai ārpusi. Katru no 14 mērķiem pārbaudīja ar 16 sēklām un ne vairāk kā 32 zīmējuma mēģinājumiem vienā sēklā. No 224 gadījumiem 216 izturēja novietojuma un skaitlisko mērķa pārbaudi. Diviem viena 2024./25. gada novada uzdevuma mērķiem neizveidojās zīmējums ar vienu sēklu. 2000./01. gada novada 12. klases 2. uzdevumā ar sešām sēklām nederēja novietojums. [Pirmo 12 skiču pārbaudes](dec10-latvian-placement-preflight.json)

Riņķa līniju uzdevumam izmēģināja divas tās pašas figūras konstrukcijas secības. Zīmējuma atlasē vislabāk veicās, ja punktu D nosaka pirms M. Avota novietojumu šādi ieguva ar 15 no 16 sēklām salīdzinājumā ar 10 no 16 iepriekšējā pierakstā. Ar parasto skenera zīmētāju sēkla 0 visās trijās versijās vispirms deva avotam neatbilstošu figūru. [Visas konstrukcijas secības](dec10-latvian-branch-alternatives.json)

2015./16. gada skolas 11. klases 2. uzdevumam sagatavoja trīspadsmito Latvijas skici. Punktus B un C liek uz divām riņķa līnijām ap X. Stari AB un DC tādēļ vērsti uz nogriežņa AD iekšpusi. Izliektā figūrā abi punkti ir vienā AD pusē, tāpēc kodētais virzīto leņķu nosacījums izsaka tieši avotā doto iekšējo leņķu vienādību. Skice izgāja visas 16 avota novietojuma un skaitliskās mērķa pārbaudes. Ar sēklu 0 arī parastais zīmētājs ieguva avotam atbilstošu figūru. [Skice un pārbaudes](dec10-latvian-equal-interior-angles.json)

Pēc abu skiču izmaiņām pārbaudīja visus 15 mērķus ar 32 sēklām. No 480 gadījumiem 475 izturēja novietojuma un mērķa skaitlisko pārbaudi. Ar sēklu 12 abiem viena uzdevuma mērķiem neizveidojās figūra. Riņķa līniju uzdevumam ar trim sēklām nederēja novietojums, bet ar mērījumam paredzēto sēklu 0 atbilstošo figūru ieguva 26. mēģinājumā. Dedukcija šajā pārbaudē netika izmantota. [Visi 480 gadījumi](dec10-latvian-updated-preflight.json)

2006./07. gada valsts posma 12. klases 4. uzdevumā precizēta triju līdzīgo trijstūru virsotņu atbilstība un pārbaudīti atsevišķi figūras gadījumi. Divas avotā atļautas sakritības prasa izvēlēties, kā viena uzdevuma pierādījumu vērtēt visos tā gadījumos. [Līdzības pieraksts un pārbaudes](dec10-latvian-triangle-similarity.md)
