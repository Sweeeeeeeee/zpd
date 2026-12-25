# Ko T4 mērījums ļauj secināt par 15 sekundēm

Abos T4 piegājienos meklēšanai bija **30 sekundes pēc ielādes** un ielādei bija atsevišķa 85 sekunžu robeža. Modeļi darbojās uz T4, bet dedukcija uz CPU. No 269 saglabātajām rindām 46 ir dedukcijas kontroles un 223 ir ieteicēju mēģinājumi. Nevienā ieteicēja mēģinājumā neieguva soļu virkni līdz mērķim ar pievienotu punktu. Zemāk 15 sekunžu robeža piemērota saglabātajiem laikiem, atņemot ielādes ilgumu. [Plāns](benchmark-manifest.json) · [Arhīva kopsavilkums](README.md)

| Ieteicējs | Pilnā kopa pie 30 s robežas | Riņķa līniju kopa pie 30 s robežas | Pilnā kopa beidzās ≤15 s | Riņķa līniju kopa beidzās ≤15 s |
|---|---:|---:|---:|---:|
| Heiristikas | 20/20 | 16/18 | 0 | 2 |
| Geo-LM mini | 18/19 | 14/18 | 1 | 2 |
| SmolLM2-360M-Instruct | 17/19 | 13/18 | 1 | 4 |
| Qwen3-0.6B-Base | 15/19 | 11/18 | 3 | 7 |
| Qwen2.5-1.5B-Instruct | 18/19 | 16/18 | 1 | 2 |
| GenesisGeo | 18/19 | 15/18 | 1 | 2 |
| **Kopā** | **106/115** | **85/108** | **7** | **19** |

Abām likumu kopām novērtēja tās pašas 23 dedukcijas kontroles. Pilnajā kopā 30 sekunžu robežu sasniedza 15 kontroles, bet riņķa līniju kopā desmit. Visu sešu ieteicēju mērījumi abās kopās ir pieejami 18 vienādiem uzdevumiem ar nesekmīgu kontroli. No 108 šādiem salīdzinājumiem 85 sasniedza robežu abās kopās, 14 tikai pilnajā kopā un deviņi beidzās abās kopās pirms robežas. Qwen3 visbiežāk atgriezās pirms 30 sekundēm. Visos 11 šādos mēģinājumos ziņots, ka nav izmantojamu priekšlikumu. No 26 ieteicēju mēģinājumiem, kuri pēc ielādes beidzās 15 sekundēs, 11 saglabāts vismaz viens atkārtots dedukcijas izsaukums kandidāta pārbaudei. Ieskaitot ielādi, 15 sekundēs atgriezās pieci no 223 mēģinājumiem. [Pilnās kopas dati](full-snapshot.json) · [Riņķa līniju kopas dati](circles-snapshot.json)

**Meklēšanas secība ierobežo priekšlikumu pārbaudi.** Pēc ielādes ieteicēja režīms vispirms pabeidz dedukcijas izsaukumu ar sākotnējiem punktiem. 162 no 223 ieteicēju mēģinājumiem bija piesaistīti 27 nesekmīgām kontrolēm, kuru meklēšana pēc ielādes ilga vairāk par 15 sekundēm. Neviens no šiem 162 mēģinājumiem neatgriezās 15 sekundēs. 158 sasniedza 30 sekunžu robežu, un četros atgrieztajos mēģinājumos ziņots, ka nav izmantojamu priekšlikumu. Pārtrauktā procesa rindā fāžu laiki un rīku izsaukumu skaits nebija pieejams. Pilnās kopas uzdevumam `GDD_FULL_61-80_69` kontrole atgrieza izvedumu pēc 18,589 sekundēm, tāpēc ieteicēju režīmi tam netika palaisti. [Meklēšanas secība izmantotajā versijā](https://github.com/Sweeeeeeeee/zpd/blob/678137aebd488782e04ba09b98388022bbe6f333/pipeline/search.py) · [Atlases reģistrs](benchmark-manifest.json)

**Nākamais salīdzinājums.** Vienas un tās pašas ievades pārbaudīt divos režīmos ar kopēju 15 sekunžu meklēšanas robežu pēc ielādes. Kontrolei visu laiku atvēlēt dedukcijai. Režīmā ar ieteicēju iepriekš fiksēt īsāku sākotnējās dedukcijas posmu, lai atlicinātu laiku priekšlikumiem un kandidātu pārbaudei. Katram posmam saglabāt sākuma un beigu laiku, arī pārtraucot procesu. Ielādi mērīt atsevišķi, ja mērķis ir arī 15 sekunžu gaidīšanas laiks lietotājam. Šāds pāru mērījums parādītu, kuriem uzdevumiem papildu punkts palīdz fiksētajā laikā un kuriem labāk izmantot visu laiku dedukcijai.

Skaitļus var atjaunot no publicētajām datnēm ar Python standarta bibliotēku.

```sh
python results/compare-cloud/dec09-t4-continuation/audit.py
```
