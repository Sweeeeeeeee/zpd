# Vietējo modeļu un risinātāju pārbaudes

Šeit glabājas 2026. gada novembra pierādīšanas mēģinājumi un apmācības žurnāls. Ģeometrijas uzdevumos mērīja, vai ar modeļa ieteikto konstrukciju izdodas iegūt izvedumu. Atsevišķā pārbaudē mērīja, cik precīzi modelis atkārto paraugā izmantoto palīgpunktu. [Modeļa apmācība un rezultāti](../../docs/apmaciba.md) · [Grūtības salīdzinājums ar IMO skolēnu punktiem](imo/score-comparison.md)

<a id="proof-outcomes"></a>

## Kuriem uzdevumiem izdevās iegūt izvedumu?

Katra JSONL rinda atbilst vienai ievadei. Sākumā Yuclid risināja uzdevumus ar sēklu 0, meklēšanai atvēlot 60 sekundes un 2 048 MiB atmiņas. IMO izlasē izmantoja 29 pieejamos pierakstus. Abās pārējās kopās pārbaudīja visus datnes uzdevumus. [Ievades saraksts](imo/problems.txt) · [Kopsavilkums](summary.json)

Uzdevumus, kas palika bez risinājuma, deva trim palīgpunktu piedāvātājiem. Viens izmantoja ieprogrammētas konstrukcijas, pārējie divi bija modeļi `mini_long` un `mid`. JGEX izlasē bija 26 šādi uzdevumi, IMO izlasē 14, atsevišķajā palīgkonstrukciju kopā 101. Sekmīgās konstrukcijas pēc tam vēlreiz pārbaudīja ar dedukciju. Saskaitot dažādo paņēmienu sekmes, katru uzdevumu ieskaita vienreiz. Saglabātajā palīgkonstrukciju kopas sākotnējā rezultātā apvienoti divi modeļi. Etalonpārbaudēs atļāva divas secīgas palīgkonstrukcijas, savukārt ZPD skalas II līmenim paredzēts viens punkts. [JGEX pārbaudes](jgex_ag_231/) · [IMO pārbaudes](imo/) · [Palīgkonstrukciju kopa](imo_102_requires_aux/)

<a id="first-point-prediction"></a>

## Palīgpunkta prognoze

Katram no pieciem Geo-LM kontrolpunktiem sākumā pārbaudīja vienas un tās pašas pirmās 200 GenesisGeo validācijas rindas. GenesisGeo un SmolLM2 pārbaudīja pirmajās 50, izmantojot katram piemērotu uzvedni. Visiem saglabāja četras kandidātvirknes. Ārējiem modeļiem ģenerēšanu ierobežoja līdz 20 jauniem tokeniem, Geo-LM — līdz 64. Stingrajā vērtējumā jāsakrīt punkta vārdam un nosacījumiem, arī argumentu secībai un atkārtojumiem. Nosacījumu uzskaitījuma secību un atstarpes vienādo. Tukšu parauga konstrukciju ieskaita nesakritībās. Vēsturiskais vērtētājs ignorēja punkta vārdu un argumentu secību. [Prognozes](../proposers/local-cpu/) · [Pilnās validācijas rezultāti abiem lielākā modeļa kontrolpunktiem](../proposers/local-cpu/validation-repeat/) · [Modeļu reģistrs](../../models/registry.json)

Ar sākotnējo AlphaGeometry programmu veikta arī trīs ievadu saderības pārbaude uz diviem CPU kodoliem ar 4 GiB atmiņu. Trešajā ievadē vajadzēja izlabot atspoguļotu trijstūru vienādības predikāta `contrir` pārveidošanu. Pēc labojuma salīdzināja pirmās divas uzvednes ar autoru sākotnējo kodu un pabeidza trešo mēģinājumu. Laikā ieskaitīta arī svaru ielāde.

<a id="frozen-geo-lm-small-checkpoint"></a>
<a id="completed-training-run"></a>

## Viena modeļa divas svaru kopijas

Pēc 6 300 soļiem saglabāja 11 211 648 parametru modeļa svarus un vārdnīcu. Plānotā apmācība beidzās pie 20 000 soļiem. Gala svarus izvēlējās pēc mazākā validācijas zuduma. Abas svaru kopijas piedāvāja palīgpunktus iepriekš neatrisinātajiem uzdevumiem ar vienādu 60 sekunžu budžetu. JGEX kopā katrai izdevās seši izvedumi, IMO kopā agrīnajai viens un gala kopijai neviens. [Agrīnie svari](../../geo-lm/runs/small/step-6300.pt) · [Gala svari](../../geo-lm/runs/small/final-best.pt) · [Apmācības žurnāls](small-training.jsonl) · [Validācijas prognozes un pārklāšanās pārbaude](../proposers/local-cpu/validation-repeat/)

<a id="python-hash-seed-sensitivity"></a>

## Pieraksta secības ietekme

Vienādu nogriežņu secība Newclid ģenerētajā uzvednē var būt atkarīga no Python kontrolsummu sēklas. Modelis `mini_long` 2015. gada G3 uzdevumā ar vienu punktu ieguva izvedumu pie visām trim pārbaudītajām sēklām (0, 1, 2). 2022. gada G3 tas izdevās pie 0 un 1. Sākotnējā 101 uzdevuma skrējienā šo sēklu nefiksēja. Abu `small` kontrolpunktu pāru salīdzinājumā lietoja `PYTHONHASHSEED=0`. [Precīzās uzvednes un mērījumi](hash-order/)

<a id="reproduce"></a>

## Mērījumu atkārtošana

Izmantots Intel Core i7-1355U ar Linux x86-64, Python 3.12.1, PyTorch 2.15.0+cpu, Transformers 4.52.4, Newclid 3.0.1 un py-yuclid 3.0.0. Newclid datu revīzija ir `ac6550732a95`. Datorā vienlaikus darbojās arī citi procesi. Programma pievieno mērījumus esošam failam, tāpēc jaunam izmēģinājumam veido atsevišķu mapi. [Vides sagatavošana](../../docs/README.md) · [Kontrolpunktu pārrēķins un jauna apmācība](../../docs/training_setup.md)

```sh
zpd_merijumi=$(mktemp -d)
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sets=third_party/Newclid/newclid/problems_datasets
python bench/sweep.py "$sets/imo.txt" pipeline/configs/ddar_only.json \
  "$zpd_merijumi/imo.jsonl" --only results/local-cpu/imo/problems.txt --time 60
python bench/sweep.py "$sets/jgex_ag_231.txt" pipeline/configs/small_6300_model.json \
  "$zpd_merijumi/jgex.jsonl" --only results/jgex_ag_231/ddar_unsolved.txt --time 60
python -m bench.replay_proofs "$sets/jgex_ag_231.txt" "$zpd_merijumi/jgex.jsonl" \
  "$zpd_merijumi/jgex-izvedumi.jsonl"
```
