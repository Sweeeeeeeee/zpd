# Ģeometrijas secinājumu likumi

Komanda `python -m ddar.list_rules` nolasa uzstādītās Newclid pakotnes likumu definīcijas un atjauno šo tabulu. Likumu identifikatori, nosaukumi un simboliskais pieraksts saglabāti avota formā, lai tos varētu atrast izdrukātajos pierādījumos.

Lai izlasītu vienu rindu, vispirms apskata nosacījumus pa kreisi no `=>`, tad secinājumus pa labi. Piemēram, `r03` izmanto četru punktu atrašanos uz vienas riņķa līnijas, lai secinātu ievilktu leņķu vienādību. [Likumu kopu izvēle skenerī](domains.md)

| Kas noteikts | Kur to atrast |
|---|---|
| Priekšnosacījumi un secinājumi | `newclid/all_rules.py`, katram likumam atsevišķs objekts `Rule`. |
| Noklusējuma kopa | `DEFAULT_RULES` tajā pašā modulī. |
| Yuclid likumi | Iebūvēti izpildprogrammā. To identifikatorus uzskaita `YUCLID_RULES` modulī `py_yuclid/yuclid_adapter.py`. |
| Pētījumā izvēlētie likumi | Lauki `enabled_rules` un `disabled_rules` [konfigurācijās](../ddar/configs/). |

Identifikatori `r00`–`r42` nāk no AlphaGeometry, vēlākos pievienoja Newclid. Identifikatori `r32`, `r33` un `r38`–`r40` avota pakotnē vairs netiek izmantoti.

Pavisam ir 87 likumi, Python noklusējuma kopā ir 58, Yuclid kopā — 37.

| Identifikators | Nosaukums Newclid pakotnē | Noklusējuma kopā | Yuclid kopā | Priekšnosacījumi => secinājumi |
|---|---|---|---|---|
| r00 | Perpendiculars give parallel |  |  | `perp A B C D, perp C D E F, ncoll A B E => para A B E F` |
| r01 | Definition of cyclic |  |  | `cong O A O B, cong O B O C, cong O C O D => cyclic A B C D` |
| r02 | Parallel from inclination |  |  | `eqangle A B P Q C D P Q => para A B C D` |
| r03 | Arc determines internal angles | jā | jā | `cyclic A B P Q => eqangle P A P B Q A Q B, eqangle A Q A P B Q B P, eqangle A B B Q A P P Q, eqangle A B A P Q B Q P` |
| r04 | Congruent angles are in a cyclic | jā | jā | `eqangle P A P B Q A Q B, ncoll P Q A B => cyclic A B P Q` |
| r05 | Same arc same chord |  |  | `cyclic A B C P Q R, eqangle C A C B R P R Q => cong A B P Q` |
| r06 | Base of half triangle |  |  | `midp E A B, midp F A C => para E F B C` |
| r07 | Thales Theorem I | jā |  | `para A B C D, coll O A C, coll O B D, ncoll O A B => simtri O A B O C D, eqratio O A C A O B B D, eqratio O C A C O D B D` |
| r08 | Right triangles common angle I |  |  | `perp A B C D, perp E F G H, npara A B E F => eqangle A B E F C D G H` |
| r09 | Sum of angles of a triangle |  |  | `eqangle A B C D M N P Q, eqangle C D E F P Q R U, npara A B E F => eqangle A B E F M N R U` |
| r10 | Ratio cancellation |  |  | `eqratio A B C D M N P Q, eqratio C D E F P Q R U => eqratio A B E F M N R U` |
| r11 | Bisector theorem I | jā | jā | `eqratio D B D C A B A C, coll D B C, ncoll A B C => eqangle A B A D A D A C` |
| r12 | Bisector theorem II | jā | jā | `eqangle A B A D A D A C, coll D B C, ncoll A B C => eqratio D B D C A B A C` |
| r13 | Isosceles triangle equal angles |  | jā | `cong O A O B, ncoll O A B => eqangle O A A B A B O B` |
| r14 | Equal base angles imply isosceles |  | jā | `eqangle A O A B B A B O, ncoll O A B => cong O A O B` |
| r15 | Arc determines inscribed angles (tangent) |  |  | `circle O A B C, perp O A A X => eqangle A X A B C A C B` |
| r16 | Same arc giving tangent |  |  | `circle O A B C, eqangle A X A B C A C B => perp O A A X` |
| r17 | Central angle vs inscribed angle I |  |  | `circle O A B C, midp M B C => eqangle A B A C O B O M` |
| r18 | Central angle vs inscribed angle II |  |  | `circle O A B C, coll M B C, eqangle A B A C O B O M => midp M B C` |
| r19 | Hypotenuse is diameter | jā | jā | `perp A B B C, midp M A C => cong A M B M` |
| r20 | Diameter is hypotenuse | jā |  | `circle O A B C, coll O A C => perp A B B C` |
| r21 | Cyclic trapezoid |  |  | `cyclic A B C D, para A B C D => eqangle A D C D C D C B` |
| r22 | Bisector construction |  |  | `midp M A B, perp O M A B => cong O A O B` |
| r23 | Bisector is perpendicular |  |  | `cong A P B P, cong A Q B Q => perp A B P Q` |
| r24 | Cyclic kite |  |  | `cong A P B P, cong A Q B Q, cyclic A B P Q => perp P A A Q` |
| r25 | Diagonals of parallelogram I | jā |  | `midp M A B, midp M C D => para A C B D` |
| r26 | Diagonals of parallelogram II | jā |  | `midp M A B, para A C B D, para A D B C, ncoll A B C => midp M C D` |
| r27 | Thales theorem II | jā |  | `eqratio O A A C O B B D, coll O A C, coll O B D, ncoll A B C, sameside A O C B O D => para A B C D` |
| r28 | Overlapping parallels | jā | jā | `para A B A C => coll A B C` |
| r29 | Midpoint is an eqratio |  |  | `midp M A B, midp N C D => eqratio M A A B N C C D` |
| r30 | Right triangles common angle II |  |  | `eqangle A B P Q C D U V, perp P Q U V => perp A B C D` |
| r31 | Denominator cancelling |  |  | `eqratio A B P Q C D U V, cong P Q U V => cong A B C D` |
| r34 | AA Similarity of triangles (Direct) | jā | jā | `eqangle B A B C Q P Q R, eqangle C A C B R P R Q, ncoll A B C, sameclock A B C P Q R, diff A B C, diff P Q R => simtri A B C P Q R` |
| r35 | AA Similarity of triangles (Reverse) | jā | jā | `eqangle B A B C Q R Q P, eqangle C A C B R Q R P, ncoll A B C, sameclock A B C P R Q, diff A B C, diff P Q R => simtrir A B C P Q R` |
| r36 | ASA Congruence of triangles (Direct) | jā |  | `eqangle B A B C Q P Q R, eqangle C A C B R P R Q, ncoll A B C, cong A B P Q, sameclock A B C P Q R, diff A B C, diff P Q R => contri A B C P Q R` |
| r37 | ASA Congruence of triangles (Reverse) | jā |  | `eqangle B A B C Q R Q P, eqangle C A C B R Q R P, ncoll A B C, cong A B P Q, sameclock A B C P R Q, diff A B C, diff P Q R => contrir A B C P Q R` |
| r41 | Thales theorem III | jā | jā | `para A B C D, coll M A D, coll N B C, eqratio M A M D N B N C, sameside M A D N B C => para M N A B` |
| r42 | Thales theorem IV | jā | jā | `para A B C D, coll M A D, coll N B C, para M N A B, ncoll A B C => eqratio M A M D N B N C` |
| r43 | Orthocenter theorem | jā | jā | `perp A B C D, perp A C B D, ncoll A B C => perp A D B C` |
| r44 | Pappus's theorem | jā |  | `coll A B C, coll P Q R, coll X A Q, coll X P B, coll Y A R, coll Y P C, coll Z B R, coll Z C Q => coll X Y Z` |
| r45 | Simson's line theorem |  |  | `cyclic A B C P, coll A L C, perp P L A C, coll M B C, perp P M B C, coll N A B, perp P N A B => coll L M N` |
| r46 | Incenter theorem | jā | jā | `eqangle A B A X A X A C, eqangle B A B X B X B C, ncoll A B C => eqangle C B C X C X C A` |
| r47 | Circumcenter theorem |  |  | `midp M A B, perp X M A B, midp N B C, perp X N B C, midp P C A => perp X P C A` |
| r48 | Centroid theorem |  |  | `midp M A B, coll M X C, midp N B C, coll N X A, midp P C A => coll X P B` |
| r49 | Recognize center of circle (cyclic) | jā | jā | `circle O A B C, cyclic A B C D => cong O A O D` |
| r50 | Recognize center of cyclic (cong) | jā | jā | `cyclic A B C D, cong O A O B, cong O C O D, npara A B C D => cong O A O C` |
| r51 | Midpoint splits in two | jā | jā | `midp M A B => rconst M A A B 1/2` |
| r52 | Properties of similar triangles (Direct) | jā | jā | `simtri A B C P Q R, diff A B C, diff P Q R => eqangle B A B C Q P Q R, eqangle A B A C P Q P R, eqangle A C B C P R Q R, eqratio B A B C Q P Q R, eqratio B C A C Q R P R` |
| r53 | Properties of similar triangles (Reverse) | jā | jā | `simtrir A B C P Q R, diff A B C, diff P Q R => eqangle B A B C Q R Q P, eqangle A B A C P R P Q, eqangle A C B C Q R P R, eqratio B A B C Q P Q R, eqratio B C A C Q R P R` |
| r54 | Definition of midpoint | jā | jā | `cong M A M B, coll M A B => midp M A B` |
| r55 | Properties of midpoint (cong) |  | jā | `midp M A B => cong M A M B` |
| r56 | Properties of midpoint (coll) | jā | jā | `midp M A B => coll M A B` |
| r57 | Pythagoras theorem | izslēgts |  | `PythagoreanPremises A B C => PythagoreanConclusions A B C` |
| r58 | Same chord same arc I | jā |  | `cyclic A B C P Q R, cong A B P Q, nperp A C B C, sameclock C A B R P Q, sameside C A B R P Q => eqangle C A C B R P R Q` |
| r59 | Same chord same arc II | jā |  | `cyclic A B C P Q R, cong A B P Q, nperp A C B C, sameclock C B A R P Q, nsameside C B A R P Q => eqangle C A C B R P R Q` |
| r60 | SSS Similarity of triangles (Direct) | jā | jā | `eqratio B A B C Q P Q R, eqratio C A C B R P R Q, ncoll A B C, sameclock A B C P Q R, diff A B C, diff P Q R => simtri A B C P Q R` |
| r61 | SSS Similarity of triangles (Reverse) | jā | jā | `eqratio B A B C Q P Q R, eqratio C A C B R P R Q, ncoll A B C, sameclock A B C P R Q, diff A B C, diff P Q R => simtrir A B C P Q R` |
| r62 | SAS Similarity of triangles (Direct) | jā | jā | `eqratio B A B C Q P Q R, eqangle B A B C Q P Q R, ncoll A B C, sameclock A B C P Q R, diff A B C, diff P Q R => simtri A B C P Q R` |
| r63 | SAS Similarity of triangles (Reverse) | jā | jā | `eqratio B A B C Q P Q R, eqangle B A B C Q R Q P, ncoll A B C, sameclock A B C P R Q, diff A B C, diff P Q R => simtrir A B C P Q R` |
| r64 | SSS Congruence of triangles (Direct) | jā |  | `cong A B P Q, cong B C Q R, cong C A R P, ncoll A B C, sameclock A B C P Q R, diff A B C, diff P Q R => contri A B C P Q R` |
| r65 | SSS Congruence of triangles (Reverse) | jā |  | `cong A B P Q, cong B C Q R, cong C A R P, ncoll A B C, sameclock A B C P R Q, diff A B C, diff P Q R => contrir A B C P Q R` |
| r66 | SAS Congruence of triangles (Direct) | jā |  | `cong A B P Q, cong B C Q R, eqangle B A B C Q P Q R, ncoll A B C, sameclock A B C P Q R, diff A B C, diff P Q R => contri A B C P Q R` |
| r67 | SAS Congruence of triangles (Reverse) | jā |  | `cong A B P Q, cong B C Q R, eqangle B A B C Q R Q P, ncoll A B C, sameclock A B C P R Q, diff A B C, diff P Q R => contrir A B C P Q R` |
| r68 | Similarity without scaling (Direct) | jā | jā | `eqratio B A B C Q P Q R, eqratio C A C B R P R Q, ncoll A B C, cong A B P Q, sameclock A B C P Q R, diff A B C, diff P Q R => contri A B C P Q R` |
| r69 | Similarity without scaling (Reverse) | jā | jā | `eqratio B A B C Q P Q R, eqratio C A C B R P R Q, ncoll A B C, cong A B P Q, sameclock A B C P R Q, diff A B C, diff P Q R => contrir A B C P Q R` |
| r70 | Projective harmonic conjugate | jā |  | `coll A L M, coll A K N, coll B K M, coll B L N, coll C M N, coll D K L, coll A B C D => eqratio A C A D B C B D` |
| r71 | Resolution of ratios | jā | jā | `eqratio A B A C D E D F, coll A B C, coll D E F, sameside A B C D E F => eqratio A B B C D E E F` |
| r72 | Disassembling a circle |  | jā | `circle O A B C => cong O A O B, cong O B O C` |
| r73 | Definition of circle |  | jā | `cong O A O B, cong O B O C => circle O A B C` |
| r74 | Intersection of angle bisector and perpendicular bisector | jā | jā | `eqangle C A C D C D C B, cong D A D B, ncoll A B C D, nperp A B C D => cyclic A B C D` |
| r76 | Locate midpoint of hypotenuse |  |  | `cong A M B M, coll B M C, perp A B A C => midp M B C` |
| r77 | Properties of congruent triangles (Direct) | jā | jā | `contri A B C P Q R => simtri A B C P Q R, cong A B P Q` |
| r78 | Properties of congruent triangles (Reverse) | jā | jā | `contrir A B C P Q R => simtrir A B C P Q R, cong A B P Q` |
| r79 | Divide congruence equation by segment | jā |  | `cong A B C D, diff X Y, diff A B, diff C D => eqratio A B X Y C D X Y` |
| r80 | Same chord same arc III | jā | jā | `cyclic A B P Q, cong A B P Q, npara A P B Q => eqangle P A P B P B Q B` |
| r81 | Same chord same arc IV | jā |  | `cyclic A B P Q, cong A B P Q, sameclock A P B A P Q => eqangle P A P B Q B P B` |
| r82 | Parallel from collinear | jā | jā | `coll A B C => para A B B C, para A B A C` |
| r83 | Betweeness condition I | jā |  | `coll A B C, obtuse_angle A B C => lequation 1/1 A B 1/1 B C -1/1 A C 0` |
| r84 | Betweeness condition II | jā |  | `lequation 1/1 A B 1/1 B C -1/1 A C 0 => coll A B C` |
| r85 | Generalized Pythagorean theorem I | jā |  | `perp A B C D => lequation 1/1 A C * A C 1/1 B D * B D -1/1 A D * A D -1/1 B C * B C 0` |
| r86 | Generalized Pythagorean theorem II | jā |  | `lequation 1/1 A C * A C 1/1 B D * B D -1/1 A D * A D -1/1 B C * B C 0, ncoll A B C => perp A B C D` |
| r87 | Characterization of circumcenter I | jā |  | `cong O A O C, aequation 1/1 A B B C 1/1 C A A O 90o => circle O A B C` |
| r88 | Characterization of circumcenter II | jā |  | `circle O A B C => aequation 1/1 A B B C 1/1 C A A O 90o` |
| r89 | Length of a median of a triangle | jā |  | `midp M A B, ncoll A B C => lequation 2/1 A M * A M -2/1 B C * B C -2/1 A C * A C 1/1 A B * A B 0` |
| r90 | Parallelogram law | jā |  | `para A B C D, para A D B C, ncoll A B C => lequation 2/1 A B * A B 2/1 B C * B C -1/1 A C * A C -1/1 B D * B D 0` |
| r91 | Equal angles in an isosceles trapezoid | jā | jā | `cong A B C D, para A D B C, npara A B C D => eqangle C A C B B C B D` |
| r92 | Any diameter of a circle crosses the center | jā |  | `midp O A B, circle O A B C, cyclic A B C D, cong A B C D => coll O C D` |
