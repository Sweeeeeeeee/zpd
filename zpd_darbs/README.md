# ZPD materiāli

Aizstāvēšanu sāk ar prezentāciju pārlūkā. Tajā no slaida var atvērt krājuma skeneri ar jau izvēlētu teorēmu kopu, mainīt algebras iestatījumu un parādīt, kā mainās atlase. [Prezentācija vietnē](https://zpd.aniwe.me/prezentacija/) · [Lokālā prezentācija](../docs/results/prezentacija/index.html) · [Runas teksts un demonstrācijas gaita](prezentacija/README.md)

| Materiāls | Apskatīšanai vai drukai | Rediģēšanai |
|---|---|---|
| Rakstiskais darbs | [Publiskais PDF](darbs/zpd.pdf) | [LaTeX avots](darbs/zpd.tex) |
| Prezentācija | [Pārlūka slaidi](../docs/results/prezentacija/index.html) · [PDF](prezentacija/prezentacija.pdf) | [PowerPoint ar piezīmēm](prezentacija/prezentacija.pptx) |
| Plakāts | [A0 drukas PDF](plakats/plakats.pdf) | [SVG](plakats/plakats.svg) |
| Nākamās pārbaudes redakcija | [Darba melnraksts](melnraksti/darbs.pdf) | [LaTeX](melnraksti/darbs.tex) · [Slaidu melnraksts](melnraksti/prezentacija.pptx) · [Plakāta melnraksts](melnraksti/plakats.svg) |

Melnrakstā atstāta atsevišķa vieta turpmākajam salīdzinājumam iepriekš atlasītās 20 Latvijas un 10 ASV uzdevumu grupās. Pamatteksts visām raksta redakcijām ir kopīgs. [Pārbaudes plāns](../docs/tasks.md) · [Pagaidām sagatavotie ievadi](../results/scanner-evaluation/)

## Paraugi un vadlīnijas

Pievienotais [Cēsu Valsts ģimnāzijas ZPD](vadlinijas/ZPD.PDF) par rekursīviem modeļiem ir izklāsta paraugs. Arī skenera darbā nošķirts jautājums, metode, rezultāts un tā interpretācija. Titullapa veidota pēc VIAA vadlīniju 3. pielikuma. Nodaļu hierarhijai un tabulu un attēlu noformējumam izmantots arī [RTU IZV darba paraugs](vadlinijas/example_rtu_izv.pdf). PowerPoint materiālu noformējumam projektā saglabāta Rolanda Voino skolas veidne. [Oriģinālās prezentāciju veidnes un autora norāde](<vadlinijas/IZV stila prezentācijas/IZV stila prezentācijas>)

Darbs un uzstāšanās materiāli sagatavoti latviski. Rakstā norādīts, kur izmantoti MI rīki. Iesniegšanai paredzēto rezultātu interpretāciju un secinājumus formulē pats autors. Aiz titullapas vienā lappusē ir anotācija latviešu valodā un tās tulkojums angliski. Titullapa, anotācijas, satura rādītājs, ievads, metodes, rezultāti, secinājumi un avotu saraksts seko VIAA prasībām. [VIAA vadlīnijas, 2.–4. nodaļa](vadlinijas/vadlinijas_zpd_2026_2027.pdf)

<a id="build"></a>

## Failu atjaunošana

No repozitorija saknes ar aktivizētu projekta Python vidi var izpildīt atsevišķus mērķus. Darbam vajag Matplotlib, LuaLaTeX, latviešu valodas TeX pakotnes un `latexmk`. Slaidu PDF eksportam vajag LibreOffice Impress. Plakāta PDF veido rīks `rsvg-convert`.

```sh
make -C zpd_darbs PY="$(command -v python)" paper
make -C zpd_darbs presentation
make -C zpd_darbs poster
```

Pēc raksta rediģēšanas darba melnrakstu atjauno ar `make -C zpd_darbs draft`. Slaidu un plakāta melnraksti ir rediģējami tieši PowerPoint un SVG failos. Mērķis `all` saliek pašreizējos materiālus un darba melnrakstu.

Pirms nodošanas no repozitorija saknes palaiž `make -C zpd_darbs check`. Tas ar Poppler un Python pārbauda A4 izmēru, darba apjomu un abas anotācijas otrajā lapā, iegultos titullapas un anotāciju fontus, PowerPoint un PDF slaidu skaitu, piezīmju klātbūtni, A0 PDF un noslēguma melnrakstu nolasāmību.

Ar `make -C zpd_darbs figures` atjauno apmācības līknes, IMO dalībnieku punktu diagrammu un darbā izmantotos skaitļus no saglabātajiem mērījumiem. Ja mainās paši mērījumi, vispirms atjauno attiecīgo eksperimenta kopsavilkumu. `python -m bench.publish` repozitorija saknē pārrēķina vietējo CPU rezultātu kopsavilkumu un skenera lapu. [Apmācības datu izcelsme](../docs/apmaciba.md) · [Rezultātu atkārtošana](../docs/README.md)

Rakstiskā darba pamatteksts salikts ar Times New Roman. Saliekot lasīšanas eksemplāru bez šī fonta, veidne izmanto TeX Gyre Termes vai Liberation Serif. Iesniegšanai vadlīnijās prasīts Times New Roman. Privātam eksemplāram ar skolas tituldatiem paredzēts `make submission` mapē `zpd_darbs/`. Tam vajag lokālo `preliminary/tituldati.local.tex`, četrus licencētus Times New Roman fonta variantus un Poppler. Tituldatu laukus var skatīt [paraugā](preliminary/tituldati.example.tex). Privātais PDF top mapē `preliminary/submission-build/`.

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
