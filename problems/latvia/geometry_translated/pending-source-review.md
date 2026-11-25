# Source review of the ten pending Latvian translations

Each case below is marked `review` in the [status register](status.csv). The A and B links open the saved proposals and their notes. The official statements and solutions come from the University of Latvia’s A. Liepa Correspondence Mathematics School archive. References to PDF pages use file page order. For two older contests, the archive distributes Word files. The references give the printed problem or solution number and the page in a local conversion.

Two printed goals differ from the corresponding official solutions. Two problems ask for both directions of an equivalence. The other six need either a different construction or an explicit decision on how much reasoning a formalization may supply. The [project review policy](REVIEW.md) governs decisions and the frozen study contains the 65 previously accepted entries.

## Source corrections

### 1979–80 national final, grade 9, problem 30.9

The statement names two squares, their shared vertex C and the midpoint M of BE. The printed goal says that CM is perpendicular to CD and half its length. The official worked solution instead proves that CM is perpendicular to DG and half the length of DG. Its diagram shows the two square labelings running in the same direction around their centers. [Official statement, p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1970-1980/30repol_uzd.pdf#page=2) · [Official solution and figure 30.2, p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1970-1980/30repol_atr.pdf#page=2)

Both translations implement the goal involving DG, introduce its midpoint to express the half-length and use the orientation in the solution diagram. A constructs all the original vertices. B omits the two unused vertices A and F. In each variant, all 32 goal-blind drawings satisfied both corrected relations. Zero satisfied either corresponding relation with CD. The review decision concerns accepting the solution-backed correction with the orientation made explicit. [Catalog statement](../geometry/national/1979-80_30/grade09/p4.md) · [A](_work/A/national/1979-80_30/grade09/p4.txt) · [B](_work/B/national/1979-80_30/grade09/p4.txt)

### 2001–02 open olympiad, grade 12, problem 12.3

The statement puts isosceles triangles AMB and BNC outside ABC, with their apex angles summing to 180°. It names K as the midpoint of AC and prints a right angle at N, ∠MNK. The official argument reflects M and N about K and proves that the resulting parallelogram is a rhombus. Its perpendicular diagonals meet at K, giving ∠MKN = 90°. [Official statement, grade 12, no. 3, Word p. 8](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2000-2010/29aol_uzd.doc) · [Official solution 12.3, Word p. 10, figure 19](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2000-2010/29aol_atr.doc)

Both translations encode the right angle at K. A uses a right-angle rotation of BM, while B uses the midpoint of AB to relate the base and apex angles. Neither imposes exterior placement. For each variant, all 32 drawings had the specified angle sum and a right angle at K. Six placed both apex points outside, and each of those six also failed the printed right-angle claim at N. The review decision concerns accepting the solution-backed correction with a documented exterior-placement relaxation, requiring an explicit outside construction, or keeping the item out of the study. [Catalog statement](../geometry/open/2001-02_29/grade12/p3.md) · [A](_work/A/open/2001-02_29/grade12/p3.txt) · [B](_work/B/open/2001-02_29/grade12/p3.txt)

## Both directions required by the source

### 2005–06 national final, official grade 11, problem 11.4

The left column of the official sheet puts the tangent-circle problem in grade 11. Grade 12 problem 4 asks about divisibility. In the geometry item, the tangents to ω at M and N meet at O. The goal equates two conditions: O is the circumcenter of CMN, and AB is a diameter of ω. The official solution proves each implication separately. The historical study ID ends in `grade12/p4`. [Official statement, p. 2, left column](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/56repol_uzd.pdf#page=2) · [Official solution 11.4, pp. 3–4](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/56repol_atr.pdf#page=3)

Both runnable lines start with the diameter and ask for OM = OC = ON. Each gives a converse proposal only in comments, and those proposals do not enforce the acute-triangle and side-membership hypotheses. In the runnable direction, each variant built 31 of 32 drawings. In two of the 31 the triangle was obtuse and M and N lay outside their stated sides, despite the use of `acute_triangle`. The review decision concerns explicit partial credit for the runnable direction, two separately verified constructions, or exclusion under a whole-problem criterion. Apply the official grade in source references. [Catalog statement](../geometry/national/2005-06_56/grade12/p4.md) · [A](_work/A/national/2005-06_56/grade12/p4.txt) · [B](_work/B/national/2005-06_56/grade12/p4.txt)

### 2005–06 regional round, grade 10, problem 10.4

The official statement equates the existence of the circumcircles of ABA₁B₁ and ACA₁C₁ with P being the orthocenter of ABC. Here P is inside the acute triangle and A₁, B₁ and C₁ lie on the respective rays through P and the opposite sides. The solution proves both directions. [Official statement, p. 6](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/ro_56_uzd.pdf#page=6) · [Official solution 10.4 and figures 6–7, p. 6](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/ro_56_atr.pdf#page=6)

A and B describe runnable forward directions in comments, with P given as the orthocenter. Neither supplies a runnable primary line. In the reverse direction, building the two circles through a freely chosen A₁ and intersecting them with the sides gives B₁ and C₁. It leaves concurrency of AA₁, BB₁ and CC₁ as a further constraint. Starting A₁ at the altitude foot would supply the conclusion in advance. The decision is whether to consider the documented one-direction exercise or require an encoding of both directions. [Catalog statement](../geometry/regional/2005-06_56/grade10/p4.md) · [A](_work/A/regional/2005-06_56/grade10/p4.txt) · [B](_work/B/regional/2005-06_56/grade10/p4.txt)

## Hypotheses needing a different construction

### 2024 Baltic Way team selection, day 2, problem 9

The official problem puts X and Y inside the acute triangle ABC and gives two supplementary-angle conditions and the equality CD + AY = BD + AX. It places M beyond X on ray BX at distance AC from X and N beyond Y on ray CY at distance AB from Y. The goal is AM = AN. The official proof relates the two distances by congruent right triangles and the Pythagorean theorem. [Official statement, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_2024_atlase_2_diena.pdf#page=1) · [Official solution 9, p. 10](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_2024_atlase_atrisinajumi.pdf#page=10)

A uses reflected circumcircles for the angle conditions and a chain of reflections and intersections for the lengths. The historical back-translation reversed the ray when reading `mirror x3 b x`, which reflects B in the point X. The two successfully built drawings, seeds 1 and 8 out of 12, produce the intended ray order at the tested tolerance. The project predicate accepts the encoded goal in both drawings. At seed 8, the angle BXM differs from 180° by about 8.3 × 10⁻⁶ radians and AM and AN differ by about 2.9 × 10⁻⁶ coordinate units. A does not explicitly constrain X and Y to the triangle interior. Its build count is below the protocol minimum of four. B records an unvalidated approach using circle intersections with branch choices left open. A faithful candidate needs better build coverage and a check of both interior and ray conditions. [Catalog statement](../geometry/tst/2024_bw/day2/p9.md) · [A](_work/A/tst/2024_bw/day2/p9.txt) · [B](_work/B/tst/2024_bw/day2/p9.txt) · [Archived 12-seed check](_work/checks/tst/2024_bw/day2/p9.A.json)

### 1990–91 national final, grade 11, problem 41.29

N, M and K are interior points of AB, BC and CA. AM, BK and CN concur, L is the point where the A-bisector reaches BC, and A, N, L, M and K lie on a circle. The goal is AM ⟂ BC. The official argument uses power of a point, the angle-bisector theorem and Ceva to establish perpendicularity. [Official statement, p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1990-2000/41repol_uzd.pdf#page=5) · [Official solution 41.29, pp. 10–11](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1990-2000/41repol_atr.pdf#page=10)

Neither variant gives a runnable line. With a circle through A and L, its intersections can define N, M and K. That leaves concurrency unencoded. A describes the converse as a separate exercise with the altitude given. B records the original implication in words and leaves concurrence to be encoded. The decision concerns a construction of concurrence without supplying perpendicularity, or an explicit change to the scope of the exercise. [Catalog statement](../geometry/national/1990-91_41/extra/grade11/p4.md) · [A](_work/A/national/1990-91_41/extra/grade11/p4.txt) · [B](_work/B/national/1990-91_41/extra/grade11/p4.txt)

### 2016–17 national final, grade 10, problem 10.3

ABCD is cyclic and its four side midpoints lie on a second circle. The goal is ∠ABD + ∠BDC = 90°. The official solution shows that the midpoint parallelogram is a rectangle, obtains AC ⟂ BD, and finishes by an inscribed-angle equality and a right triangle. [Official statement, p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2010-2020/vol_67_uzd.pdf#page=2) · [Official solution 10.3, pp. 3–4](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2010-2020/vol_67_uzd_atr.pdf#page=3)

Both variants decline a runnable construction and propose imposing AC ⟂ BD directly. This is equivalent to midpoint concyclicity for a nondegenerate quadrilateral, using the midsegment theorem and the cyclic-parallelogram condition. It supplies a substantial part of the official argument. The decision concerns whether to permit that preprocessing and how to encode the sum of ordinary angles without replacing it by the same diagonal perpendicularity. [Catalog statement](../geometry/national/2016-17_67/grade10/p3.md) · [A](_work/A/national/2016-17_67/grade10/p3.txt) · [B](_work/B/national/2016-17_67/grade10/p3.txt)

### 2009–10 national final, grade 11, problem 11.3

The source starts with acute ABC, altitude feet Q and P, the circle through A, P and Q, and its intersection T with the perpendicular from Q to AB. TB is tangent to that circle and AT = TB. The goal is AB = AC. The official solution derives QA = QB and a 45° angle before proving the target equality. [Official statement, p. 2, left column](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/60repol_uzd.pdf#page=2) · [Official solution 11.3 and figure 8, p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2000-2010/60repol_atr.pdf#page=5)

A declines a runnable line and describes a construction with an additional consequence of tangency supplied. B reconstructs the diagram backwards by placing Q on both the perpendicular bisector of AB and its diameter circle, then expressing tangency through an angle. The use of the bisector for Q is derivable because AT = TB and QT is perpendicular to AB, and it supplies the 45° intermediate result. Of B’s 32 built drawings, all satisfy AB = AC and 16 satisfy the source’s acute condition. The decision concerns allowing a backward construction that supplies part of the official solution and accepting the acute-condition relaxation, or requiring a construction that leaves the intermediate fact to deduction. [Catalog statement](../geometry/national/2009-10_60/grade11/p3.md) · [A](_work/A/national/2009-10_60/grade11/p3.txt) · [B](_work/B/national/2009-10_60/grade11/p3.txt)

### 2024–25 national final, grade 12, problem 12.2

Cyclic ABCD satisfies AB + CD = AD. Its internal bisectors at B and C must meet on the **side** AD. The worked solution uses the stated order around the circle and introduces a point on AD to represent the sum. [Official statement, p. 4](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_75_uzd_9_12_klase.pdf#page=4) · [Official solutions 12.2, p. 8](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_75_uzd_ATR_9_12_klase.pdf#page=8)

A uses a point strictly between A and D to encode the length sum, then constructs C from two circles. Its goal tests line membership. In 32 goal-blind drawings, the 18 drawings with convex A–B–C–D order put the bisector intersection on the segment AD. In the other 14 drawings, the intersection was even off line AD. B’s commented proposal leaves branch choices for both B and C and allows its splitting point anywhere on line AD. A construction must enforce the correct order and support the side claim before this case can be included as stated. [Catalog statement](../geometry/national/2024-25_75/grade12/p2.md) · [A](_work/A/national/2024-25_75/grade12/p2.txt) · [B](_work/B/national/2024-25_75/grade12/p2.txt)

### 1985–86 open olympiad, grade 7, problem 13.17

The source gives a convex hexagon ABCDEF with concurrent opposite-vertex diagonals and three pairs of parallel opposite sides. The goal says their intersection O is the center of symmetry, so O bisects AD, BE and CF. The official solution relates the three pairs of triangles by similarity. [Official statement 13.17, Word p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/1980-1990/amo13uzd.doc) · [Official solution 13.17, Word p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/1980-1990/amo13atr.doc)

A and B both describe a partial construction. It puts D on AO, uses DE ∥ AB and EF ∥ BC to place E and F on their respective diagonals, and leaves CD ∥ FA as a further constraint. Defining D, E and F as the reflections through O would already supply the three midpoint goals. The review decision concerns a way to impose the third parallelism independently or keeping the case outside the corpus. [Catalog statement](../geometry/open/1985-86_13/grade07/p2.md) · [A](_work/A/open/1985-86_13/grade07/p2.txt) · [B](_work/B/open/1985-86_13/grade07/p2.txt)

## Drawing check details

The coordinate checks used Newclid 3.0.1, Python 3.12.1 and `PYTHONHASHSEED=0`. Each trial built the archived setup with its goals stripped and one builder attempt at the specified seed. All new counts use seeds 0–31 except the Baltic Way check, which uses seeds 0–11. Angles were computed from dot products of the corresponding rays. Strict side membership used collinearity and a negative dot product of the two vectors to the endpoints. Interior tests used the signs of the three oriented edge products, and vertex order used the four consecutive turns. Absolute residual checks used 10⁻⁶ in the coordinate or angular units of the tested quantity. The sampled outcomes help locate encoding differences. A case with passing samples still needs a source-level argument that its setup and goals represent the intended problem. [Project numerical checker](../../../pipeline/check_figure.py) · [Translation protocol](../../../docs/translation_guide.md)

Run from the repository root in the recorded Python environment.

```sh
PYTHONHASHSEED=0 python -m bench.latvia.pending_drawings /tmp/zpd-pending-drawings.json
cmp /tmp/zpd-pending-drawings.json results/latvia-audit/pending-drawings.json
```

The records list the hash of each candidate file, its failed build seeds, the seeds satisfying each coordinate check and the separate encoded-goal outcomes. [Reproduction script](../../../bench/latvia/pending_drawings.py) · [Drawing records](../../../results/latvia-audit/pending-drawings.json)
