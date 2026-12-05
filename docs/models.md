# Palīgkonstrukciju priekšlikumu salīdzinājums

Skenera pamata variants sāk ar ģeometrijas likumiem un uzdevuma dotajiem punktiem. Papildus var atļaut ieprogrammētus priekšlikumus, piemēram, izvēlēties divu punktu viduspunktu, vai ļaut apmācītam modelim uzrakstīt konstrukciju. Visos gadījumos to pārbauda simboliskais risinātājs. Vietējo modeļu apmācību un ietekmi uz ģeometrijas risināšanu var izsekot līdz saglabātajiem svariem. [Vietējo modeļu apmācība](apmaciba.md) · [Modeļu reģistrs ar avotiem un failu ceļiem](../models/registry.json)

| Priekšlikumu avots | Kā tas izmantots | Kur redzams rezultāts |
|---|---|---|
| Ieprogrammētas konstrukcijas | Ģenerē piemērotus viduspunktus, apvilktās riņķa līnijas centrus un perpendikulu pamatus. Var izmantot arī skenera vietējā meklēšanā. | [Ģeometrijas rīki](../pipeline/tools.py) |
| Vietējie Geo-LM modeļi | `mini`, `mini_long`, `mid` un `small` mācās no uzdevuma pieraksta paredzēt palīgkonstrukciju. Latvijas pamatmērījumā kopā ar ieprogrammētiem priekšlikumiem darbojās `mid`. | [Latvijas konfigurācijas](../results/latvia-domain-plan.json) · [Modeļu vietējais salīdzinājums](../results/local-cpu/) |
| Ārējie ģeometrijas modeļi | GenesisGeo un AlphaGeometry modelim pārvērš risinātāja stāvokli tā ievades formātā un mēģina izpildīt atbildē ierosināto konstrukciju. | [GenesisGeo adapteris](../pipeline/hf_tool.py) · [AlphaGeometry adapteris](../pipeline/ag1_tool.py) |
| Vispārīgie valodas modeļi | SmolLM2 un Qwen saimes modeļiem dod nelielu ievades un atbildes piemēru kopu. Arī šeit priekšlikumam jābūt izpildāmam noteiktajā budžetā. | [Ārējo modeļu salīdzinājums](../results/compare-external/jgex-sixty/) |

<a id="geo-lm"></a>

## Kā Geo-LM izvēlas konstrukciju

Modelis saņem sākuma figūras un mērķa pierakstu. Aiz atdalītāja `<aux>` tas pa vienam paredz konstrukcijas simbolus, piemēram, vārdu `midpoint` un punktu vārdus, līdz beigu zīmei `<eos>`. Apmācībā zudumu aprēķina tikai šiem atbildes simboliem. Meklēšanā var katrā solī ņemt ticamāko simbolu vai paturēt vairākus iespējamos konstrukcijas sākumus. [Vārdnīca](../geo-lm/geo_lm/tokenizer.py) · [Modeļa un ģenerēšanas kods](../geo-lm/geo_lm/)

Arhitektūras konfigurācijā norādīts slāņu un uzmanības galvu skaits, attēlojuma platums un maksimālais ievades garums. Apmācības konfigurācijā ir datu ceļi (relatīvi pret konfigurācijas mapi), partijas lielums, mācīšanās ātrums, iesildīšanas ilgums un soļu skaits. Kontrolpunktos ir svari un vārdnīca, bet apmācības atsākšanai paredzētajos failos arī optimizatora stāvoklis. [Konfigurācijas](../geo-lm/configs/) · [Apmācības komandas](training_setup.md)

Modeļa darbību var ātri pārbaudīt no repozitorija saknes. Pārbaude ietver konstrukcijas ģenerēšanu atšķirīgām ievadēm un apstāšanos pie beigu zīmes.

```sh
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m pytest -q geo-lm/tests/test_transformer.py
```

Lielāku modeli var apmācīt no sākuma ar tiem pašiem skenera ievades un izvades apzīmējumiem. Interaktīvajā palaidējā var izvēlēties arī divus vienāda izmēra modeļus ar atšķirīgiem starpslāņiem un sagatavot atsevišķu testkopu. [Palaišana savā datorā](apmacibas-palaisana.md)

## Ko nozīmē rezultāts

Priekšlikumu var novērtēt divējādi. Vispirms var pārbaudīt, vai modelis nosauc to pašu punktu un nosacījumus, kas doti paraugā. Pēc tam var noskaidrot, vai risinātājs ar priekšlikumu tiešām atrod pierādījumu. Cita konstrukcija var atrisināt uzdevumu arī tad, ja tā nesakrīt ar paraugu. Savukārt izpildāmas konstrukcijas uzrakstīšana vēl nenodrošina pierādījumu. [Konstrukciju prognožu rezultāti](../results/proposers/) · [Pārbaudītie risinājumi](../results/local-cpu/)

Atsevišķā eksperimentā sešus ārējos modeļus izmēģināja ar 60 JGEX uzdevumiem un trim likumu kopām. Modeļu meklējumus veica tajos uzdevuma un likumu kopas pāros, kuros dedukcijas kontroles mēģinājums neatrada risinājumu. Dotajos CPU un atmiņas ierobežojumos neviens ārējais modelis šajā pārbaudē neieguva jaunu pierādījumu pēc punkta pievienošanas. Daļā mēģinājumu resursi izsīka, pirms modelis paguva dot pirmo priekšlikumu. Tādēļ šo rezultātu nevar vispārināt uz apstākļiem ar lielākiem resursiem. [Pilnais eksperiments, iznākumi un atkārtošanas komanda](../results/compare-external/jgex-sixty/)

## Kur atkārtot atsevišķās pārbaudes

- [Apmācības, validācijas un kontrolpunktu atkārtotās vērtēšanas komandas](training_setup.md)
- [Priekšlikumu un pierādījumu salīdzinājums vienā CPU vidē](../results/local-cpu/)
- [Agrīnie JGEX mērījumi](../results/compare/) un [vēlāk pabeigtie meklējumi](../results/compare-full/)
- [AlphaGeometry atsevišķās programmas vides sagatavošana](../pipeline/setup_ag1.sh) un [projekta konfigurācijas](../pipeline/configs/)
