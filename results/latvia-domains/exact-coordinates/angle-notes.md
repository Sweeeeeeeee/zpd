# A fixed incenter direction and an unsigned-angle branch

These hand derivations concern two accepted formalizations. Angle arguments are expressed in degrees.

## Open 1988–89, grade 8, item 16.24

Let $O$ be the vertex of the given angle and $I$ the incenter of a possible triangle $ABC$. Put $O=0$, take $OB$ and $OC$ along the positive real axis, and scale so that $OA=1$. Choose the orientation with $A=a=e^{i\phi}$ and $0<\phi<180^\circ$. Power of $O$ with respect to the circumcircle gives $OB\cdot OC=OA^2=1$, because $OA$ is tangent at $A$. Write $B=b>0$ and $C=1/b$. Then

$$
(b-a)(1/b-a)=a\bigl(2\cos\phi-b-1/b\bigr).
$$

The real factor is negative since $b+1/b\ge 2>2\cos\phi$. Both vectors $b-a$ and $1/b-a$ have negative imaginary part. Their principal arguments lie in $(-180^\circ,0)$, so the sum in $(-360^\circ,0)$ must equal $\phi-180^\circ$. The internal bisector, the ray from $A$ through $I$, has the fixed argument $(\phi-180^\circ)/2$. This fixes the ray for every admissible triangle and proves the collinearity. The organizer’s hint also reduces the problem to a fixed angle at $A$. [Catalog statement](../../../problems/latvia/geometry/open/1988-89_16/grade08/p4.md) · [Organizer’s hint, item 16.24](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/AMO/1980-1990/amo16atr.doc)

The formalization tests collinearity of the incenters of three triangles. For any three distinct triangles in the source family, exchange the labels of the two secant intersections as needed to make $B_i$ the farther endpoint. Reorder the triangles so $OB_1$ is the largest of the three farther distances. Those distances are distinct because each uniquely determines its reciprocal and hence the triangle. The choices $B_2,B_3$ on the interior of $OB_1$ then cover this relabeling. The other intersection of each circle with the line lies on the positive ray by the same power identity. A repeated incenter gives collinearity directly. The numerical constructor also needs a successful, nondegenerate drawing of its named points. [Frozen three-triangle formalization](../../../problems/latvia/geometry_translated/open/1988-89_16/grade08/p4.txt)

## Regional 2024–25, grade 7, item 3

The source gives ordinary angles $\angle BNC=4x$, $\angle BCN=6x$ and $\angle BMC=\angle CBM=5x$, with $M$ on $AC$ and $N$ on $AB$. Summing the angles of $BNC$ and $BMC$ gives

$$
\angle ABC=\angle CBN=180^\circ-10x
  =\angle BCM=\angle BCA .
$$

The apex angle $20x-180^\circ$ is positive, so $x>9^\circ$. For interior $N$, the ray $CN$ gives $6x<180^\circ-10x$, hence $x<11.25^\circ$. This also makes $5x<\angle ABC$. Conversely, for every $x$ in this interval, draw the isosceles triangle with base angles $180^\circ-10x$. The ray from $C$ at $6x$ to $CB$ meets the interior of $AB$, and the ray from $B$ at $5x$ to $BC$ meets the interior of $AC$. The resulting points satisfy all four source angles. If the sides are read as closed segments, $x=11.25^\circ$ gives the additional case $N=A$, with all four angles defined. The organizer’s solution uses the same two triangle sums. [Official statement, p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/NOL75_uzd.pdf#page=3) · [Official solution, p. 6](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/NOL75_atr.pdf#page=6)

### Directions in the frozen construction

Normalize $B=0$, $C=1$, and reflect if needed so the point $U$ used to set the angle is above the real axis. Set $x=\angle BCU/6$, so $0<x<30^\circ$. The rays $CT_1,CT_2,CU$ have arguments $180^\circ-2x$, $180^\circ-4x$, $180^\circ-6x$. Reflecting $CT_1$ in $CU$ gives $CW$ with argument $180^\circ-10x$. Bisecting $T_2CU$ gives $CV$ with argument $180^\circ-5x$. Reflecting $CV$ across $BC$ gives the direction $5x$ modulo $180^\circ$ for the supporting line $BM$. The coded `eqangle3` requires $\angle(MC,MB)=\angle(CB,CV)=-5x$ modulo $180^\circ$. Thus $CM$ has line direction $10x$ modulo $180^\circ$. The lines $BA$ and $CA$ have directions $-10x$ and $10x$ modulo $180^\circ$, respectively. Their finite intersection off $BC$ is

$$
A=\tfrac12-\tfrac{i}{2}\tan(10x).
$$

These line directions already imply the directed target. The lines are parallel at $x=9^\circ,27^\circ$ and coincide at $x=18^\circ$, so those values give no nondegenerate intersection for $A$. [Frozen construction and goal](../../../problems/latvia/geometry_translated/regional/2024-25_75/grade07/p3.txt) · [Directed-angle convention](../../../docs/translation_guide.md)

### What the segment tests would admit

Write $M=C+t_M(A-C)$ and $N=B+t_N(A-B)$. The identity $1+e^{i10x}=2\cos(5x)e^{i5x}$ gives $M=1+e^{i10x}$ as the intersection of its two supporting lines. Since $A-C=-e^{i10x}/(2\cos(10x))$, this gives $t_M=-2\cos(10x)$. For $N$, write $N=B+s e^{i(180^\circ-10x)}=C+r e^{i(180^\circ-6x)}$. Taking the planar cross product with the $CU$ unit vector gives $s=\sin(6x)/\sin(4x)$. The corresponding signed distance parameter for $A$ on the $BN$ line is $-1/(2\cos(10x))$. Hence

$$
t_N=-2\cos(10x)\frac{\sin(6x)}{\sin(4x)}
    =1-\frac{\sin(16x)}{\sin(4x)}.
$$

In $0<x<30^\circ$, the test $0<t_M<1$ gives $(9^\circ,12^\circ)\cup(24^\circ,27^\circ)$. The test $0<t_N<1$ gives $(9^\circ,11.25^\circ)\cup(22.5^\circ,27^\circ)$. Both strict segment tests therefore give two branches:

| Parameter | Position relative to $BC$ | Ordinary angles $\angle BNC,\angle BCN,\angle BMC,\angle CBM$ |
| --- | --- | --- |
| $9^\circ<x<11.25^\circ$ | $A,M,N$ on the $U$ side | $4x,\ 6x,\ 5x,\ 5x$ |
| $24^\circ<x<27^\circ$ | $A,M,N$ on the opposite side | $180^\circ-4x,\ 180^\circ-6x,\ 180^\circ-5x,\ 180^\circ-5x$ |

In the second branch $CN$ points along the ray opposite to $CU$, and $BM$ points along the ray of argument $5x-180^\circ$. The angle sums give the other two supplementary values. For example, the supporting-line construction at $x=25^\circ$ has ordinary angles $80^\circ$, $30^\circ$, $55^\circ$, $55^\circ$. Its first two angles alone require incompatible values $x'=20^\circ$ and $x'=5^\circ$ in the source. The directed target still holds. Strict segment tests alone would therefore admit a branch outside the source hypotheses. A source check can test the actual unsigned angles or combine the two segment tests with $CN$ on the ray $CU$.

These branches follow from the supporting-line equations. The derivation makes no claim about which of these parameters occurred in saved numerical runs.
