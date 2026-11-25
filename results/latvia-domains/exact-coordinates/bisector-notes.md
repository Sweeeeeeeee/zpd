# Analytic proofs for four frozen geometry cases

These hand derivations establish the formal goals for the nondegenerate constructions. Each case identifies its official problem and describes how the frozen encoding selects the relevant geometric branch.

## National final 2020–21, grade 9, problem 4

Let $U=A_1$, $V=B_1$ and $W=C_1$ be the contact points on $BC$, $CA$ and $AB$. The frozen construction takes the three feet from the incenter and asks for $KV\perp VU$. [Official problem, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_71_uzd_9_12_klase.pdf#page=1) · [Frozen construction](../../../problems/latvia/geometry_translated/national/2020-21_71/grade09/p4.txt)

Scale the inradius to $1$ and put $U=(0,0)$, the incenter at $(0,1)$, $B=(-s,0)$ and $C=(t,0)$ with $s,t>0$. The tangency radius at $W$ is perpendicular to $BW$, and the tangency radius at $V$ is perpendicular to $CV$. Together with the circle equation $x^2+y^2=2y$, the tangency conditions give

$$
W_y=-sW_x,qquad V_y=tV_x,qquad
W=\frac{(-2s,2s^2)}{1+s^2},qquad
V=\frac{(2t,2t^2)}{1+t^2}.
$$

Thus the tangent equations for $AB$ and $AC$ are

$$
-2s x+(s^2-1)y=2s^2,qquad 2t x+(t^2-1)y=2t^2.
$$

At $A$, multiply the first equation by $t$ and the second by $s$ and add. This gives $(st-1)A_y=2st$. In particular, $st>1$ since $A_y>0$. The parallel through $A$ and the line $UW$ meet at $K=(-A_y/s,A_y)$. Hence

$$
K\cdot V
= A_y(t-1/s)V_x
=2tV_x
=2V_y
=V\cdot V.
$$

This yields $(K-V)\cdot(U-V)=0$. Both rays are nonzero since $V_x>0$ and $K_x<0$.

## Regional round 2016–17, grade 7, problem 4

The original has $AB<BC$ and places $F$ on the angle-bisector segment $BD$ with $\angle AFD=\angle ADF$. The frozen construction lets $AB$ and $BC$ vary freely. It reflects $D$ across the foot of $A$ on $BD$ to obtain the second point on $BD$ at distance $AD$ from $A$. [Official problem, p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/NOL/NOV_67_uzd.pdf#page=3) · [Frozen construction](../../../problems/latvia/geometry_translated/regional/2016-17_67/grade07/p4.txt)

Use $B$ as the origin, put the internal bisector on the positive $x$-axis and write

$$
A=(p\cos\theta,p\sin\theta),qquad C=(q\cos\theta,-q\sin\theta)
$$

with $p=AB$, $q=BC$ and $0<\theta<90^\circ$. The angle-bisector theorem gives

$$
D_x=\frac{2pq\cos\theta}{p+q}.
$$

The equal angles in the original give $AF=AD$. On the nondegenerate branch $F\ne D$, $F$ is the reflection of $D$ across $(p\cos\theta,0)$ and

$$
F_x=2p\cos\theta-D_x=\frac{p}{q}D_x.
$$

The dilation about $B$ with factor $p/q$ sends $D$ to $F$. It sends $C$ to $E$ because $FE\parallel DC$ and $E$ lies on $BC$. Thus $E=(p\cos\theta,-p\sin\theta)$, the reflection of $A$ across $BD$. This reflection sends $\angle BAF$ to $\angle BEF$. In the frozen directed-angle order it gives

$$
\angle(AB,AF)=-\angle(EB,EF)=\angle(EF,EB).
$$

For $p<q$, the dilation factor places $F$ and $E$ on their original segments. The same reflection proves the formal goal for $p>q$, with $F$ and $E$ on the extensions. The value $p=q$ collapses $F$ onto $D$.

## Preparatory round 2015–16, grade 7, problem 2

The original asks to show that the bisectors of adjacent supplementary angles are perpendicular. The frozen construction sets $OA=OB=OC$ and puts $A$ and $C$ on opposite rays from $O$. Choosing the common radius preserves every nondegenerate ray configuration. [Official problem, p. 2](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/SOL/2010-2020/so1516_uzd.pdf#page=2) · [Frozen construction](../../../problems/latvia/geometry_translated/school/2015-16_66/grade07/p2.txt)

Let $u$ and $v$ be unit vectors on rays $OA$ and $OB$, so the direction of $OC$ is $-u$. The internal bisectors have directions $u+v$ and $v-u$. In the equal-radius encoding these are also the directions from $O$ to the midpoints $X$ of $AB$ and $Y$ of $BC$. Their dot product is

$$
(u+v)\cdot(v-u)=\lVert v\rVert^2-\lVert u\rVert^2=0.
$$

This proves $OX\perp OY$ for every $v\ne\pm u$.

## Open olympiad 2018–19, grade 7, problem 3

The original has a convex quadrilateral with $AD=AB+CD$. On $AD$, let $P$ satisfy $AP=AB$ and $DP=DC$. The frozen encoding supplies $P$ as part of the construction and builds $B$ and $C$ at the specified radii. Its incenters identify the internal bisectors at $A$ in triangle $ABD$ and at $D$ in triangle $ADC$. [Official problem, p. 3](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2010-2020/AMO_46_uzd.pdf#page=3) · [Frozen construction](../../../problems/latvia/geometry_translated/open/2018-19_46/grade07/p3.txt)

Since $P$ is strictly between $A$ and $D$, rays $AP$ and $AD$ coincide, as do rays $DP$ and $DA$. The isosceles triangle $ABP$ therefore makes $AM$ the perpendicular bisector of $BP$. The isosceles triangle $DCP$ makes $DM$ the perpendicular bisector of $CP$. It follows that $MB=MP=MC$. The argument uses the two isosceles triangles and the existence of a finite bisector intersection. It also covers nonconvex drawings admitted by the encoding.
