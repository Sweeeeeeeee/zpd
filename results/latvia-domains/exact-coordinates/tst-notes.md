# Three team-selection cases checked by hand

These manual arguments address three frozen inputs with no archived solver proof. They use the published statements and solutions, then check the points and branches chosen by the formalizations.

## 2022 Baltic Way selection, problem 9

The source takes $P=AB\cap CD$ and $Q=AD\cap BC$, with $A,B,C,D$ on one circle. The second intersection of that circle with $(APQ)$ is $R$, and the goal is that $CR$ pass through the midpoint $K$ of $PQ$. The official second solution introduces the second intersection of $CR$ with $(APQ)$ and proves a parallelogram. The same construction can be taken in the opposite order, which avoids assuming the existence of a second intersection on that line. [Official problem and both proofs, pp. 9–10](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_TST_2022_solutions.pdf#page=9) · [Frozen formalization](../../../problems/latvia/geometry_translated/tst/2022_bw/p9.txt)

Let $E=P+Q-C$, so $CPEQ$ is a parallelogram. This is the point described by the Newclid construction `e = parallelogram e p c q`. Write $\angle(l,m)$ for the directed angle from line $l$ to line $m$ modulo $180^\circ$. Since $EP\parallel CB$ and $EQ\parallel CD$,
$$
\angle(EP,EQ)=\angle(CB,CD)=\angle(AB,AD)=\angle(AP,AQ).
$$
The middle equality is the inscribed-angle theorem for chord $BD$. Thus $E$ is on $(APQ)$. For $E\ne R$, the inscribed-angle theorem on the two circles then gives
$$
\angle(RE,RA)=\angle(QE,QA)=\angle(DC,DA)=\angle(RC,RA).
$$
Therefore $RE$ and $RC$ are the same line. If $E=R$, the collinearity holds immediately. Since $C+E=P+Q$, $K$ lies on $CE=CR$. [Construction convention](../../../docs/translation_guide.md)

This route uses one auxiliary point beyond the frozen setup. The archived geometric heuristic offers midpoints, circumcentres and perpendicular feet, so a generic parallelogram completion is absent from that proposal list. [Proposer implementation](../../../pipeline/tools.py)

The argument allows either cyclic ordering because the angles are between unoriented lines modulo $180^\circ$. Distinct $A,B,C,D$ with finite $P,Q$ ensure $CP$ and $CQ$ are distinct, and the same holds for $AP,AQ$. The point $E$ cannot equal $P$ or $Q$ because $C$ is neither. It cannot equal $A$ because that would make $AP\parallel CQ$ through the shared point $B$ of the corresponding source lines, giving the impossible collinearity $A,B,C$. The proof needs $R\ne C$ for the line $CR$. This is a genuine nondegeneracy condition even with a convex source figure. For example, on the unit circle take $A=(0,1), B=(1,0), C=(3/5,-4/5), D=(-1,0)$. Then $P=(3,-2)$, $Q=(3,4)$, and $(APQ)$ has centre $(3,1)$ and radius $3$. Its second intersection with the unit circle is $C$, so $CR$ is undefined as a line. The frozen expression has two names at that coincidence. A valid distinct-point instance excludes it.

## 2023 Baltic Way selection, problem 12

The source places $K$ on the internal bisector at $A$ and $L\ne A$ on its intersections with $(ABC)$. Under the external-bisector tangency assumption the official solution constructs a rectangle and concludes tangency from its diagonals. In the frozen input, $T$ is the given tangency point and $X$ is the reflection of $M$ in the centre $O_1$ of $(KML)$. The two congruence goals say that $X$ lies on both circles. The following calculation verifies those exact goals and the intended bisector branch. [Official problem and proof, p. 17](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_atlase_2023_atr.pdf#page=17) · [Frozen formalization](../../../problems/latvia/geometry_translated/tst/2023_bw/p12.txt)

Normalize $B=(-1,0)$, $C=(1,0)$, $M=(0,0)$, and write $T=(u,v)$ with $u^2+v^2=1$. The line $TU$ has equation $ux+vy=1$. Reflection of $B$ gives $W=B+2(1+u)T$. The signed projection increment from $C$ to $W$ on $T$ is $T\cdot(W-C)=2$, so
$$
A=C+\frac{1-u}{2}(W-C)=\bigl(u(1+v^2),v^3\bigr).
$$
For $v\ne0$, the factor $(1-u)/2$ lies strictly between zero and one. Hence $A$ is between $C$ and $W$. Reflection in $TU$ sends ray $AB$ to ray $AW$, which is opposite to ray $AC$. The tangent is therefore the external bisector. The perpendicular through $A$ meets $BC$ at $K=(u,0)$, and $-1<u<1$ makes this the internal branch.

On the line $K+\lambda T$, the signed parameter of $A$ is $v^2$. The candidate $L=K-T=(0,-v)$ has parameter $-1$. Their product is $-v^2=u^2-1=(u+1)(u-1)$, the power of $K$ from its intersections $B,C$ with $(ABC)$. Thus $L$ is the second intersection on $AK$. The clause containing `on_line l a k, on_circum l a b c` describes the two loci. The identification here uses $L\ne A$ as in the statement.

Now $KM$ is horizontal and $ML$ vertical. Hence $O_1=(K+L)/2$, and the point reflection gives $X=K+L=(u,-v)$. This yields $MX=MB=1$ and $O_1X=O_1K=1/2$. The two circles are internally tangent at $X$, since their centres are $1/2$ apart and their radii are $1$ and $1/2$. When $v=0$, the construction starts at a diameter endpoint and collapses. When $u=0$, $K=M$ and $(KML)$ collapses. Both cases are outside the distinct-point nondegenerate setting.

## 2023 IMO selection, day 2, problem 5

The statement assumes a convex isosceles trapezoid $ABCD$, $AD\parallel BC$, and $AD>BC$. The frozen input uses the incentres of $ABC$ and $BCD$ to specify the internal bisectors, and its isosceles trapezoid sampler allows either base-length ordering. The official solution uses side–angle–side similarity after identifying equal lengths. The direction of the extended rays is needed to justify applying those angles to both base orderings. [Official problem and proof, p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2023_atlase_atr.pdf#page=5) · [Frozen formalization](../../../problems/latvia/geometry_translated/tst/2023_imo/day2/p5.txt) · [Trapezoid construction convention](../../../docs/translation_guide.md)

Let $s=BX>0$ and $t=CX>0$. The positivity follows because the internal $A$-bisector meets the interior of $BC$. At $B$, write $u,v$ for the unit vectors in directions $BC,BD$. The internal bisector is parallel to $u+v$, while $X=B+su$. The point $B-sv$ lies on $BD$ and differs from $X$ by $-s(u+v)$. By intersection uniqueness this is $E$. Thus $BE=BX$ and $E$ is on the ray from $B$ opposite $D$. Applying the same argument at $C$ to the unit vectors in directions $CB,CD$ gives $CF=CX$, with $F$ on the ray from $C$ opposite $D$.

The angle-bisector theorem gives
$$
\frac{AB}{AC}=\frac{BX}{CX}=\frac{BE}{CF}.
$$
The symmetric trapezoid is cyclic. The ordinary angles $\angle ABD$ and $\angle ACD$ are equal because $B,C$ are on the same side of chord $AD$. The two outward rays make $\angle ABE$ and $\angle ACF$ their respective supplements, so the included angles are equal too. Consequently $ABE$ and $ACF$ are similar by side–angle–side in that vertex order. The angle equality $\angle AEB=\angle AFC$ is exactly $\angle AED=\angle AFD$, because the rays from $E$ through $B,D$ coincide and likewise from $F$ through $C,D$. Both $E$ and $F$ are beyond the line $BC$ from $AD$. The same-side converse of the inscribed-angle theorem gives $A,E,F,D$ cyclic. All four points here are distinct, with $D,E,F$ noncollinear because $BD$ and $CD$ are distinct.

The proof applies to every convex symmetric trapezoid with distinct parallel bases, for either base-length order and for a rectangle. The lack of an explicit $AD>BC$ condition therefore leaves the encoded goal true on the drawn family. Newclid's numerical constructor centres the two bases. Its symbolic `iso_trapezoid` facts supply parallel bases and equal legs. For a convex quadrilateral with $B=(-1,0)$, $C=(1,0)$, $A=(a-b,h)$, $D=(a+b,h)$, $b>0$, equality of the two squared leg lengths is $4a(1-b)=0$. Unequal bases force $a=0$, whereas equal bases allow an oblique parallelogram.

The two symbolic base facts alone are insufficient. For a counterexample to those weaker premises take $B=(0,0)$, $C=(2,0)$, $A=(1,1)$, $D=(3,1)$. The legs are equal and the bases parallel. Since $AB=AC$, $X=(1,0)$. The same ray calculation gives $BE=CF=1$, with $E,F$ on the respective outward rays. If $A,E,F,D$ lay on a circle, its centre would have horizontal coordinate $2$, so the power of $B$ minus the power of $C$ would be $4$. The two secants instead give powers $-\sqrt{10}$ at $B$ and $-\sqrt{2}$ at $C$, a negative difference. This example isolates the distinction between the symbolic base facts and the symmetric construction. It lies outside the drawn family and the official $AD>BC$ scope.
