# Latvijas komandas rezultāti sešās starptautiskajās matemātikas olimpiādēs

Trijos gados Yuclid ieguva izvedumu vienam no abiem salīdzinātajiem uzdevumiem. Katrā no tiem par šo uzdevumu Latvijas skolēni vidēji ieguva vairāk punktu. Salīdzinot katra dalībnieka divus vērtējumus, 15 no 18 gadījumiem šajā uzdevumā punktu bija vairāk, trijos vienādi. [Latvijas komandas oficiālie rezultāti](https://www.imo-official.org/results/team/country/LVA/) · [Visu valstu dalībnieku salīdzinājums](../score-comparison.md)

| IMO gads | Dalībnieki | Pirmais uzdevums, vidējie punkti no 7 un iznākums | Otrais uzdevums, vidējie punkti no 7 un iznākums | Otrā un pirmā vidējo punktu starpība | Augstāks pirmajā / vienādi / augstāks otrajā |
|---|---:|---|---|---:|---:|
| [2004](https://www.imo-official.org/results/team/year/2004/country/LVA/) | 6 | P1 · 4,83 · iegūts izvedums | P5 · 0,67 · iegūts izvedums | −4,17 | 5 / 1 / 0 |
| [2008](https://www.imo-official.org/results/team/year/2008/country/LVA/) | 6 | P1 · 2,50 · likumi izsmelti | P6 · 0,00 · likumi izsmelti | −2,50 | 5 / 1 / 0 |
| [2010](https://www.imo-official.org/results/team/year/2010/country/LVA/) | 6 | P2 · 0,17 · likumi izsmelti | P4 · 4,33 · iegūts izvedums | +4,17 | 0 / 0 / 6 |
| [2012](https://www.imo-official.org/results/team/year/2012/country/LVA/) | 6 | P1 · 6,50 · iegūts izvedums | P5 · 0,33 · likumi izsmelti | −6,17 | 6 / 0 / 0 |
| [2015](https://www.imo-official.org/results/team/year/2015/country/LVA/) | 6 | P3 · 0,00 · likumi izsmelti | P4 · 1,83 · iegūts izvedums | +1,83 | 0 / 3 / 3 |
| [2019](https://www.imo-official.org/results/team/year/2019/country/LVA/) | 6 | P2 · 0,17 · likumi izsmelti | P6 · 0,00 · likumi izsmelti | −0,17 | 1 / 5 / 0 |

Vidējos ieskaita arī nulles. Starpību rēķina no nenoapaļotajām kopsummām. Ja programma abus uzdevumus novērtēja vienādi, skolēnu punkti joprojām varēja ievērojami atšķirties. Piemēram, 2004. gadā dators atrada izvedumu abiem, bet komandas vidējie rezultāti atšķīrās par 4,17 punktiem. [Risinātāja ieraksti](../ddar_only.jsonl)

## Dalībnieki un mērījuma robežas

Izmantoja tos pašus sešus pārus un arhīva Yuclid dedukcijas rezultātus (sēkla 0, meklēšanai 60 sekundes un 2 048 MiB). Ja vienam uzdevumam bija vairāki pieraksti, to ieskaitīja atrisinātajos, ja izvedumu ieguva visiem pierakstiem. Latvijas dalībnieki ietilpst arī starptautiskajā kopsavilkumā. Tas pats skolēns varēja piedalīties vairākos gados.

Oficiālajās dalībnieku tabulās 2026. gada 25. novembrī atlasīja rindas ar valsts kodu `LVA`. Katrā gadā bija seši skolēni un visiem bija publicēti visi seši vērtējumi. Katrā no 36 rindām uzdevumu punktu summa sakrita ar dalībnieka kopvērtējumu. Arī visas 36 gada un uzdevuma punktu summas sakrita ar oficiālajiem komandas datiem. Saglabāti tikai apkopotie skaitļi. [Kopsavilkums un saites uz dalībnieku tabulām](official-scores.json) · [Komandu tabulas](https://www.imo-official.org/results/team/country/LVA/)

## Atkārtošana

No repozitorija saknes pārbauda kopsavilkumu un sasaista to ar risinātāja ierakstiem.

```sh
python -m bench.imo_latvian_delegation
```

Lai salīdzinātu kopsavilkumu ar avotu, no viena gada Latvijas komandas tabulas pagaidu datnē pārkopē sešas skaitlisko rezultātu rindas bez galvenes. Katrā rindā vispirms norāda dalībnieka kopvērtējumu, pēc tam visu sešu uzdevumu punktus, kolonnas atdalot ar atstarpēm.

```sh
python -m bench.imo_latvian_delegation --check-table 2010 /tmp/latvija-2010.tsv
```
