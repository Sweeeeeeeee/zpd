# Aizstāvēšana ar skenera demonstrāciju

[Priekšaizstāvēšana pārlūkā](../../docs/results/prezentacija/demo.html) · [Rediģējamie slaidi](prezentacija.pptx) · [Slaidu PDF](prezentacija.pdf) · [Nākamā posma melnraksts](../melnraksti/prezentacija.pptx)

Pārlūka prezentācijā ar bulttaustiņiem pāršķir sešus slaidus. Trešajā slaidā atveras pats skeneris. Poga **Ekrānattēls** ieslēdz statisko skatu ar tēmu nosaukumiem. Slaidu bultas zem skenera paliek pieejamas arī pēc atlases maiņas. Ceturtajā var izcelt dažādu paņēmienu vietas saglabātā risinājuma soļu secībā. Bez interneta var lietot lokālo prezentāciju kopā ar tai blakus esošo skenera lapu vai parādīt ekrānattēlus PowerPoint failā.

**Mēģinājums publiskajā vietnē ilga 4 minūtes un 18 sekundes.** Uz klēpjdatora izmēra ekrāna latviešu sintētiskā balss nolasīja rediģējamo slaidu 417 vārdu runas paraugu (eSpeak NG, ātruma iestatījums 145). Trešajā slaidā pārslēdza algebru, atvēra izvēlēto uzdevumu un parādīja tajā lietotos paņēmienus. Ceturtajā slaidā izcēla pamata leņķu un algebras soļus. Zemāk pie slaidiem dots šā mēģinājuma laiks. Atsevišķā tempa pārbaudē ar iestatījumiem 135 un 155 un ieplānotajām pauzēm kopējais ilgums bija no 4:06 līdz 4:40. Autora paša runas temps jāpārbauda mēģinājumā.

Teksta redakcijā un maketēšanā izmantots OpenAI Codex (05.12.2026.). Runā paskaidrots projekta ietvaros paveiktais. Autors personīgā ieguldījuma aprakstu precizē saviem vārdiem.

## 1. Vieglu ģeometrijas risinājumu skeneris (0:00–0:37)

_Sāc ar skenera mērķi. Titullapā parādās RTU IZV veidnes fotogrāfija._

Šis ir skeneris, ar kuru var pārmeklēt olimpiāžu uzdevumu krājumu pēc tā, kā uzdevumus var risināt. Darba mērķis bija atrast izvēlētai ģeometrijas tēmai piemērotus risinājumus un parādīt, kā tie iegūti. Uzdevuma tekstā var būt minēta riņķa līnija, lai gan atrastais ceļš balstās uz trijstūru līdzību. Tāpēc ar atslēgvārdu uzdevuma nosaukumā vien nepietiek. Ja skolotājs gatavo stundu, viņš var apskatīt paņēmienus, ar kuriem programma tikusi līdz atbildei.

[Projekta sākotnējais mērķis](../../docs/apraksts.md) · [RTU IZV zilās veidnes un fotogrāfijas autorība](../vadlinijas/IZV%20stila%20prezent%C4%81cijas/IZV%20stila%20prezent%C4%81cijas/Credit.txt)

## 2. Kas projektā izveidots? (0:37–1:15)

_Norādi uz vietnes skatu, nosaucot katras darba daļas rezultātu._

Projektā vispirms vajadzēja vienoties, ko saukt par vieglu risinājumu. Ja ar izvēlētajām teorēmām skeneris atrod soļus jau sākuma figūrā, tam piešķir pirmo līmeni. Ja palīdz viena jauna punkta ieviešana, ceļš var iegūt otro līmeni. Ja soļus neizdodas iegūt, līmenis paliek nenoteikts. Praktiskajā daļā tapa skeneris un modelis, kas ierosina palīgpunktus. Vietnē var apskatīt arī to, kā viena ceļa gaitā mainās figūra un kuri paņēmieni tiek lietoti atkārtoti.

[Skalas noteikšanas metode](../../bench/latvia/scanner_records.py) · [Darba vietne](../../docs/results/index.html#atlase)

## 3. Uzdevumu atlase pēc tēmas (1:15–2:05)

_Trešajā slaidā parādi izvēlēto tēmu un atlasīto ierakstu. Lai pāršķirtu slaidu pēc darbošanās skenerī, spied apakšējo bultu. Rezerves slaidos parādi ekrānattēlu._

Atveru skenera atlasi. Izvēlos leņķu metodi riņķa līnijā. Skeneris pārskata krājumā jau saglabātos risinājumus un atlasa tos, kuru izdrukātajos soļos pietiek ar izvēlētajiem likumiem un atļauto algebru. Piemēram, var atļaut leņķu algebru un izslēgt garumu attiecību algebru. Citā stundā varētu atlasīt trijstūra viduslīniju vai līdzību pēc leņķiem. Varu arī meklēt plašāk un atrast risinājumus, kuros izvēlētā teorēma izmantota līdzās citiem paņēmieniem.

[Teorēmu kopas un algebras režīmi](../../docs/domains.md) · [Uzdevumu kolekcijas avoti](../../results/latvia-domains/completed/)

## 4. Kas atkārtojas risinājumā? (2:05–2:42)

_Klikšķini «Vienādi pamata leņķi», tad «Leņķu algebra». Rezerves slaidā norādi uz krāsainajiem posmiem._

No atlases atveru vienu saglabātu risinājumu. Kā es saprotu, vai tas noderēs stundai? Katrs taisnstūris šeit atbilst vienam tā solim. Vispirms izceļu vietas, kur izmantota rādiusu vienādība. Pārslēdzot uz vienādajiem pamata leņķiem, redzams, ka šie paņēmieni pamīšus atkārtojas. Tālāk leņķu sakarības savieno ar algebru. Tas dod vairāk informācijas nekā soļu skaits vien. Daudzi soļi var būt vienas jau pazīstamas idejas atkārtojums.

[Rādiusu uzdevuma sākotnējā izdruka](../../results/latvia-domains/completed/circles-combined.jsonl) · [Atkārtotie meklējumi no sākotnējās ievades](../../results/scanner-live/paligpunktu-atkartojums.json)

## 5. Ko dara palīgpunktu modelis? (2:42–3:26)

_Vispirms parādi modeļa priekšlikumu, tad risinātāja lomu. Pusstundas mērījums attiecas vienīgi uz mini apmācības atkārtojumu._

Kā toreiz izdevās atrast šo ceļu? No AlphaGeometry aizgūta doma sadalīt darbu starp divām programmām. Projektā apmācītais transformeris lasa figūras un mērķa pierakstu un pa vienam paredz ieteiktās konstrukcijas simbolus. Šajā ierakstā tas ieteica atzīmēt hordas viduspunktu. Pēc tam ģeometrijas risinātājs Newclid ar atļautajām teorēmām meklēja tālāk. To varēja izmēģināt arī bez grafiskā procesora. Mazākā modeļa apmācības atkārtojums ar diviem procesora pavedieniem ilga apmēram pusstundu. Savukārt jau saglabāto ceļu atlasei pietiek ar pārlūku.

[AlphaGeometry princips. Trinh u. c. (2024)](https://doi.org/10.1038/s41586-023-06747-5) · [Projekta modeļi un apmācība](../../docs/apmaciba.md) · [Mazākā modeļa atkārtojuma apstākļi](../../docs/training_setup.md)

## 6. Cik bieži skeneris atrada ceļu? (3:26–4:18)

_Nosauc rezultātu un tā robežu. Atstāj atvērtu pēdējo slaidu._

Cik veiksmīgs bija skeneris? Latvijas olimpiāžu izlasē ar pilno teorēmu kopu un ieslēgtu algebru skeneris ieguva risinājuma soļus aptuveni trīsdesmit procentos vērtēto ierakstu. Šos ceļus jau var atvērt un meklēt pēc paņēmiena. Arhīvā redzami arī neveiksmīgie mēģinājumi. Tā var novērtēt, kādu krājuma daļu skeneris spēja aptvert, un pārbaudīt atrasto soļu pamatojumu. Pasniedzējs var pārskatīt konkrētos soļus un izlemt, kuri der viņa stundai. Atsevišķi pārbaudījām, vai skenera līmeņi ļauj paredzēt, kurš uzdevums būs vieglāks skolēniem. Izmantotajos pāros abi līmeņi nebija pārstāvēti, tāpēc šo sakarību vēl nevarēja novērtēt. Paldies par uzmanību!

[64 ierakstu skenera iznākumi](../../docs/rezultati.md) · [Grūtības salīdzinājums ar dalībnieku punktiem](../../results/local-cpu/imo/score-comparison.md)

## Pie plakāta

Parādi pašu skeneri plakāta vidū. Vispirms izskaidro, kā skolotājs izvēlas tēmu. Pēc tam parādi, kā risinājuma skatā var pamanīt viena paņēmiena atkārtošanos un atrast palīgpunkta izcelsmi. Noslēdz ar 30 % rezultāta saucēju un to, kurām izdrukām vēl vajadzīga soļu pārbaude. QR kods atver skenera vietni. Stenda ziņojuma maksimālais ilgums ir četras minūtes. [A0 plakāts](../plakats/plakats.pdf) · [VIAA vadlīnijas](../vadlinijas/vadlinijas_zpd_2026_2027.pdf#page=18)

Ja pie plakāta jautā par aparatūru, var nošķirt divus mērījumus. Mazākā modeļa apmācība ar diviem procesora pavedieniem ilga ap pusstundu. Divās jaunās publiskās vietnes ievadēs simboliskā meklēšana izmantoja ap 99 MiB atmiņas. Kopā ar tīklu un neatkarīgo matemātisko pārbaudi atbilde pienāca aptuveni divās līdz četrās sekundēs. Sarežģītākiem uzdevumiem vietne parāda arī meklēšanas robežas sasniegšanu. [Vietnes mērījumu reģistrs](../../results/scanner-live/vietnes-parbaude.json)

Nākamā posma slaidu un plakāta melnrakstos vieta atstāta iepriekš reģistrētajam kontroles salīdzinājumam. Secinājumus tur ieraksta pēc mērījuma. [Pārbaudes plāns](../../results/scanner-evaluation/README.md)

RTU IZV zilās prezentācijas veidnes autors ir Rolands Voino. Fona fotogrāfijas avots ir RTU. Skenera ekrānattēli uzņemti no projekta paša vietnes. [Veidnes autorība](<../vadlinijas/IZV stila prezentācijas/IZV stila prezentācijas/Credit.txt>)
