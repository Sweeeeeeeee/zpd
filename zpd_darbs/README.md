# ZPD materiāli

9. decembra priekšaizstāvēšanai sagatavota viena PowerPoint prezentācija ar olimpiādes uzdevuma skenera izvedumu un mērījumu tabulu. [Prezentācija](prezentacija/prezentacija.pptx) · [Pētījuma rezultāti un turpinājums](../docs/best-parskats.md)

| Materiāls | Apskatīšanai vai drukai | Rediģēšanai |
|---|---|---|
| Rakstiskais darbs | [Aktuālais lasīšanas PDF](darbs/zpd-review.pdf) · [Iepriekšējais PDF](darbs/zpd.pdf) | [Aktuālais LaTeX avots](darbs/zpd.tex) |
| Pētījuma raksts | [PDF angliski](darbs/zpd-en.pdf) · [PDF latviski](darbs/zpd-lv.pdf) | [Angļu LaTeX](darbs/zpd-en.tex) · [Latviešu LaTeX](darbs/zpd-lv.tex) · [Grūtības analīze](../results/difficulty/dec19/) |
| Prezentācija | [Skenera demonstrācija](../docs/results/index.html#atlase) | [PowerPoint](prezentacija/prezentacija.pptx) |
| Plakāts | [A0 drukas PDF](plakats/plakats.pdf) | [SVG](plakats/plakats.svg) |
| Nākamās pārbaudes redakcija | [Iepriekšējais darba melnraksta PDF](melnraksti/darbs.pdf) | [Aktuālais LaTeX](melnraksti/darbs.tex) · [Plakāta melnraksts](melnraksti/plakats.svg) |

Melnrakstā atstāta atsevišķa vieta turpmākajam salīdzinājumam iepriekš atlasītās 20 Latvijas un 10 ASV uzdevumu grupās. Pamatteksts visām raksta redakcijām ir kopīgs. [Pārbaudes plāns](../docs/tasks.md) · [Pagaidām sagatavotie ievadi](../results/scanner-evaluation/)

## Paraugi un vadlīnijas

Pievienotais [Cēsu Valsts ģimnāzijas ZPD](vadlinijas/ZPD.PDF) par rekursīviem modeļiem ir izklāsta paraugs. Arī skenera darbā nošķirts jautājums, metode, rezultāts un tā interpretācija. Titullapa veidota pēc VIAA vadlīniju 3. pielikuma. Nodaļu hierarhijai un tabulu un attēlu noformējumam izmantots arī [RTU IZV darba paraugs](vadlinijas/example_rtu_izv.pdf). PowerPoint materiālu noformējumam projektā saglabāta Rolanda Voino skolas veidne. [Oriģinālās prezentāciju veidnes un autora norāde](<vadlinijas/IZV stila prezentācijas/IZV stila prezentācijas>)

Darbs un uzstāšanās materiāli sagatavoti latviski. Rakstā norādīts, kur izmantoti MI rīki. Iesniegšanai paredzēto rezultātu interpretāciju un secinājumus formulē pats autors. Aiz titullapas vienā lappusē ir anotācija latviešu valodā un tās tulkojums angliski. Titullapa, anotācijas, satura rādītājs, ievads, metodes, rezultāti, secinājumi un avotu saraksts seko VIAA prasībām. [VIAA vadlīnijas, 2.–4. nodaļa](vadlinijas/vadlinijas_zpd_2026_2027.pdf)

<a id="build"></a>

## Failu atjaunošana

No repozitorija saknes ar aktivizētu projekta Python vidi var izpildīt atsevišķus mērķus. Darbam vajag Matplotlib, LuaLaTeX, latviešu valodas TeX pakotnes un `latexmk`. Plakāta PDF veido rīks `rsvg-convert`.

```sh
make -C zpd_darbs PY="$(command -v python)" paper-review
make -C zpd_darbs PY="$(command -v python)" paper-english
make -C zpd_darbs PY="$(command -v python)" paper-latvian
make -C zpd_darbs presentation
make -C zpd_darbs poster
```

Pēc raksta rediģēšanas darba melnrakstu atjauno ar `make -C zpd_darbs draft`. `make presentation` pārbauda PowerPoint failu. Mērķis `all` pārbauda prezentāciju un saliek rakstiskos materiālus un plakātu.

Pirms nodošanas no repozitorija saknes palaiž `make -C zpd_darbs check`. Tas ar Poppler un Python pārbauda A4 izmēru, darba apjomu un abas anotācijas otrajā lapā, iegultos titullapas un anotāciju fontus, PowerPoint slaidu failu, A0 plakātu un darba melnraksta nolasāmību.

Ar `make -C zpd_darbs figures` atjauno apmācības līknes, IMO dalībnieku punktu diagrammu un darbā izmantotos skaitļus no saglabātajiem mērījumiem. Ja mainās paši mērījumi, vispirms atjauno attiecīgo eksperimenta kopsavilkumu. `python -m bench.publish` repozitorija saknē pārrēķina vietējo CPU rezultātu kopsavilkumu un skenera lapu. [Apmācības datu izcelsme](../docs/apmaciba.md) · [Rezultātu atkārtošana](../docs/README.md)

Rakstiskā darba pamatteksts salikts ar Times New Roman. Saliekot lasīšanas eksemplāru bez šī fonta, veidne izmanto TeX Gyre Termes vai Liberation Serif. Iesniegšanai vadlīnijās prasīts Times New Roman. Privātam eksemplāram ar skolas tituldatiem paredzēts `make submission` mapē `zpd_darbs/`. Tam vajag lokālo `preliminary/tituldati.local.tex`, četrus licencētus Times New Roman fonta variantus un Poppler. Tituldatu laukus var skatīt [paraugā](preliminary/tituldati.example.tex). Privātais PDF top mapē `preliminary/submission-build/`.

Aktuālajā lasīšanas PDF ir 16 pamatlappuses un viena pielikuma lappuse. Titullapā un anotācijās iegults Times New Roman fonts. [Darba stāvoklis un materiāli pārskatīšanai](../docs/review-start.md)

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
