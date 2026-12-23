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
- [Literatūra](literatura/) un [pierādījumu karte](atskaites/petijuma-pieradijumu-karte.md)

<details>
<summary>Izstrādes arhīvs</summary>

[Garākais pētījuma raksts latviski](darbs/zpd-lv.pdf) un [angliski](darbs/zpd-en.pdf) dokumentē plašākos decembra eksperimentus. [Sākotnējais ZPD PDF](darbs/zpd.pdf), [melnraksts](melnraksti/darbs.pdf), [priekšaizstāvēšanas materiāli](prezentacija/README.md) un [agrākais plakāts](plakats/plakats.pdf) paliek pieejami vēsturiskām atsaucēm. [Mērījumu dati](../results/difficulty/dec19/)

</details>

## Paraugi un vadlīnijas

Pievienotais [Cēsu Valsts ģimnāzijas ZPD](vadlinijas/ZPD.PDF) par rekursīviem modeļiem ir izklāsta paraugs. Arī skenera darbā nošķirts jautājums, metode, rezultāts un tā interpretācija. Titullapa veidota pēc VIAA vadlīniju 3. pielikuma. Nodaļu hierarhijai un tabulu un attēlu noformējumam izmantots arī [RTU IZV darba paraugs](vadlinijas/example_rtu_izv.pdf). PowerPoint materiālu noformējumam projektā saglabāta Rolanda Voino skolas veidne. [Oriģinālās prezentāciju veidnes un autora norāde](<vadlinijas/IZV stila prezentācijas/IZV stila prezentācijas>)

Latvijas ZPD iesniegumam paredzētas latviešu redakcijas. Rakstā norādīts, kur izmantoti MI rīki. Iesniegšanai paredzēto rezultātu interpretāciju un secinājumus formulē pats autors. Aiz titullapas vienā lappusē ir anotācija latviešu valodā un tās tulkojums angliski. Titullapa, anotācijas, satura rādītājs, ievads, metodes, rezultāti, secinājumi un avotu saraksts seko VIAA prasībām. [VIAA vadlīnijas, 2.–4. nodaļa](vadlinijas/vadlinijas_zpd_2026_2027.pdf)

<a id="build"></a>

## Failu atjaunošana

No repozitorija saknes ar aktivizētu projekta Python vidi var izpildīt atsevišķus mērķus. Darbam vajag Matplotlib, LuaLaTeX, latviešu valodas TeX pakotnes un `latexmk`. Plakāta PDF veido rīks `rsvg-convert`.

```sh
make -C zpd_darbs PY="$(command -v python)" paper-review
make -C zpd_darbs paper-school-english
make -C zpd_darbs check-school-papers
make -C zpd_darbs check-defense
```

Pārbaudes mērķi nolasa saliktos failus ar Poppler un Python. Tie pārbauda A4 formātu, darba apjomu, abas anotācijas otrajā lapā, iegultos titullapas un anotāciju fontus, PowerPoint piezīmes, rediģējamos diagrammas datus un A0 plakātus.

Lai atjaunotu aizstāvēšanas failus, izmanto [slaidu ģeneratoru](scripts/build_defense.mjs) ar Node.js un Artifact Tool un [plakātu ģeneratoru](scripts/build_poster.py) ar Python un librsvg. Slaidu ģeneratoram norādi izvades mapi, kā arī `ZPD_NODE_MODULES` un `ZPD_PRESENTATION_SKILL` instalācijas mapes. PDF kopijas iegūst no PPTX ar Impress. Izstrādes arhīva materiālu pārbaudei paredzēts agrākais mērķis `make check`.

Ar `make -C zpd_darbs figures` atjauno apmācības līknes, IMO dalībnieku punktu diagrammu un darbā izmantotos skaitļus no saglabātajiem mērījumiem. Ja mainās paši mērījumi, vispirms atjauno attiecīgo eksperimenta kopsavilkumu. `python -m bench.publish` repozitorija saknē pārrēķina vietējo CPU rezultātu kopsavilkumu un skenera lapu. [Apmācības datu izcelsme](../docs/apmaciba.md) · [Rezultātu atkārtošana](../docs/README.md)

Rakstiskā darba pamatteksts salikts ar Times New Roman. Saliekot lasīšanas eksemplāru bez šī fonta, veidne izmanto TeX Gyre Termes vai Liberation Serif. Iesniegšanai vadlīnijās prasīts Times New Roman. Privātam eksemplāram ar skolas tituldatiem paredzēts `make submission` mapē `zpd_darbs/`. Tam vajag lokālo `preliminary/tituldati.local.tex`, četrus licencētus Times New Roman fonta variantus un Poppler. Tituldatu laukus var skatīt [paraugā](preliminary/tituldati.example.tex). Privātais PDF top mapē `preliminary/submission-build/`.

Abos aktuālajos lasīšanas PDF ir 15 pamatlappuses un viena pielikuma lappuse. Titullapā un anotācijās iegults Times New Roman fonts. [Noformējuma pārbaude](atskaites/nodosanas-parbaude.md)

<details>
<summary>Rakstiskā darba salikšana datorā ar Docker bez vietējā TeX</summary>

No repozitorija saknes projekta Python vidē sagatavo diagrammas un tabulas. [Konteinera apraksts](Dockerfile) nodrošina LuaLaTeX, latviešu valodu un aizstājējfontus. Šajā variantā `make` darbojas uz datora, bet `latexmk` — konteinerā.

```sh
make -C zpd_darbs figures
docker build -t zpd-tex zpd_darbs
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD/zpd_darbs:/paper" -v "$PWD/docs/results:/docs/results:ro" -w /paper/darbs zpd-tex sh -ec \
  'latexmk -lualatex -outdir=/tmp/buve -interaction=nonstopmode -halt-on-error zpd.tex && cp /tmp/buve/zpd.pdf zpd.pdf'
```

Melnrakstam darba mape ir `/paper/melnraksti`, avots ir `darbs.tex`, rezultāts ir `darbs.pdf`. Aizsargāto iesnieguma eksemplāru veido ar iepriekš aprakstīto `submission` mērķi vidē, kur ir pieejami privātie tituldati un licencētie fonti.

</details>
