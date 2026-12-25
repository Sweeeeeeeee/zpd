# Divu Medium arhitektūru atkārtojums uz T4

Kaggle apmācības versijā 2 pabeidza standarta Medium un Medium ar SwiGLU. Katrā variantā lietoja sēklu 2, vienu Tesla T4, FP32 un vienādu GenesisGeo dalījumu. Katrā no 10 000 svaru atjauninājumiem izmantoti 64 piemēri. Žurnālos reģistrētais apmācības ilgums bija 90,4 minūtes Medium un 92,7 minūtes Medium ar SwiGLU. PyTorch rezervētās CUDA atmiņas maksimums bija 932 un 952 MiB.

Abiem kontrolpunktiem pārbaudīti vieni un tie paši 1983 iepriekš atliktie piemēri. Parauga konstrukcija starp četriem ieteikumiem sakrita abiem modeļiem 1244 piemēros, tikai Medium 134 piemēros un tikai Medium ar SwiGLU 131 piemērā. 474 piemēros ar paraugu nesakrita neviens modelis. Šajā skrējienu pārī ieteikumu precizitāte bija līdzīga. [Žurnālu un testu kopsavilkums](summary.json) · [Pārotie iznākumi](matched-test-outcomes.json) · [Prezentācijas dalījums pa palīgpunktu grupām](../../difficulty/dec09-model-test/top-four-current.json)
