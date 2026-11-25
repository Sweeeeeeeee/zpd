# Baltic Way selection 2025, day 2, problem 11

The frozen construction selects exactly the minor $BC$ arc required by the ordinary angle $\angle BAC=120^\circ$. Its perpendicularity goal holds for every such triangle for which $HI$ is a line. The printed statement also permits the isosceles case $AB=AC$. In that case $A=M$ and $H=I$, so the conclusion needs the usual nondegeneracy proviso. This is a hand derivation for the archived formalization. [Official statement, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/baltic_way_2013/BW_problems_solutions/BW_atlase_2025_otra_diena__1_.pdf#page=1) · [Organizer's solution, pp. 16–17](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/baltic_way_2013/BW_problems_solutions/BW_TST_2025_atrisinajumi__4_.pdf#page=16) · [Frozen construction](../../../problems/latvia/geometry_translated/tst/2025_bw/day2/p11.txt)

## The arc encoded by the extra points

Normalize the circumcircle to the unit circle. After a rigid motion and, if necessary, a reflection, write $O=(0,0)$, $M=(1,0)$, $Z=(-1,0)$, $B=(1/2,-\sqrt{3}/2)$ and $C=(1/2,\sqrt{3}/2)$. In the encoding, $OMB$ is equilateral, $C$ is the reflection of $B$ across $OM$, and $Z$ is the antipode of $M$. The minor arc between $B$ and $C$ has central angle $120^\circ$ and midpoint $M$. An interior point of this arc subtends the complementary $240^\circ$ arc, giving $\angle BAC=120^\circ$.

The circle with diameter $BC$ has center $(1/2,0)$ and radius $\sqrt{3}/2$. Projecting $V$ onto $BC$ gives $T=(1/2,y_T)$ with $|y_T|\le\sqrt{3}/2$. When $T$ is interior to the chord, the ray from $Z$ through $T$ leaves the unit disk at the required second intersection $A$. If $A=(\cos 2t,\sin 2t)$, then

$$\tan t=\frac{A_y}{1+A_x}=\frac{2y_T}{3},\qquad |t|<\frac{\pi}{6}.$$

The endpoints $T=B,C$ would give $A=B,C$ and collapse the original triangle. Conversely, for every $|t|<\pi/6$ the required $T$ has two preimages $V=(1/2\pm\sqrt{3/4-y_T^2},y_T)$ on the diameter circle. Thus these extra construction points do not restrict the continuous triangle shape beyond the stated arc. The `intersection_lc` clauses use the lines through $Z,T$ and $M,N$ and the circle centered at $O$ through the already known endpoint. Each new intersection uses the endpoint distinct from the old one. [Newclid diameter construction](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/constructions/point_on_object.py#L167) · [Newclid line–circle construction](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/constructions/intersections.py#L118)

## Exact perpendicularity on both halves of the arc

In axes with $OA$ pointing along the positive $x$-axis, the tangents through $A$, $B$ and $C$ give

$$P=(1,p),\qquad Q=(1,q),\qquad p=\tan(-\pi/6-t),\qquad q=\tan(\pi/6-t).$$

Indeed a tangent at angular displacement $\phi$ from $A$ intersects $x=1$ at height $(1-\cos\phi)/\sin\phi=\tan(\phi/2)$. Here $p<0<q$, and the angle $POQ$ is $\pi/3$. Its internal bisector has direction $-t$ in these axes, or direction $t$ in the original axes along $OM$. The line $PQ$ is vertical, so the altitude from $O$ gives $H_y=0$ in the axes along $OA$. The altitude through $P$ perpendicular to $OQ$ then gives $H_x=1+pq$. The tangent product formula gives

$$h=1+pq=\frac{1}{\cos(2t)+1/2}=\frac{2}{4\cos^2 t-1}.$$

Now use the bisector $OI$ as the positive $x$-axis. Put $c=\cos t$, $s=\sin t$ and $n=1/(1+2c)$. The coordinates become

$$A=(c,s),\qquad M=(c,-s),\qquad I=(2n,0),\qquad N=(n,0),\qquad H=hA.$$

To see the formula for $I$, let $u=|OI|$. Its distance to either side through $O$ is $u\sin(\pi/6)=u/2$. Its distance to the tangent at $A$ is $1-uc$. Equality gives $u=2/(1+2c)=2n$.

The unit point $D=(-\cos(2t),\sin(2t))$ is the second intersection of $MN$ with the circumcircle. Substituting $n=1/(1+2c)$ shows $N=(1-n)M+nD$ in both coordinates. Since $N$ is strictly inside the disk, there is a unique second intersection. Also $D_x<0$ in these axes and $A_x>0$, so $AD$ is a line. The two directions satisfy

$$I-H=h(c-1,-s),\qquad D-A=(2c-1)(-c-1,s).$$

Their dot product is $h(2c-1)(1-c^2-s^2)=0$. For $t\ne0$, $I-H\ne0$ and this is exactly the encoded goal `perp a d h i`. The formulas use signed $s$ and prove both halves of the arc. At $t=0$ the original permits $A=M$. The tangents give $P=(1,-1/\sqrt3)$ and $Q=(1,1/\sqrt3)$ in the axes along $OM$, making $OPQ$ equilateral and $H=I$.

## Coverage of the construction points

For $0<|t|<\pi/6$, all fourteen named points of the frozen construction are distinct in exact geometry. The circumcircle points $B,C,M,Z,A,D$ are distinct because $A$ is in the open minor arc away from $M$ and, in the original axes, $D=(-c,s)$ lies in the opposite semicircle away from $Z$. The tangent intersections $P,Q$ are distinct exterior points. The points $O,H,I,N$ are inside the circle, with $H$ on $OA$ and $I,N$ on the distinct ray $OI$ at different positive distances. The chord point $T$ has $x=1/2$. The original $x$-coordinates of $A,H,I$ exceed $1/2$ and those of $D,N,O,Z$ are less than $1/2$. The only points of the tangents at $B,C$ on $x=1/2$ are $B,C$ themselves, so $P,Q$ cannot coincide with $T$.

For $t>0$, put $k=\tan t$, so $0<k<1/\sqrt3$ and $y_T=3k/2$. All of $O,M,Z,B,P,H,I,N,D$ have $y<y_T$. In particular, $H_y/k=4c^2/(4c^2-1)<3/2$ since $c^2>3/4$. The points $A,C,Q$ have $y>y_T$. For $A$ this follows from $A_y/k=2c^2>3/2$. For $Q$ it follows from $Q_y=(\sqrt3k+1)/(\sqrt3+k)$ and

$$2(\sqrt3k+1)-3k(\sqrt3+k)=(1-\sqrt3k)(2+\sqrt3k)>0.$$

Neither lift of $V$ can coincide with $T$ or another named point. Reflection across $OM$ exchanges $B,C$ and $P,Q$ and gives the same conclusion for $t<0$. The exact geometry therefore preserves the original nondegenerate shape domain up to similarity and reflection. Floating-point proximity checks and finite sampling budgets still apply to the actual builder. The existing audits built 29 of 32 drawings at seeds 0–31 and 59 of 64 at seeds 32–95, with all built drawings satisfying the goal. [Source audit](../../../problems/latvia/geometry_translated/REVIEW.md#findings-for-the-six-selected-translations) · [Archived search and drawing outcomes](../failure-audit/problem-outcomes.jsonl#L65)

## Relation to the organizer's solution

The organizer takes $E$ to be the intersection of the tangents at $B,C$. In the normalized figure $E=2M$, so the segment joining the midpoints $M$ and $N$ in triangle $EOI$ is parallel to $EI$. The angle $POQ$ is $60^\circ$. The inscribed angles at $I$ and $H$ subtending $PQ$ are $120^\circ$, while the angle at $E$, on the other side of $PQ$, is $60^\circ$. Hence $E,P,I,H,Q$ lie on one circle. The solution uses this circle to transfer the angle from $IH$ and $IE$ to the lines $PH$ and $PE$, which are perpendicular to $OQ$ and $OB$. It compares that angle with the one subtended by chord $AM$ at $D$, using $IE\parallel MN$, and obtains a right angle. Its ordinary-angle subtraction follows the illustrated order. The coordinate proof above handles the two possible orders by keeping the sign of $t$. [Organizer's solution, pp. 16–17](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/baltic_way_2013/BW_problems_solutions/BW_TST_2025_atrisinajumi__4_.pdf#page=16)

The restricted coordinate checker classified `incenter` and `on_dia` as outside its language. The original DD-AR scan recorded no proof for this entry. The argument here supplies separate mathematical evidence for the frozen goal. [Coordinate-checker record](residuals.json#L714) · [Original outcomes](../failure-audit/problem-outcomes.jsonl#L65)
