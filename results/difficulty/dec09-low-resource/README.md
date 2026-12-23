# Skenera pārbaude uz viena procesora kodola

Pārbaudīti visi 64 derīgie Latvijas izstrādes arhīva ieraksti. Vairāku mērķu uzdevumus sadalīja pa mērķiem un saglabāja saiti ar sākotnējo ierakstu. Katrā no 82 ievadēm pēc kārtas izmēģināja pilno likumu kopu, kopu bez daļas līdzības likumu un riņķa līniju un leņķu likumu kopu. Katrā režīmā atļāva leņķu un attiecību algebru. Pamatmērījumā skeneris lietoja dotos punktus. Papildu mērījumā tas drīkstēja izmēģināt līdz četriem ieprogrammētiem priekšlikumiem, katrā zarā pievienojot ne vairāk kā vienu punktu. Kopā saglabāti 492 mēģinājumi.

Katram mērķim atvēlēja 15 sekundes ielādei, 15 sekundes meklēšanai, 25 sekundes CPU laika un 1024 MiB visa procesu koka atmiņai. Katrs mēģinājums lietoja vienu Intel Core i7-1355U efektivitātes kodolu ar vienu pavedienu un bez GPU. Pēc meklēšanas darbojās atsevišķa mērķa un soļu pārbaude. Noslodzes mazināšanai mērījumus sadalīja četrās paralēlās joslās, katra ar atšķirīgu CPU kodolu. Vienas ievades trīs teorēmu variantus izpildīja uz viena kodola, mainot sākuma varianta secību.

Par pilnu soļu virkni ierakstā skaitīja gadījumus, kuros izdevās nolasīt soļus visiem tā mērķiem. Tēmu skaitu noteica no visu šo virkņu lietotajiem likumiem, meklējot minimālo kataloga tēmu pārklājumu. Hipotēzes mērījumā abas likumu kopas salīdzināja 32 tā paša arhīva uzdevumos, kuru tekstā bija kāds no iepriekš noteiktajiem vārdu celmiem `riņķ`, `hord` vai `pieskar`. Piecos uzdevumos izvedumu līdz vienai tēmai deva abas kopas, divos tikai riņķa līniju kopa, 25 to nedeva neviena. Pārbaudes gaitā visus atbilstoša ieraksta soļus neatkarīgi apstiprināt neizdevās. Izlase ir lietota izstrādē, tāpēc pārējo uzdevumu iznākums vēl jāpārbauda.

[Atlases un mērījuma apraksts](design.json) · [Kopsavilkums un katra ieraksta iznākumi](summary.json) · [Astoņi sākotnējie mērījumu reģistri](lane-runs.tar.gz)

## Atkārtoti saskaitīt saglabātos mēģinājumus

Arhīvā ir četru joslu abu politiku pilnie reģistri ar kontrolsummām, kas sakrīt ar `summary.json`. Kopsavilkumu var atjaunot no repozitorija saknes un salīdzināt baitu līmenī.

```sh
ZPD_LANES=$(mktemp -d)
cp results/difficulty/dec09-low-resource/design.json "$ZPD_LANES/"
tar -xzf results/difficulty/dec09-low-resource/lane-runs.tar.gz -C "$ZPD_LANES"
git show ce19555a:docs/results/index.html > "$ZPD_LANES/index.html"
node results/difficulty/dec09-low-resource/summarize.cjs "$ZPD_LANES" "$ZPD_LANES/index.html" > "$ZPD_LANES/summary.json"
cmp "$ZPD_LANES/summary.json" results/difficulty/dec09-low-resource/summary.json
```

Kopsavilkuma rīks pēc noklusējuma nolasa pašreizējo `docs/results/index.html`. Otrais arguments ļauj izvēlēties skenera lapu, kuras krājuma kontrolsumma sakrīt ar sākotnējo plānu.

## Atkārtoti veikt meklēšanu

No repozitorija saknes ar aktivizētu Newclid vidi var atkārtot kādu no mērījuma joslām. Izvēlas jaunu izvades mapi. Izmanto visas četras ievaddatnes ([0](lane0.txt), [1](lane1.txt), [2](lane2.txt), [3](lane3.txt)) un abas politikas `deduction` un `one_point`.

```sh
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m bench.scanner_solver results/difficulty/dec09-low-resource/lane0.txt \
  --domain full circles no_similarity --ar all --policy deduction --output lane0-deduction.json
```

Atkārtotas meklēšanas iznākumus var ietekmēt datora noslodze, CPU kodolu ātrums un pārbaudītāja versija.
