# ZPD pārskats autoram

Izstrādātais skeneris palīdz atrast olimpiāžu uzdevumus pēc iespējamiem risināšanas paņēmieniem. Tā praktiskais rezultāts ir uzdevumu atlase un konkrēti apskatāmi risinājuma ceļi. Pētījumā pārbaudīts, kā meklēšanas nosacījumi, palīgkonstrukcijas un pierādījumu pārbaudītājs ietekmē atradumus. [Skeneris](https://zpd.aniwe.me/#atlase) · [Darbs latviski](../darbs/zpd-review.pdf) · [Tas pats darbs angliski](../darbs/zpd-school-en.pdf)

## Ko parādīt vispirms

2022. gada Latvijas atklātās olimpiādes sešstūra piemērā abu prasīto malu vienādību var pierādīt ar vektoriem. Skeneris atrada un pārbaudīja citu ceļu no dotajiem punktiem. Salīdzinot abus ceļus, vari parādīt, ko tieši dara programma un kāpēc vienam uzdevumam var būt vairāki risinājumi. [Oficiālais uzdevums](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2020-2030/_2022_AMO_uzdevumi.pdf#page=5) · [Saglabātie pierādījumi](../../results/difficulty/dec17-evening/convex-hexagon-demo.json)

## Ko var pamatot ar skaitļiem

- Riņķa līniju hipotēzei atlasīja 32 ierakstus. Abas likumu kopas deva piecas atbilstošas izdrukas. Specializētā kopa deva vēl divas. Nevienu pilnu virkni neatkarīgi neapstiprināja. Skolotājam šīs izdrukas var noderēt kā ideja, kuru pārbaudīt ar roku. [Pāru salīdzinājums](../../results/difficulty/dec09-low-resource/)

- Pārskatītajā Latvijas un USAMO salīdzinājumā skeneris pieņēma 16 no 20 Latvijas uzdevumu kopumiem un 8 no 10 ASV kopumiem. No viena sākuma zīmējuma un ar vienādu 15 sekunžu budžetu abi režīmi pierādīja tos pašus trīs Latvijas uzdevumu kopumus. ASV uzdevumu kopumus nepierādīja neviens režīms. Pierādījumos pietika ar dotajiem punktiem. [Latvijas dati](../../results/difficulty/dec19/latvian-policy-final-summary.json) · [USAMO dati](../../results/difficulty/dec19/usamo-policy-final-summary.json)
- Visi 63 kontrolpunkti palaida garām 49 no 1479 viena punkta paraugiem, 78 no 389 divu punktu paraugiem un 54 no 115 paraugiem ar vismaz trim punktiem. Tas dod 3,3%, 20,1% un 47,0%. Izmērīts, vai starp četriem priekšlikumiem ir zināms etalons. Cita derīga konstrukcija var palīdzēt pierādīt uzdevumu. [Mērījumi](../../results/difficulty/dec17/windows-batch.json)
- Ilgākā Small apmācībā vairāku punktu paraugu sakritība pieauga par 8,36 procentpunktiem 32 pāros un par 8,05 procentpunktiem vēl 162 pāros ar jaunām sēklām. No 6574 neto ieguvumiem jaunajā pārbaudē 5425 radās 165 paraugos, kurus atkārtoja vismaz seši no 16 atsevišķajiem Medium kontrolpunktiem. Tajos 186 paraugos, kurus neatkārtoja neviens no šiem kontrolpunktiem, izmaiņa bija −0,08 procentpunkti un intervāls ietvēra nulli. [Apmācības rezultāti](../../results/difficulty/dec25/later-paired-results.md)
- Skenera meklēšana 30 sekunžu budžetā apstiprināja tos pašus uzdevumus kā 15 sekundēs. [Skenera laika pārbaude](../../results/difficulty/dec23/scanner-budget-analysis.md)
- Grūtībai dalībniekam izmanto vērtējuma datus. Vienā 2008. gada piemēru pārī pilni punkti bija 321 un 12 no tiem pašiem 535 dalībniekiem. Ierobežota skenera meklēšana šādu atšķirību nespēja noteikt. Uzdevuma vieta atbilda punktu secībai visos 18 aprakstītajos pāros. Tā kā pāri aptver atlasītus uzdevumus un daži dala uzdevumus, secinājumu attiecina uz šo izlasi. [IMO 2008. gada dati](https://www.imo-official.org/results/individual/year/2008/) · [Darba 3.5. apakšnodaļa](../darbs/zpd-review.pdf)

- Soļu atgūšana ar tiem pašiem dotajiem punktiem palielināja pārbaudīto Latvijas kopumu skaitu no trim līdz pieciem. Ārējā JGEXDiv pārbaudē ar 83 pierakstiem ieguvums bija viens pieraksts. Pārliecinies, ka vari izskaidrot, kāpēc jauna izdruka vēl var palikt bez apstiprinājuma. [Latvijas un USAMO pārbaude](../../results/difficulty/dec23/scanner-budget-analysis.md) · [JGEXDiv salīdzinājums](../../results/difficulty/dec25/)

## Ko parādīja atkārtojums naktī?

Vēl 35 Small apmācības pāros ar citām sēklām ilgākā apmācība palielināja sakritību par 8,77 procentpunktiem. Visi 35 pāri uzrādīja pieaugumu 504 vairāku punktu paraugos. Sarežģītāko 186 paraugu grupā bija 44 jaunas un 51 zaudēta sakritība. Arī 12 jaunajos Medium SwiGLU pāros šai grupai rezultāts palika neskaidrs. Abos gadījumos starpības intervāls ietvēra nulli. Šis papildmērījums atkārto pārbaudi ar jaunām sēklām uz tām pašām figūrām. [Nakts mērījums](../../results/difficulty/dec26/README.md)

Kad 162 un 35 pāru iznākumus apvieno, var jautāt, cik dažādus paraugus kaut reizi atrada. No 186 grūtākās grupas paraugiem īsākā apmācība atrada 35, ilgākā 51. Abos režīmos kopā neatrada 129. Tātad viena modeļa vidējais rezultāts un visu modeļu kopā atrasto paraugu skaits atbild uz atšķirīgiem jautājumiem. [Aprēķins no 197 pāriem](../../results/difficulty/dec26/README.md#how-much-does-another-checkpoint-add)

Pēdējā pārbaudē ar 27 jaunām Small sēklām sakritība 504 vairāku punktu paraugos pieauga visos pāros. Vidējais pieaugums bija 8,16 procentpunkti. Sarežģītāko 186 paraugu grupā starpības intervāls atkal ietvēra nulli. [Pēdējā pārbaude](../../results/difficulty/dec26/README.md#final-follow-up-on-63-additional-pairs)

## Ko parāda sacensību punktu prognoze?

Ja zināma dalībnieku grupa pēc otras dienas punktiem, tās vidējo vērtējumu var prognozēt precīzāk. Visos 42 uzdevumos, izmantojot uzdevuma vietu un grupu, kļūda saruka no 1,21 līdz 0,51 punktam. Deviņos uzdevumos par fiksētām plaknes figūrām tā saruka no 1,31 līdz 0,54. Abos gadījumos konkrētā gada prognozei izmantoja pārējo sešu gadu datus visās tēmās. [Uzdevumu atlase un aprēķini](../../results/difficulty/dec25/imo-geometry.md)

## Ko mainīja pārbaudītāja atjauninājums?

No 492 sākotnējiem mēģinājumiem saglabāja 77 soļu virknes. Kad tās pārbaudīja ar jaunāku pārbaudītāju, tas apstiprināja 12 virknes. Tās atkārtoja četrus dažādus mērķus divos uzdevumos. Viens ir sešstūra piemērs, otrs ir 1988. gada uzdevums par viduspunktiem. Neviens neietilpa 32 riņķa līniju uzdevumu izlasē. [Atkārtotā pārbaude](../../results/difficulty/dec25/archive-replay.md)

## Pārbaudi vienu rezultātu pats

Šīs pārbaudes var veikt arī bezsaistē. Pieraksti datumu, datnes nosaukumu, ko pārbaudīji un ko secināji. Salīdzini savu rezultātu ar pētījumā rakstīto. Ja atšķiras, pirms iesniegšanas noskaidro iemeslu.

1. **Pierādījums.** Izvēlies [sešstūra uzdevumu](../../problems/latvia/all/open/2021-22_47/grade09/p3.md). Vispirms pamato abas vienādības ar vektoriem. Tad pārbaudi [skenera soļus](../../results/difficulty/dec17-evening/convex-hexagon-demo.json). Norādi, kurā brīdī izmanto vienādību AB = DE un kāpēc pietiek ar diviem neparalēliem virzieniem.
2. **Apmācība.** Atver [pāru rezultātus](../../results/difficulty/dec25/later-paired-results.md). Vairāku punktu paraugiem atņem 4858 zaudētās sakritības no 11 432 iegūtajām. Dali ar 162 × 504 un reizini ar 100. Pārbaudi, kāpēc iznākums ir 8,05 procentpunkti. Atkārto aprēķinu 186 paraugu grupai un paskaidro, kā mainījās secinājums.
3. **Dalībnieku punkti.** Izvēlies vienu gadu [ģeometrijas uzdevumu pārbaudē](../../results/difficulty/dec25/imo-geometry.md). No [punktu summām un grupu lielumiem](../../results/difficulty/dec17-evening/imo-other-day-correlation.json) aprēķini vienas grupas vidējo. Paskaidro, cik punktu ieguva grupa un kāpēc prognozē atstāja ārpus aprēķina visu šo gadu.

Ja datorā jau ir Python 3, atver termināli izpakotajā `ZPD` mapē. Pirmā komanda pārskaita 518 pāru iznākumus trīs mērījumu kopās. Otrā no grupu summām atkārto ģeometrijas prognozes pārbaudi un saglabā rezultātu jaunā failā. Izvēlies brīvu faila nosaukumu. Windows vidē `python3` vietā var lietot `py -3`.

```sh
python3 results/difficulty/dec25/check-pairs.py --all
python3 -m bench.imo_geometry_transfer results/difficulty/dec17-evening/imo-other-day-correlation.json mana-parbaude.json
```

Salīdzini savu failu ar [saglabāto aprēķinu](../../results/difficulty/dec25/imo-geometry.json). Izskaidro, ko nozīmē `contestant_weighted_mae` un kāpēc nevajag šo skaitli interpretēt kā kļūdu viena skolēna vērtējuma prognozē.

## Aizstāvēšanas mēģinājums

Izmanto [12 lappušu lasīšanas ceļvedi](../literatura/lasitajs.pdf) un [astoņus slaidus ar piezīmēm](../prezentacija/zpd-aizstavesana-lv.pptx). Ja nav pieejams PowerPoint, [atver slaidus pārlūkā](../../docs/results/prezentacija/index.html).

1. Izstāsti, kāpēc skolotājam noder meklēt uzdevumus pēc paņēmieniem, kurus uzdevuma teksts pats neatklāj.
2. Uzzīmē pārbaudīto sešstūri no atmiņas, noformulē pieņēmumus un pamato abas prasītās vienādības.
3. Parādi vienu mērījumu no avota faila līdz tabulai vai grafikam. Paskaidro saucēju un kāpēc skaita arī meklēšanas neveiksmes.
4. Izskaidro, kad izdruka kļūst par pārbaudītu pierādījumu, un kas notiek, ja laiks beidzas.
5. Savā formulējumā apraksti paša ieguldījumu, MI lietojumu, rezultātu robežas un secinājumus. Atzīmē, kuras pārbaudes veici vai atkārtoji klātienē. [VIAA vadlīnijas](../vadlinijas/vadlinijas_zpd_2026_2027.pdf)

Skolas un reģiona runas mēģinājumam paredzēti līdz septiņām minūtēm. Valsts posmā vajadzīga īsāka stenda saruna un atbildes uz jautājumiem. Par laiku un formātu lemj posma organizators. [Nodošanas pārbaude](nodosanas-parbaude.md)

## Četru minūšu stenda saruna

| Laiks | Ko parādīt |
| --- | --- |
| 0:00–0:35 | Izvēlies piemēru skolotājam, kas vēlas izmantot vienu zināmu tēmu. Parādi, kāpēc ar uzdevuma nosaukumu vien nepietiek. |
| 0:35–1:20 | Izseko sešstūra malu vektoriem un ar pirkstu norādi abus paralelograma nogriežņus. Paskaidro, kurš ceļš ir programmas izdruka. |
| 1:20–2:10 | Salīdzini septiņas un piecas izdrukas. Parādi, ko nozīmē 3/20 un atsevišķajā pārbaudē 5/20. |
| 2:10–2:55 | Izskaidro 49/1479 un 54/115. Nosauc iemeslu, kāpēc parauga neatrašana vēl nenozīmē, ka uzdevums nav atrisināms. |
| 2:55–3:35 | Paskaidro kopīgo dalībnieku grupu un 18 pāru rezultātu. Parādi, kad skeneris atturas. |
| 3:35–4:00 | Nosauc savu konkrēto ieguldījumu un vienu paša pārbaudītu secinājumu. Atstāj vietu jautājumiem. |
