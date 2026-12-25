# JGEX salīdzinājuma turpinājums uz T4

Kaggle turpinājums atjaunoja visas 132 pirmā piegājiena mērījumu rindas ar sākotnējiem iestatījumiem un pievienoja 137 rindas. Arī turpinājumā pienāca laika robeža. Kopā saglabātas 46 dedukcijas kontroles no 72 paredzētajām un 223 ieteicēju mēģinājumi. Nevienā ieteicēja mēģinājumā pēc palīgpunkta pievienošanas neieguva soļu virkni līdz mērķim. Meklēšanas laika robežu sasniedza 191 ieteicēju mēģinājums. [Plāns un faktiskie mēģinājumi](benchmark-manifest.json) · [Arhīvu kontrolsummas un pārbaude](summary.json)

| Likumu kopa | Dedukcijas kontroles | Kontroles ar izvedumu | Nesekmīgas kontroles ar visu sešu ieteicēju mērījumiem | Ieteicēju mēģinājumi | Ieteicēju mēģinājumi pie laika robežas |
|---|---:|---:|---:|---:|---:|
| Pilnā | 23 no 36 | 3 | 19 | 115 | 106 |
| Riņķa līniju | 23 no 36 | 4 | 18 | 108 | 85 |

Pirms apkopošanas salīdzināja katra agrākā mēģinājuma saturu un abu arhīvu ieejas iestatījumus. Pārbaude aptver abus daļējos mērījumus. Modeļu salīdzinājumā 37 nesekmīgiem kontroles gadījumiem saglabāti visi seši ieteicēju mēģinājumi. Pārējiem plāna gadījumiem rezultāts vēl nav nosakāms. [Pilnās kopas rindas](full-snapshot.json) · [Riņķa līniju kopas rindas](circles-snapshot.json) · [Pirmais piegājiens](../dec09-t4-external/) · [Saglabātais audits](audit.py)
