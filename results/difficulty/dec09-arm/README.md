# Skenera atkārtojums uz ARM

SS2 datorā atkārtoja 12 iepriekš noteiktu Latvijas arhīva ierakstu dedukcijas mērījumu. Šajā izlasē pilnas soļu izdrukas abās ierīcēs ieguva tiem pašiem ierakstiem un ar tādām pašām soļu signatūrām. Pilnā kopa deva izdrukas diviem ierakstiem, riņķa līniju kopa trim un kopa bez daļas līdzības likumu diviem. Katrā mēģinājumā lietoja vienu procesora kodolu un atļāva 15 sekundes meklēšanai un 1024 MiB atmiņai. Abās ierīcēs sakrita 31 pārbaudītā skenera pirmkoda datnes kontrolsumma, teorēmu konfigurācija un Newclid 3.0.1 versija. Aparatūra un Python vides atšķīrās, tāpēc laiki netika apkopoti ar sākotnējo mērījumu. [Atlases noteikums](arm-design.json) · [Salīdzinājums ar sākotnējiem mērījumiem](summary.json)

Atkārtošanai uz katru datni `arm-lane0.txt` un `arm-lane1.txt` palaiž skeneri ar parametriem `--domain full circles no_similarity --ar all --policy deduction` un atsevišķu izvades datni. Saglabātie reģistri satur vides un pirmkoda kontrolsummas.
