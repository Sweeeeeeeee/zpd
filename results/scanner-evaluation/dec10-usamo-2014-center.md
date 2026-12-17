# USAMO 2014. gada 5. uzdevuma rādiusa pieraksts

Avotā $H$ ir $ABC$ ortocentrs, $P$ ir $AHC$ apvilktās riņķa līnijas otrais krustpunkts ar leņķa $BAC$ iekšējo bisektrisi, $X$ ir $APB$ apvilktās riņķa līnijas centrs un $Y$ ir $APC$ ortocentrs. Secinājums prasa $|XY|=R_{ABC}$. Ievades skice lieto `o2 = circle o2 a b c` un mērķi `cong o2 a x y`. [Olimpiādes uzdevumu lapa](https://f.hubspotusercontent30.net/hubfs/981338/Math%20Competition%20Problems_PDFS/2014USAMO_Day2.pdf#page=1) · [Ievades reģistrs](ievadu-parbaude.json)

## Ko meklētājs iegūst no centra

Katram nekolineāram $ABC$ ir tieši viens apvilktās riņķa līnijas centrs $O_2$, un $R_{ABC}=|O_2A|$. Tāpēc centra definīcija un `cong o2 a x y` kopā izsaka avota vienādību. Newclid saņem arī astoto sākuma punktu un premisu `circle o2 a b c`, no kuras iegūst $O_2A=O_2B=O_2C$. Šīs vienādības ir pieejamas dedukcijai. Palīgpunktu meklētājs iekļauj $O_2$ kandidātu veidošanā un ņem vērā tā piederību mērķim, kārtojot kandidātus. Tāpēc abiem režīmiem ir vienāda paplašināta ievade, un to salīdzinājums attiecas uz nosacījumu, ka centrs jau dots. [Newclid centra predikāts](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/predicates/circumcenter.py) · [Palīgpunktu meklētājs](../../pipeline/tools.py)

## Līdzvērtīgs mērķis ar avotā dotajiem punktiem

Apzīmē $U=|AB|^2$, $V=|AC|^2$, $W=|BC|^2$, $L=|XY|^2$ un $D=\det(B-A,C-A)$. No paplašinātās sinusu teorēmas $R_{ABC}=|BC|/(2\sin\angle BAC)$, bet $\sin^2\angle BAC=D^2/(UV)$. Tā kā $ABC$ ir nedeģenerēts, $D^2>0$. Tātad avota mērķis ir līdzvērtīgs vienādojumam

$$4D^2L=UVW.$$

Pēc skalārā reizinājuma identitātes $4D^2=4UV-(U+V-W)^2$. Tādējādi mērķi var izteikt arī tikai ar nogriežņu garumu kvadrātiem.

$$\bigl(4UV-(U+V-W)^2\bigr)L=UVW.$$

Pārnesot vienu pusi uz otru, izteiksmes zīme sakrīt ar $|XY|-R_{ABC}$ zīmi. Vienādojums ir piemērots neatkarīgai pārbaudei. Pašreizējā skenera mērķu sarakstā šāds reizinājumu vienādojums nav pieejams, un lietotajā Newclid versijā `lequation` ielāde kā predikāts atgriež `NotImplementedError`. [Skenera mērķu sintakse](../../bench/scanner_solver.py) · [Newclid predikātu ielāde](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/predicates/__init__.py#L244-L247)

## Bisektrises stars un taisne

Skices `angle_bisector` veido iekšējās bisektrises taisni. Reģistra atsevišķā pārbaude `internal_bisector` atlasa staru no $A$. Atšķirība ietekmē derīgo figūru kopu. Izvēlas $A=(0,0)$, $C=(1,0)$, $B=(u,v)$ un $r=|AB|>0$. Ja $v\ne0$ un $AHC$ nosaka riņķa līniju, tad $H=(u,u(1-u)/v)$. Iekšējā stara virziens ir $(r+u,v)$. Ievietojot $P=t(r+u,v)$ riņķa līnijas vienādojumā $x^2+y^2=x+(H_y-v)y$, otrajam krustpunktam iegūst

$$t=\frac{r+2u-r^2}{2r(r+u)}.$$

Saucējs ir pozitīvs, un skaitītājs var būt negatīvs. Ja $B=(9/5,12/5)$, tad $P=(-2/5,-1/5)$ ir otrs krustpunkts bisektrises taisnē aiz $A$. Tieša aprēķina rezultātā $X=(-19/10,33/10)$, $Y=(-2/5,14/5)$, bet $O_2=(1/2,3/2)$. Iegūst $|XY|^2=|O_2A|^2=5/2$. Līdz ar to šis piemērs der taisnes interpretācijai, savukārt pašreizējā stara pārbaude to noraida jau pēc novietojuma.

Robežgadījumā ar $B=(9/25,12/25)$ trijstūris ir taisnleņķa pie $B$. Iekšējais stars dod $P=(4/5,2/5)$, turklāt $H=B$, $Y=P$ un $X=O_2=(1/2,0)$. Šajā gadījumā $|XY|=R_{ABC}=1/2$. Zīmētājs noraida atsevišķi nosauktu punktu sakritības, kuras šis avots pieļauj. [Newclid tuvuma pārbaude](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/distances.py#L13-L37)

## Priekšpārbaude un lēmums pirms mērījuma

Ar sēklām 0–31 un līdz 32 zīmēšanas mēģinājumiem katrai sēklai izvēlējās figūru pēc novietojuma, pēc tam skaitliski novērtēja $4D^2L=UVW$. Stara atlasē visi 32 zīmējumi atbilda šim mērķim. Taisnes atlasē tas izpildījās visos 32 zīmējumos. No tiem 19 zīmējumos $P$ atradās uz stara un 13 uz bisektrises taisnes aiz $A$. Abās atlasēs septiņu avota punktu koordinātas sakrita skicēs ar centra konstrukciju un skicēs bez tās. Priekšpārbaude aptvēra figūras izveidi un mērķa skaitlisko pārbaudi. [Figūras atlase](../../bench/scanner_source_drawing.py)

Pirms pāru mērījuma jāfiksē, vai izteikti prasīto rādiusu drīkst attēlot ar meklētājam pieejamu definētu centru. Ja drīkst, abiem režīmiem dod to pašu centru un rezultātu apraksta kā salīdzinājumu ar jau pieejamu $O_2$. Ja atļauti tikai avota nosauktie punkti, mērījumu šim uzdevumam ļauj sākt skenera atbalsts līdzvērtīgam centra neatkarīgam mērķim. Jāfiksē arī bisektrises interpretācija, sakritušo punktu gadījumu aptvērums un abu režīmu vienādas ievades kontrolsumma.
