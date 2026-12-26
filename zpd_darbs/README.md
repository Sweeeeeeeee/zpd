# ZPD materiāli

Darbs **Vieglu ģeometrijas risinājumu skeneris** ir pieejams latviešu un angļu valodā. Abos valodas izdevumos izmantoti tie paši mērījumi, piemēri un secinājumu pamatojums. Pirms iesniegšanas autors pārskata interpretāciju un precizē tituldatus ar darba vadītāju.

| Materiāls | Latviski | Angliski |
| --- | --- | --- |
| ZPD | [PDF](darbs/zpd-review.pdf) · [LaTeX](darbs/zpd.tex) | [PDF](darbs/zpd-school-en.pdf) · [LaTeX](darbs/zpd-school-en.tex) |
| Aizstāvēšana | [PPTX ar piezīmēm](prezentacija/zpd-aizstavesana-lv.pptx) · [PDF](prezentacija/zpd-aizstavesana-lv.pdf) | [PPTX ar piezīmēm](prezentacija/zpd-aizstavesana-en.pptx) · [PDF](prezentacija/zpd-aizstavesana-en.pdf) |
| Plakāts A0 | [Drukas PDF](plakats/zpd-plakats-lv.pdf) · [SVG](plakats/zpd-plakats-lv.svg) | [Drukas PDF](plakats/zpd-plakats-en.pdf) · [SVG](plakats/zpd-plakats-en.svg) |

- [VIAA nodošanas pārbaude](atskaites/nodosanas-parbaude.md) un [vērtējums pret rubriku](atskaites/pasvertejums.md)
- [Pārskats autoram](atskaites/parskats-autoram.md) un [tehniskais pārskats](atskaites/tehniskais-parskats.md)
- [Aizstāvēšanas jautājumi un pamatojumi](atskaites/aizstavesanas-jautajumi.md)
- [Konferences un nosacījumi tā paša darba iesniegšanai](atskaites/konferences.md)
- [Lasīšanas ceļvedis](literatura/lasitajs.pdf) · [Literatūra līdz 100 lappusēm](literatura/) un [pierādījumu karte](atskaites/petijuma-pieradijumu-karte.md)

<details>
<summary>Izstrādes arhīvs</summary>

[Garākais pētījuma raksts latviski](arhivs/zpd-lv.pdf) un [angliski](arhivs/zpd-en.pdf) dokumentē plašākos decembra eksperimentus. [Sākotnējais ZPD PDF](arhivs/zpd.pdf), [melnraksts](arhivs/melnraksti/darbs.pdf), [priekšaizstāvēšanas materiāli](arhivs/prieksaizstavesana.md) un [agrākais plakāts](arhivs/plakats.pdf) paliek pieejami vēsturiskām atsaucēm. [Mērījumu dati](../results/difficulty/dec19/)

</details>

## Aizstāvēšana

[Skatīt slaidus pārlūkā](../docs/results/prezentacija/index.html) · [Priekšaizstāvēšanas demonstrācija](../docs/results/prezentacija/demo.html)

Aktuālajā prezentācijā ir astoņi slaidi. Runas laika plāns ir 6 minūtes un 15 sekundes. Stenda sarunai paredzēts [četru minūšu plāns](atskaites/parskats-autoram.md#četru-minūšu-stenda-saruna). Izmēģini abas runas savā tempā.

## Paraugi un vadlīnijas

Pievienotais [Cēsu Valsts ģimnāzijas ZPD](vadlinijas/ZPD.PDF) par rekursīviem modeļiem ir izklāsta paraugs. Arī skenera darbā nošķirts jautājums, metode, rezultāts un tā interpretācija. Titullapa veidota pēc VIAA vadlīniju 3. pielikuma. Nodaļu hierarhijai un tabulu un attēlu noformējumam izmantots arī [RTU IZV darba paraugs](vadlinijas/example_rtu_izv.pdf). PowerPoint materiālu noformējumam projektā saglabāta Rolanda Voino skolas veidne. [Oriģinālās prezentāciju veidnes un autora norāde](<vadlinijas/IZV stila prezentācijas/IZV stila prezentācijas>)

Latvijas ZPD iesniegumam paredzētas latviešu redakcijas. Rakstā norādīts, kur izmantoti MI rīki. Iesniegšanai paredzēto rezultātu interpretāciju un secinājumus formulē pats autors. Aiz titullapas vienā lappusē ir anotācija latviešu valodā un tās tulkojums angliski. Titullapa, anotācijas, satura rādītājs, ievads, metodes, rezultāti, secinājumi un avotu saraksts seko VIAA prasībām. [VIAA vadlīnijas, 2.–4. nodaļa](vadlinijas/vadlinijas_zpd_2026_2027.pdf)

<a id="build"></a>

## Failu atjaunošana

No repozitorija saknes ar aktivizētu projekta Python vidi var izpildīt atsevišķus mērķus. Darbam vajag Matplotlib, LuaLaTeX, latviešu valodas TeX pakotnes un `latexmk`. Plakāta PDF veido rīks `rsvg-convert`.

```sh
make -C zpd_darbs paper-review paper-school-english
make -C zpd_darbs check-school-papers
make -C zpd_darbs check-defense
```

Pārbaudes mērķi nolasa saliktos failus ar Poppler un Python. Tie pārbauda A4 formātu, darba apjomu, abas anotācijas otrajā lapā, iegultos titullapas un anotāciju fontus, PowerPoint piezīmes, rediģējamos diagrammas datus un A0 plakātus.

Lai atjaunotu aizstāvēšanas failus, izmanto [slaidu ģeneratoru](scripts/build_defense.mjs) ar Node.js, Artifact Tool un JSZip un [plakātu ģeneratoru](scripts/build_poster.py) ar Python un librsvg. Slaidu ģeneratoram norādi izvades mapi, kā arī `ZPD_NODE_MODULES` un `ZPD_PRESENTATION_SKILL` instalācijas mapes. Komanda `make presentation` ar Impress pārveido abas PPTX datnes uz PDF un ar Poppler un Pillow atjauno pārlūka slaidus. Komanda `make check` pārbauda gan aktuālos, gan arhīva materiālus.

Ar `make -C zpd_darbs figures` atjauno apmācības līknes, IMO dalībnieku punktu diagrammu un darbā izmantotos skaitļus no saglabātajiem mērījumiem. Ja mainās paši mērījumi, vispirms atjauno attiecīgo eksperimenta kopsavilkumu. `python -m bench.publish` repozitorija saknē pārrēķina vietējo CPU rezultātu kopsavilkumu un skenera lapu. [Apmācības datu izcelsme](../docs/apmaciba.md) · [Rezultātu atkārtošana](../docs/README.md)

Rakstiskā darba pamatteksts salikts ar Times New Roman. Saliekot lasīšanas eksemplāru bez šī fonta, veidne izmanto TeX Gyre Termes vai Liberation Serif. Iesniegšanai vadlīnijās prasīts Times New Roman. Privātam eksemplāram ar skolas tituldatiem paredzēts `make submission` mapē `zpd_darbs/`. Tam vajag lokālo `preliminary/tituldati.local.tex`, četrus licencētus Times New Roman fonta variantus un Poppler. Tituldatu laukus var skatīt [paraugā](preliminary/tituldati.example.tex). Privātais PDF top mapē `preliminary/submission-build/`.

Abos aktuālajos lasīšanas PDF ir 16 pamatlappuses un viena pielikuma lappuse. Titullapā un anotācijās iegults Times New Roman fonts. [Noformējuma pārbaude](atskaites/nodosanas-parbaude.md)

### Bezsaistes komplekts

Lai nodotu pārskatīšanai visu komplektu, izmanto apstiprinātu Git redakciju ar saglabātiem PDF, slaidiem un plakātiem. Vajadzīgs Node.js 24 ar `marked` 17.0.5 un `jszip` 3.10.1. Ja pakotnes glabājas citā mapē, norādi tās ceļu mainīgajā `ZPD_NODE_MODULES`. Skripts sagatavo tikai atlasītās, Git reģistrētās datnes. Iesnieguma privātā titullapa, žurnāli un modeļu svari paliek ārpus arhīva.

```sh
node zpd_darbs/scripts/build_offline.mjs ../ZPD-jauns
python3 ../ZPD-jauns/results/difficulty/dec25/check-pairs.py --overnight
```

Izvēlies jaunu izvades nosaukumu. Atver `../ZPD-jauns/index.html` vai izpako `../ZPD-jauns.zip` un atver `ZPD/index.html`. Skenera krājums un slaidi darbojas bezsaistē. Jauna uzdevuma risināšanai vajadzīga [vietējā risinātāja vide](../docs/README.md).

<details>
<summary>Rakstiskā darba salikšana datorā ar Docker bez vietējā TeX</summary>

Komandas izpilda no repozitorija saknes, izmantojot tajā glabātās diagrammas un tabulas. [Konteinera apraksts](Dockerfile) nodrošina LuaLaTeX, latviešu valodu un aizstājējfontus.

```sh
docker build -t zpd-tex zpd_darbs
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD/zpd_darbs:/paper" -v "$PWD/docs/results:/docs/results:ro" -w /paper/darbs zpd-tex sh -ec \
  'latexmk -lualatex -outdir=/tmp/buve -interaction=nonstopmode -halt-on-error zpd.tex zpd-school-en.tex
   cp /tmp/buve/zpd.pdf zpd-review.pdf
   cp /tmp/buve/zpd-school-en.pdf zpd-school-en.pdf'
```

Melnrakstam darba mape ir `/paper/arhivs/melnraksti`, avots ir `darbs.tex`, rezultāts ir `darbs.pdf`. Aizsargāto iesnieguma eksemplāru veido ar iepriekš aprakstīto `submission` mērķi vidē, kur ir pieejami privātie tituldati un licencētie fonti.

</details>
