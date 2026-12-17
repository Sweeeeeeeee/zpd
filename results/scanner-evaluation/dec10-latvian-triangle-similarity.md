# Latvijas 57. olimpiādes trijstūru līdzības ievade

12. klases 4. uzdevumā divas riņķa līnijas krustojas punktos $A$ un $B$. Divas sekantes caur $B$ dod punktu secību $C,B,E$ un $D,B,F$. $C,D$ pieder pirmajai riņķa līnijai, $E,F$ otrajai. $M$ un $N$ ir attiecīgi $CE$ un $DF$ viduspunkti. Jāpierāda trijstūru $ACD$, $AEF$ un $AMN$ savstarpēja līdzība. [Olimpiādes uzdevumu lapa, 2. lpp.](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/57repol_uzd.pdf#page=2) · [Arhīva teksts](../../problems/latvia/all/national/2006-07_57/grade12/p4.md)

## Virsotņu atbilstība

Izvēlas kompleksās koordinātas $A=0$ un $B=1$. Abu riņķa līniju centru reālā daļa ir $1/2$, tāpēc centra koordinātu var rakstīt $o=1/2+ih$. Sekanti parametrizē ar $z=1+tu$, kur $t$ ir reāls skaitlis un $|u|=1$. Ievietojot šo izteiksmi vienādojumā $|z-o|^2=|1-o|^2$, otrajam krustpunktam iegūst $t=-2\operatorname{Re}((1-\overline o)u)$ un līdz ar to $z=o(1-u^2)$.

Ja $u,v$ ir abu sekanšu virzieni, apzīmē $s_u=1-u^2$, $s_v=1-v^2$ un $o_m=(o_1+o_2)/2$. Virsotņu koordinātas grupējas šādi.

| Trijstūris | Pirmā virsotne | Otrā virsotne | Trešā virsotne |
|---|---:|---:|---:|
| $ACD$ | $0$ | $o_1s_u$ | $o_1s_v$ |
| $AEF$ | $0$ | $o_2s_u$ | $o_2s_v$ |
| $AMN$ | $0$ | $o_ms_u$ | $o_ms_v$ |

Gan $o_2/o_1$, gan $o_m/o_1$ ir nenulles kompleksie skaitļi. Reizināšana ar katru no tiem ir tieša līdzība ar centru $A$. Tātad $C\leftrightarrow E\leftrightarrow M$ un $D\leftrightarrow F\leftrightarrow N$ ar vienādu orientāciju abos pāros. Pārējiem diviem trijstūriem līdzība seko pēc transitivitātes. Atbilstība der arī tad, ja visu figūru atspoguļo. [Newclid līdzības predikāti fiksētajā versijā](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/predicates/triangles_similar.py)

## Konstrukcijas robežgadījumi

Skicēs izmantoti avotā dotie punkti. `between` un `midpoint` nostiprina pirmā nogriežņa iekšējo dalījumu skicēs, kas sāk ar $CE$. Piederība otrajai sekantes taisnei viena pati pieļauj arī gadījumu, kur $D$ un $F$ ir vienā pusē no $B$. Tāpēc figūras atlase pārbauda abus nosacījumus `open_segment b c e` un `open_segment b d f` pirms mērķa pievienošanas.

Precīzos piemēros $A=(0,0)$, $B=(1,0)$ un abu riņķa līniju vienādojumi ir $x^2+y^2=x+y$ un $x^2+y^2=x-y$.

| Punkts | Avotam atbilstoša figūra ar $M=B$ | Taisnes un riņķa nosacījumiem atbilstoša figūra ar nepareizu $D,B,F$ secību |
|---|---:|---:|
| $C$ | $(1,1)$ | $(6/5,2/5)$ |
| $D$ | $(6/5,2/5)$ | $(3/5,-1/5)$ |
| $E$ | $(1,-1)$ | $(2/5,-6/5)$ |
| $F$ | $(2/5,-6/5)$ | $(-1/5,-3/5)$ |
| $M$ | $(1,0)$ | $(4/5,-2/5)$ |
| $N$ | $(4/5,-2/5)$ | $(1/5,-2/5)$ |

Pirmajā figūrā visu trīs trijstūru dubultlaukumi ar zīmi ir attiecīgi $-4/5,-4/5,-2/5$. Newclid zīmētājs noraida atsevišķi deklarētu $M$, kas sakrīt ar jau esošo $B$. Samainot sekantes, iegūst derīgu $N=B$ piemēru. Abi viduspunkti vienlaikus nevar sakrist ar $B$, jo vienādība $-\cos\theta+(h_1+h_2)\sin\theta=0$ viduspunkta parametrā nosaka vienu taisnes virzienu modulo $\pi$. Otrajā figūrā $\overrightarrow{BD}\cdot\overrightarrow{BF}=3/5>0$. Tātad avotā prasītās secības pārbaude ir nepieciešama figūras atlasei arī tad, ja līdzības mērķis skaitliski izpildās. [Newclid tuvuma pārbaude fiksētajā versijā](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/distances.py#L13-L37)

Robežgadījumu skices lieto jau esošo simbolu `b` viduspunkta vietā. Kopā ar parasto skici tās dod trīs konfigurācijas. Vairāku mērķu analīze pašlaik sagaida vienas grupas visiem mērķiem vienu sākuma figūru. Pirms šo trīs skiču izmantošanas pamatmērījumā jāvienojas, kā vērtēt vienu uzdevumu ar vairākiem sākuma zīmējumiem.

## Skaitliskā priekšpārbaude

Katrā skicē meklēja pirmo avotam atbilstošo figūru līdz 32 mēģinājumiem katrai sēklai no 0 līdz 31. Pēc atlases divus mērķus pārbaudīja uz vienas un tās pašas figūras. Katrā no 96 izvēlētajām figūrām skaitliski izpildījās abi tiešās līdzības mērķi. Parastajai skicei papildus pārbaudīja spoguļotās līdzības mērķus ar tām pašām virsotņu atbilstībām. Izvēlētās figūras sakrita, un neviens spoguļotais mērķis neizpildījās. Šī ir ievades priekšpārbaude bez deduktīvas meklēšanas.

| Skice | Figūras, kurās izpildījās abi tiešās līdzības mērķi | Izvēlētais mēģinājums ar sēklu 0 | Lielākais izvēlētais mēģinājums |
|---|---:|---:|---:|
| $M\ne B, N\ne B$ | 32/32 | 5 | 17 |
| $M=B$ | 32/32 | 3 | 10 |
| $N=B$ | 32/32 | 3 | 10 |

No repozitorija saknes projekta Python vidē atkārto priekšpārbaudi ar zemāk dotajām skicēm un mērķiem.

```python
from hashlib import sha256

from bench.scanner_placement_preflight import draw_case

case = "latvia/national/2006-07_57/grade12/p4"
branches = {
    "parastā": (
        "b c e = between b c e; a = free a; d = on_circum d a b c; "
        "f = on_line f b d, on_circum f a b e; m = midpoint m c e; n = midpoint n d f",
        "simtri a c d a m n",
    ),
    "M=B": (
        "c e = segment c e; b = midpoint b c e; a = free a; d = on_circum d a b c; "
        "f = on_line f b d, on_circum f a b e; n = midpoint n d f",
        "simtri a c d a b n",
    ),
    "N=B": (
        "d f = segment d f; b = midpoint b d f; a = free a; c = on_circum c a b d; "
        "e = on_line e b c, on_circum e a b f; m = midpoint m c e",
        "simtri a c d a m b",
    ),
}
checks = [
    ["noncollinear a b c", "A neatrodas uz pirmās sekantes."],
    ["noncollinear b c d", "Abas sekantes ir dažādas."],
    ["open_segment b c e", "B atrodas starp C un E."],
    ["open_segment b d f", "B atrodas starp D un F."],
]
for branch, (setup, midpoint_goal) in branches.items():
    goals = ["simtri a c d a e f", midpoint_goal]
    if branch == "parastā":
        goals += ["simtrir a c d a e f", "simtrir a c d a m n"]
    coordinates = []
    for goal in goals:
        draft = f"{setup} ? {goal}"
        row = {"revised_draft": draft, "placement_review": {
            "draft_sha256": sha256(draft.encode()).hexdigest(), "checks": checks,
        }}
        report = draw_case(case, row, range(32), attempt_limit=32)
        drawings = report["drawings"]
        outcome = "numeric_goal_failed" if goal.startswith("simtrir ") else "drawing_and_goal_passed"
        assert report["counts"] == {outcome: 32}
        attempts = [drawing["selected_attempt"] for drawing in drawings]
        coordinates.append([drawing["figure_sha256"] for drawing in drawings])
        print(branch, goal, report["counts"], attempts[0], max(attempts))
    assert all(figures == coordinates[0] for figures in coordinates)
```
