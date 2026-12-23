# Skenera lietošana un mērījumu atkārtošana

[ZPD un uzstāšanās materiāli](../zpd_darbs/README.md) · [Rezultāti](rezultati.md) · [Apmācības pārskats](apmaciba.md) · [Pētījuma metode](apraksts.md)

## Darba vide

Jaunā Debian vai Ubuntu vidē ar Python 3.11–3.13 sagatavo atkarības un arhīvā iekļautos apmācības datus. Instalācijas skripts arī palaiž testus. Opcija `--no-tex` izlaiž ZPD dokumentu salikšanas un eksporta programmas. Ja repozitorijs pārkopēts no cita datora, videi jāizmanto šajā datorā pieejams Python izpildfails.

```sh
bash setup.sh --no-tex
source .venv-newclid/bin/activate
python -m bench.scanner_server
```

Vēsturisko Latvijas skenējumu veica ar Python 3.12.1. Ja atkārto tieši šo eksperimentu, versijas un komandas ir norādītas zemāk.

[Krājuma atlasē](results/index.html#atlase) var salīdzināt Latvijas arhīvā saglabātos risinājumus pēc tēmas, algebras un soļiem. Vietējā serverī var arī ievadīt jaunu figūru, lūgt meklēt pierādījumu un aplūkot soļus. Līmenis rāda, cik punktu tika pievienots meklēšanā. Rezultātā atsevišķi norādīts, vai izdevās pārbaudīt mērķi un izdrukātos soļus. Vietējā skenera mērījumu var izmēģināt arī ar [apvilktās riņķa līnijas piemēru](../results/scanner-live/).

```sh
python -m bench show problems/examples/varignon
python -m pipeline.check_figure -f problems/examples/varignon.txt
```

### Kā pārbaudīt, ko rāda skeneris

1. Atver krājuma atlasi, izvēlies pilno teorēmu kopu, abus algebras veidus un **Eksperimentā iegūtos risinājumus**. Rezultātam jābūt **19 no 64**. Šajā solī pārlūks nolasa vēsturiskos mēģinājumus.
2. Izvēlies **Leņķu metode riņķa līnijā**, **Tikai leņķu algebra** un **Risinājumus tikai ar šiem likumiem**. Spied **Skenēt krājumu**. Jāparādās sešiem ierakstiem. Atļauj arī attiecību algebru un skenē vēlreiz. Tagad atbilst 11 ieraksti. Abos gadījumos apskatītas jau saglabātās soļu virknes.
3. Izvērs **Risinājuma sarežģītības robežas**, lai atlasītu pēc teorēmu grupu, algebras veidu vai palīgpunktu skaita un garākās pamatojuma ķēdes. Atver ierakstu un tā paņēmienu biežumu. Ja viena teorēma lietota četros soļos, tai jābūt uzskaitītai četras reizes. Saiti uz izvēli ar robežām var nokopēt un atvērt citā cilnē.
4. Izvērs **Skenēt savu uzdevumu sarakstu**, ievieto piedāvāto pieraksta paraugu un spied **Pārbaudīt sarakstu**. Pirmajai rindai ir precīzs pamatojums, otrajai ir pretpiemērs. Abām jāsaņem atsevišķa atbilde. Pārlūkā šī pārbaude aptver viduspunktu konstrukcijas. Ja vēlāk ar lokālo risinātāju pārbaudi citas figūras, ievades kļūdu un laika izbeigšanos pieraksti atsevišķi no atrasta izveduma. [Līdzšinējās lokālā servera pārbaudes](../results/scanner-live/)
5. Lai savā krājumā salīdzinātu izmantotās teorēmas, tajā pašā sadaļā izvēlies teorēmu kopu, algebru un atļautos punktus. Poga **Nosūtīt sarakstu skenerim** iesniedz līdz piecām ievades rindām pēc kārtas. Atver rindu, lai redzētu paņēmienus un to biežumu šajā skenējumā. Ja serveris ir aizņemts, ar **Turpināt skenējumu** atsāc no pirmās neapstrādātās rindas. Ar **Saglabāt rezultātus (.json)** var saglabāt arī daļēju skenējumu. Saglabātu datni vēlāk atver sadaļā **Apskatīt sava skenējuma rezultātus**. [Skenēt savu krājumu](https://zpd.aniwe.me/#savs-krajums)

Publiskajā serverī simboliskā meklēšana un mērķa pārbaude notiek atsevišķos procesos. Precīzajam koordinātu aprēķinam ir sešas procesora sekundes. Koplietotā serverī tas var gaidīt savu procesora kārtu, tāpēc pārbaudei atvēl līdz 12 sekundēm pēc pulksteņa. Ja aprēķins nepaspēj beigties, skeneris saglabā atrastos soļus un atzīmē, ka tos vēl jāpārbauda.

Skenera līmeņu, pierādījumu un publicēto prognožu pārbaudei pietiek ar divām testu datnēm. Pilnajā komplektā pārbauda arī risinātāja ierobežojumus, datu atlasi, apmācības atsākšanu un vēsturisko mērījumu atkārtojamību.

```sh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q tests/test_scanner_regression.py tests/test_publication.py
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q
```

Komandrindas risinātājam var norādīt likumu kopu, atmiņu un laiku. Šajā piemērā jāpierāda, ka ortocentra spoguļattēls pret malu BC atrodas uz trijstūra apvilktās riņķa līnijas.

```sh
python -m pipeline.solve --config pipeline/configs/heuristics_only.json --time 60 --memory 2000 \
  -s 'a b c = triangle a b c; h = orthocenter h a b c; d = reflect d h b c ? cyclic a b c d'
```

<a id="reproduce-the-latvian-domain-scan"></a>

## Latvijas eksperimenta atkārtošana

Oriģinālajam eksperimentam vajadzīga tā laika programmas versija un vide. Tajā izmantots Python 3.12.1, Newclid 3.0.1, PyTorch 2.15.0+cpu, NumPy 2.5.4, SymPy 1.14.0 un Pydantic 2.14.3. Vispirms pārbauda, vai 65 formalizāciju, 18 konfigurāciju un programmas failu kontrolsummas sakrīt ar arhīvu. Piemērā abas vēsturiskās versijas un jaunie mērījumi glabājas atsevišķā pagaidu mapē. Ilgstošam eksperimentam izvēlas pastāvīgu vietu. [Oriģinālā ievade](../results/latvia-domains/completed/original-inputs.json) · [Labotā ievade](../results/latvia-domains/completed/revised-inputs.json)

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
ZPD_PYTHON=$(command -v python)
ZPD_OUTPUT=$(mktemp -d)
git worktree add --detach "$ZPD_OUTPUT/original-source" c5ae501
git worktree add --detach "$ZPD_OUTPUT/revised-source" e2cf28f

(cd "$ZPD_OUTPUT/original-source" && PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/original" --prepare-only)
(cd "$ZPD_OUTPUT/revised-source" && PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/revised" --prepare-only)
cmp "$ZPD_OUTPUT/original/inputs.json" results/latvia-domains/completed/original-inputs.json
cmp "$ZPD_OUTPUT/revised/inputs.json" results/latvia-domains/completed/revised-inputs.json
```

Ja abas ievades sakrīt, var atkārtot sākotnējo skenējumu, pēc tam kļūdu gadījumus ar laboto dzinēju un apkopot rezultātus. Darbu var atsākt tajā pašā izvades mapē. Datora slodze var mainīt to, kuri mēģinājumi sasniedz laika robežu.

```sh
(cd "$ZPD_OUTPUT/original-source" && PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/original")
(cd "$ZPD_OUTPUT/revised-source" && PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.retry_merges "$ZPD_OUTPUT/original" "$ZPD_OUTPUT/revised")
"$ZPD_PYTHON" -m bench.latvia.finalize "$ZPD_OUTPUT/original" "$ZPD_OUTPUT/revised" "$ZPD_OUTPUT/completed"
```

Lai atjaunotu skenera lapu un tajā redzamos grūtības līmeņu datus un JGEX, IMO un modeļu prognožu skaitļus no saglabātajiem ierakstiem, lieto `python -m bench.publish`. Komanda `python -m bench.scanner_holdout --check-inputs` pārbauda ievadu melnrakstu sintaksi un nākamajam eksperimentam atlasīto grupu sarakstu. Tā nepalaiž risinātāju uz šīm grupām. [Pārbaudes protokols](../results/scanner-evaluation/)

## Tehniskie avoti

| Jautājums | Apraksts un dati |
|---|---|
| Kā dzinējs iegūst secinājumus? | [Dedukcijas dzinējs](ddar.md) · [Ģeometrijas likumi](rules.md) · [Likumu apakškopas](domains.md) |
| Kā programma izvēlas palīgpunktus? | [Meklēšana un ierobežojumi](ddar.md#paligpunktu-meklesana) · [Modeļa uzbūve](models.md#geo-lm) · [Aparatūras profili un palaišana](apmacibas-palaisana.md) |
| No kurienes nāk uzdevumi? | [Latvijas olimpiāžu krājums](../problems/latvia/README.md) · [Formālais pieraksts un tā salīdzināšana ar avotu](translation_guide.md#avota-parbaude) |
| Kā pārbaudīti grūtie gadījumi? | [Neveiksmīgo mēģinājumu analīze](../results/latvia-domains/final-case-evidence/) · [Ārējo modeļu salīdzinājums](../results/compare-external/jgex-sixty/) · [Primārie avoti](atsauces.md) |
