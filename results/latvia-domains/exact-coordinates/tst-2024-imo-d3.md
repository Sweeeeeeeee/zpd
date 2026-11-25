# Analytic proof for 2024 Latvian IMO selection, day 3, problem 3

The official construction assumes $AC>BC$. It puts $P$ on side $AC$ with $CP=CB$, takes the foot $S$ of $P$ on $AB$, and chooses $Q$ at distance $r$ beyond $P$ on ray $SP$, where $r$ is the circumradius of $ABC$. The second intersection $D$ is on ray $BP$. The two perpendiculars through $A$ and $B$ define $E$, and the goal is that $E$ belongs to the circumcircle. The frozen encoding defines $P$ by reflection and $Q$ by an arc midpoint and its antipode. Its $D$ is the second intersection on the full line $BP$. [Official statement and solution, p. 15](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2024_atlases_uzd_atr.pdf#page=15) · [Frozen encoding](../../../problems/latvia/geometry_translated/tst/2024_imo/day3/p3.txt)

## Circumcenter identity

Let $C=(0,0)$, scale $CB=1$, and put the internal angle bisector $CI$ on the positive $x$-axis. Reflecting coordinates if needed, write

$$
P=(c,s),\quad B=(c,-s),\quad A=k(c,s),\quad
k=AC/BC,\qquad c=\cos\theta,\quad s=\sin\theta,\quad
0<\theta<\pi/2 .
$$

Here $\theta=\angle ACB/2$ and $k>0$. The circle $\omega$ through $A,B,C$ has equation $x^2+y^2=Ux+Vy$. Substitution of $A$ and $B$ gives $Uc+Vs=k$ and $Uc-Vs=1$. Thus

$$
U=\frac{k+1}{2c},\qquad V=\frac{k-1}{2s},\qquad O=(U/2,V/2).
$$

The other intersection of $CI$ with $\omega$ is $M=(U,0)$ and its antipode is $N=(0,V)$. The vertical line through $B$ and $P$ intersects $\omega$ at ordinates $-s$ and $s+V$, so $D=(c,s+V)$. The frozen shift yields

$$
Q=P+N-O=(c-U/2,s+V/2).
$$

This is on the perpendicular bisector of $PD$. Also,

$$
Q\cdot P=1-\frac{Uc-Vs}{2}=\frac12,
$$

which gives $|Q-P|^2=|Q-C|^2$. Hence $Q$ is the circumcenter of $CPD$ whenever that triangle is nondegenerate. This recovers the key claim of the official solution. The equality also holds for $0<k<1$ with the frozen $P,D,Q$.

## Cyclicity

The lines $CQ$ and $DQ$ have distinct directions. Otherwise $CD$ would be a diameter of the circle $CPD$, which would give $PC\perp PD$. This is impossible because $PD$ is vertical and $PC$ has a nonzero vertical component.

Use directed line angles modulo $\pi$. The two perpendicularities defining $E$ give

$$
\angle(EA,EB)\equiv\angle(QC,QD).
$$

The central angle in the circle $CPD$ satisfies $\angle(QC,QD)\equiv 2\angle(PC,PD)$. The line $PD$ is vertical, and $PC$ has line direction $\theta$, so the last angle is $\pi-2\theta$ modulo $\pi$. This equals $\angle(CA,CB)$. Therefore $A,B,C,E$ are concyclic. In the coincidence cases $E=A$ or $E=B$, membership of $E$ in $\omega$ is immediate.

## Ray and point-order conditions

Write $w=N-O=(-U/2,V/2)$. The identities

$$
w\cdot(A-B)=0,\qquad |w|=r,\qquad
w\cdot(C-A)=k/2>0
$$

show that the frozen shift is in the normal direction to $AB$ towards $C$. The signed distance of $P$ from $AB$ in that direction is $(k-1)/(2r)$, since $w\cdot(P-A)=(k-1)/2$. The signed distance of $Q$ is $(k-1)/(2r)+r$.

- For $k>1$, $P$ lies inside $AC$ and the order along the positive normal is $S,P,Q$. The second circle intersection $D$ lies beyond $P$ on ray $BP$.
- For $0<k<1$, $P$ lies past $A$ on ray $CA$. The sign of $r^2+(k-1)/2$ gives the normal order. It is $P,Q,S$ for a negative sign, $Q=S$ at zero, and $P,S,Q$ for a positive sign. In this range $D$ is between $B$ and $P$ when $k>1-4s^2$. It lies on the opposite ray from $B$ when $k<1-4s^2$. Equality gives a tangent with a repeated root at $B$. The cyclicity proof uses the line $BP$ and the frozen normal shift, so it covers all these extended branches whenever the encoded intersections and rays are defined.
- For $k=1$, the prescribed coordinates give $P=A$, $S=A$ and $D=A$. Thus the construction has coincident points and $CPD$ degenerates.
