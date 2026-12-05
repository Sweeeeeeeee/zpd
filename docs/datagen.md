# Palīgkonstrukciju apmācības dati

Geo-LM apmācībai izmantota vietēja izlase no GenesisGeo sintētisko ģeometrijas uzdevumu datiem. Katram piemēram vajadzīga sākuma figūra, pierādāmais mērķis un konstrukcija, kuru izmantoja parauga risinājumā. Atlases programma paņem tikai rindas ar palīgkonstrukciju, katrai precīzi vienādi pierakstītai figūrai patur līdz trim piemēriem un nejauši atlasa apmācības un validācijas kopas materiālu. Sākotnējā uzdevuma pierādījuma soļi modelim netiek doti. [Apstrādes programma](../datagen/genesisgeo.py) · [Autoru datu kopa](https://huggingface.co/datasets/ZJUVAI/GenesisGeo)

## Tieši izmantotā izlase

No viena avota faila ieguva 136 008 piemērotus kandidātus. Ar nejaušības sēklu 0 atlasīja 100 000 piemērus. Apmācības kopā ir 98 008 rindas, validācijas kopā 1 992. Vienā rindā uzdevumu un tā palīgkonstrukciju atdala zīme `<aux>`. Konstrukcijas nosacījumi ierakstīti kā sakarības starp punktiem. Lai modeļa atbildi izmēģinātu, tās jāpārvērš par risinātājam izpildāmu konstrukciju. [Metadati un saspiestie izmantotie faili](../data/genesisgeo/) · [Pieraksta pārveidošana](../pipeline/translate.py)

Dalījumu noteica pēc burtiski pierakstītas sākuma figūras. Ja apmaina vietām nosacījumus, vienu figūru var uzrakstīt dažādi. Pēc punktu pārdēvēšanas ieviešanas secībā un katra punkta nosacījumu sakārtošanas 31 validācijas rindā atrada apmācībā sastopamu sākuma figūru. No tām 15 sakrita arī mērķis un palīgkonstrukcija. Pārbaudes algoritms neaptver visas ģeometriskās ekvivalences, piemēram, neatkarīgu punktu konstrukcijas soļu pārkārtošanu. [Dalījuma pārbaudes programma](../datagen/audit_genesisgeo_split.py) · [Rezultātu skaidrojums](apmaciba.md)

## Atkārtošana

Precīzai žurnālu un svaru pārbaudei izmanto saglabātos apstrādātos failus. To atpakošana ir iekļauta vides sagatavošanā. Oriģinālā Parquet faila revīzija un kontrolsumma nav fiksēta. Jaunas izlases iegūšanai norāda atsevišķu izvades mapi. [Vides sagatavošana](README.md) · [Apmācības komandas](training_setup.md)

```sh
zpd_data=$(mktemp -d)
python -m datagen.genesisgeo --size 100000 --seed 0 --out-dir "$zpd_data"
```
