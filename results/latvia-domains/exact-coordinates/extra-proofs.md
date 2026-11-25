# Further arguments for nine entries outside the coordinate checker

Each entry below lacked a proof in the original or repaired DD-AR scans and lay outside the restricted symbolic calculation. These are separate mathematical arguments. Throughout, points defining a line or a circle are distinct and intersections used by the formalization exist. Angles between lines are directed modulo $\pi$ unless stated otherwise. The arguments were matched to the frozen constructions. The benchmark count still records the actual DD-AR transcripts. [Machine selection and coverage](README.md)

## National 1985–86, additional round, grades 8–9, problem 2

Use complex coordinates with the circumcircle as the unit circle. Write $a,b,c,s$ for $A,B,C,S$. For a vertex $a$, let $a'$ be the second intersection of $AS$ with the circle and let $p_a$ be the orthogonal projection of $s$ onto $BC$. The chord through unit points $u,v$ has equation $z+uv\bar z=u+v$. Substituting $z=s$ in the chord through $a,a'$ gives the first formula below. Reflection of $s$ in $BC$, followed by taking the midpoint, gives the second.

$$a'=\frac{a-s}{a\bar s-1},\qquad p_a=\frac{s+b+c-bc\bar s}{2}.$$

Hence $a'-b'=(a-b)(|s|^2-1)/[(a\bar s-1)(b\bar s-1)]$, while $p_a-p_b=(b-a)(1-c\bar s)/2$. The quotient $(p_a-p_b)/(a'-b')$ equals $(a\bar s-1)(b\bar s-1)(c\bar s-1)/[2(|s|^2-1)]$, symmetric in the three vertices. All corresponding differences are therefore related by the same nonzero complex multiplier. This proves even the orientation-preserving similarity requested by the encoded predicate. The printed restriction that $S$ is inside the triangle ensures $|s|<1$. The same calculation applies to other defined, nondegenerate line intersections with $|s|\ne1$. [Frozen construction](../../../problems/latvia/geometry_translated/national/1985-86_36/extra/grade08-09/p2.txt) · [Source record](../../../problems/latvia/geometry/national/1985-86_36/extra/grade08-09/p2.md)

## National 1992–93, additional round, grade 11, problem 1

Write $a=BC$, $b=CA$, $c=AB$, $\alpha=\angle BAC$ and $s=(a+b+c)/2$. Reflecting $C$ in $BI$ puts $D$ on ray $BA$ at distance $a$ from $B$. Likewise $E$ is on ray $CA$ at distance $a$ from $C$. The vectors $AD$ and $AE$ are signed multiples $c-a$ and $b-a$ of the unit vectors along $AB$ and $AC$. Subtracting the cosine-rule expression for $a^2$ from that for $DE^2$ gives

$$DE^2-a^2=-2a(b+c-a)(1-\cos\alpha)=-4ar\sin\alpha,$$

where $r=(s-a)\tan(\alpha/2)$ is the inradius. The radius of the circumcircle of $ADE$ is $DE/(2\sin\alpha)$, also when an extension of a ray reverses the angle. Since $R=a/(2\sin\alpha)$, its squared radius is $R^2-2Rr=OI^2$ by Euler’s circumcenter–incenter formula. Both sides of the requested equality are nonnegative. This also checks the signed-length cases admitted by the construction when the printed side ordering is relaxed, provided $A,D,E$ still determine a circle. [Frozen construction](../../../problems/latvia/geometry_translated/national/1992-93_43/extra/grade11/p1.txt) · [Source record](../../../problems/latvia/geometry/national/1992-93_43/extra/grade11/p1.md)

## National 1992–93, grade 10, problem 4

The lines $PQ$ and $MN$ are the altitudes from $B$ and $C$. Write their intersection as $H$. The power of $H$ to the circle with diameter $AC$ is $(H-A)\cdot(H-C)$. Its power to the circle with diameter $AB$ is $(H-A)\cdot(H-B)$. The difference is $(H-A)\cdot(B-C)=0$ by the third altitude. Thus the directed products $HP\,HQ$ and $HM\,HN$ coincide. The converse of the intersecting-chords theorem places $P,Q,M,N$ on one circle whenever they define a quadrilateral. Interchanging either pair of chord endpoints preserves the argument. [Frozen construction](../../../problems/latvia/geometry_translated/national/1992-93_43/grade10/p4.txt) · [Source record](../../../problems/latvia/geometry/national/1992-93_43/grade10/p4.md)

## National 1998–99, grade 9, problem 2

Normalize $A=0$, $B=1$, $C=\omega$ in the complex plane, where $\omega=e^{i\pi/3}$, and write $M=m$ on the real axis. The specified orientation of $CMN$ gives $N=\omega+\omega(m-\omega)$. Since $\omega^2=\omega-1$, this is $N=1+m\omega$. Thus $N-B=m(C-A)$, proving the parallelism. Complex conjugation covers the reflected orientation of the whole figure. For $0<m<1$ this picks the branch on the stated side of $CM$. The two directed angle constructions select this rotation in the stored translation. [Frozen construction](../../../problems/latvia/geometry_translated/national/1998-99_49/grade09/p2.txt) · [Source record](../../../problems/latvia/geometry/national/1998-99_49/grade09/p2.md)

## National 1998–99, grade 12, problem 2

The line of centers reflects $A$ to $B$, so both circles pass through $A$ and $B$. On the common chord line, $M$ has equal powers to the two circles. In each circle the perpendicular to $O_iM$ through $M$ cuts out a chord bisected by $M$. Its half-length squared is $O_iA^2-O_iM^2$, the negative of that common power. The half-lengths agree, hence so do the chords. The encoded version permits $M$ on the whole line $AB$. Outside the segment the specified real chords need not exist. The identity applies to built, nondegenerate configurations. [Frozen construction](../../../problems/latvia/geometry_translated/national/1998-99_49/grade12/p2.txt) · [Earlier construction audit](../../latvia-audit/README.md#why-the-two-circle-construction-failed-most-often)

## National 2021–22, grade 11, problem 2

Use vectors with $O$ at the origin. Put $a=A$, $b=B$, $d=D$, $n=N$, so $|d|=|a|$. Since $M=(a+b)/2$, the first circle for $N$ gives $4|n|^2=|a+b|^2$. The second center is $d/2$ and its radius is $|b|/2$, giving $|2n-d|^2=|b|^2$. Eliminating $n\cdot d$ yields

$$4|n-d|^2=-4|n|^2+2|d|^2+2|b|^2=|a-b|^2.$$

As $C=2n-d$, the left side is $|C-D|^2$. This proves the goal for either real choice of the intersection $N$. [Frozen construction](../../../problems/latvia/geometry_translated/national/2021-22_72/grade11/p2.txt) · [Source record](../../../problems/latvia/geometry/national/2021-22_72/grade11/p2.md)

## Open 2008–09, grade 11, problem 4

Let $P,Q,R$ be the midpoints of $AD,BE,CF$. The construction gives $AB=DE$, $BC=EF$ and $CD=FA$. The midpoints $B_1$ of $BD$ and $E_1$ of $EA$ satisfy $B_1P=AB/2=DE/2=B_1Q$ and $E_1P=DE/2=AB/2=E_1Q$. Thus $B_1E_1$ is the perpendicular bisector of $PQ$. Similarly $A_1D_1$ is the perpendicular bisector of $PR$, and $C_1F_1$ bisects $QR$ perpendicularly. The first two meet at the already constructed $X$. Its equal distances to $P,Q,R$ put it on the third line. This identifies the three auxiliary midpoints in the organizer’s solution and why they are relevant to the existing formalization. For the broader frozen construction, coincident auxiliary midpoints also admit a check. The midpoint of each listed pair is the midpoint of its corresponding pair among $P,Q,R$. If all three auxiliary points coincide, all three given lines contain that point. If exactly two coincide, the two noncollapsed perpendicular bisectors coincide; either the target follows directly or the first two lines fail to determine a unique $X$. [Official solution, problem 11.4, p. 6](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2000-2010/36aol_atr.pdf#page=6) · [Frozen construction](../../../problems/latvia/geometry_translated/open/2008-09_36/grade11/p4.txt)

## School 1993–94, grade 11, problem 1

The constructed line $BD$ is $BU$. The directed-angle construction of $CD$ gives $\angle(CD,CA)=\angle(BD,BA)$. Reversing both angles gives $\angle(BA,BD)=\angle(CA,CD)$. The converse of the inscribed-angle theorem shows that $A,B,C,D$ are concyclic. Angles subtending $BA$ from $C$ and $D$ therefore coincide modulo $\pi$, which is exactly the encoded goal. The printed convexity fixes the ordinary-angle interpretation. [Frozen construction](../../../problems/latvia/geometry_translated/school/1993-94_44/grade11/p1.txt) · [Source record](../../../problems/latvia/geometry/school/1993-94_44/grade11/p1.md)

## School 1999–2000, grade 9, problem 4

Place $A$ at the origin and $AI$ on the positive horizontal axis with $I=(d,0)$. Write $\theta=\tfrac12\angle A$ and $r=d\sin\theta$. The feet of $I$ on the two sides through $A$ are $M,K=(d\cos^2\theta,\,\pm d\cos\theta\sin\theta)$. Symmetry puts the incenter of $AMK$ at $(j,0)$, with $0<j<d\cos^2\theta$. Its distance to $AM$ is $j\sin\theta$, and its distance to $MK$ is $d\cos^2\theta-j$. Equality gives $j=d(1-\sin\theta)=d-r$. Hence its distance from $I$ equals $r$. The same calculation at $B$ and $C$ proves all three encoded congruences. [Frozen construction](../../../problems/latvia/geometry_translated/school/1999-00_50/grade09/p4.txt) · [Source record](../../../problems/latvia/geometry/school/1999-00_50/grade09/p4.md)
