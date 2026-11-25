# Latvia’s 2024 IMO selection, day 2, problem 1

The encoded directed-angle goal follows on every nondegenerate branch of the frozen construction. The official Latvian selection problem asks for supplementary ordinary angles and includes half-plane hypotheses that supply their signs. The frozen construction allows additional configurations, including the exact example below in which the ordinary angles are equal and obtuse. [Official statement and solution, PDF p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2024_atlases_uzd_atr.pdf#page=5) · [Frozen construction](../../../problems/latvia/geometry_translated/tst/2024_imo/day2/p1.txt)

## Proof of the encoded goal

For two lines $p,q$, let $[p,q]=\theta(q)-\theta(p)\pmod{\pi}$, where $\theta$ is line direction. The construction gives $D\in BC$, $E\in AC$, $F\in AB$, and the four equations

$$
[FK,FE]=[DB,DE],qquad [EL,EF]=[DC,DF],
$$

$$
[KA,KF]=[BA,BC],qquad [LA,LE]=[CA,CB].
$$

The two `on_aline` clauses use the first pair of equations. The two `eqangle3` clauses use the second pair. The argument assumes a noncollinear triangle and distinct named points, so the directions in these equations exist. [Newclid line construction](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/constructions/point_on_object.py#L85) · [Newclid angle prescription](https://github.com/LMCRC/Newclid/blob/ac6550732a950564cf7614d605b5bf1eadd29701/newclid/src/newclid/jgex/constructions/predicate_prescriptions.py#L77)

First, $D,E,F$ are noncollinear. Collinearity would give $\theta(FE)=\theta(DE)=\theta(DF)$. The first encoded equation would then give $FK\parallel BC$, and the third would give $KA\parallel BA$. Thus $K\in AB$ and $K=F$, a contradiction. The first two equations also show that either $FK\parallel BC$ or $EL\parallel BC$ would force $D,E,F$ to be collinear. Both intersections $X=FK\cap BC$ and $Y=EL\cap BC$ therefore exist.

If $X\ne D$, the first equation gives $[FX,FE]=[DX,DE]$. Hence $E,F,D,X$ lie on one circle by the inscribed-angle criterion. In the same way, $Y\ne D$ gives $[EY,EF]=[DY,DF]$ and puts $E,F,D,Y$ on that circle too. A line meets a circle in at most two points. Since $D,X,Y\in BC$, the two intersections must agree when they both differ from $D$.

The coincident case also gives a common intersection. The first two equations express the line directions as

$$
\theta(FK)=\theta(BC)+\theta(FE)-\theta(DE),qquad
\theta(EL)=\theta(BC)+\theta(FE)-\theta(DF).
$$

Therefore $\theta(FK)=\theta(DF)$ holds exactly when $\theta(EL)=\theta(DE)$. In that case both lines go through $D$, so $X=Y=D$. Write $X$ for the common intersection in either case.

We have $X\ne B,C$. If $X=B$, then $FK=AB$ and the third equation would give $0=[BA,BC]$. If $X=C$, the fourth equation similarly contradicts the nonzero angle between $CA$ and $CB$.

If $K\ne X$, the third equation now reads $[KA,KX]=[BA,BX]$. It puts $A,B,K,X$ on one circle and hence gives $[KA,KB]=[XA,XB]$. The latter equality also holds immediately when $K=X$. The fourth equation gives $[LA,LC]=[XA,XC]$ by the same argument, including $L=X$. As $XB$ and $XC$ have the same line direction, the two expressions agree. This is the encoded goal.

The organizer also intersects $KF$ and $LE$ with $BC$, finds their common point using the circle through $E,F,D$, and uses two further circles through $A,X$. The directed proof makes the common intersection at $D$ explicit and covers extensions of the source segments. [Official solution, PDF p. 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_2024_atlases_uzd_atr.pdf#page=5)

## Ordinary angles and the omitted branches

Take $A,B,C$ in counterclockwise order, by reflection if needed, and $D,E,F$ in the interiors of the prescribed sides. The sign of the determinant of two rays determines the sign of their ordinary angle when interpreted as a directed turn in $(-\pi,\pi)$. The source half-plane conditions and the order on the sides give the following signs.

| Pair of rays | Sign | Reason |
|---|---|---|
| $FK,FE$ and $DB,DE$ | Both negative | $K,A$ lie on the same side of $FE$, and $E$ lies to the left of $BC$ oriented from $B$ to $C$. |
| $EL,EF$ and $DC,DF$ | Both positive | $L,A$ lie on the same side of $FE$, and $F$ lies to the left of the oriented $BC$. |
| $KA,KF$ and $BA,BC$ | Both negative | $K,C$ lie on opposite sides of $AB$, and $F$ lies between $A$ and $B$. |
| $LA,LE$ and $CA,CB$ | Both positive | $L,B$ lie on opposite sides of $AC$, and $E$ lies between $A$ and $C$. |

Consequently the four original ordinary angle equalities imply the encoded equations. For the goal, the same side conditions give a negative turn from $KA$ to $KB$ and a positive turn from $LA$ to $LC$. If $\alpha=\angle AKB$ and $\beta=\angle ALC$, the directed equality reads $-\alpha\equiv\beta\pmod\pi$. This gives $\alpha+\beta=\pi$ since both angles are strictly between 0 and $\pi$.

The construction puts $D,E,F$ on full lines, leaving the source half-plane conditions and the sign of the ordinary goal unspecified. The following rational example keeps all three side points interior and changes only the required side of $K$ relative to $AB$.

$$
A=(0,1),\ B=(0,0),\ C=(1,0),\qquad
D=(3/4,0), E=(1/2,1/2), F=(0,1/2),
$$

$$
X=(-1/4,0),\qquad K=(1/5,9/10),\qquad L=(25/26,21/26).
$$

The line $FX$ is $y=2x+1/2$ and contains $K$. The line $EX$ is $y=(2/3)(x+1/4)$ and contains $L$. The following circle equations establish the four directed hypotheses by the inscribed-angle theorem.

| Points on the circle | Exact circle equation |
|---|---|
| $E,F,D,X$ | $x^2+y^2-x/2-y/8-3/16=0$ |
| $A,B,K,X$ | $x^2+y^2+x/4-y=0$ |
| $A,C,L,X$ | $x^2+y^2-3x/4-3y/4-1/4=0$ |

The angle-prescription circle through $A,F$ meets $FX$ at $F$ and $K$. The corresponding circle through $A,E$ meets $EX$ at $E$ and $L$. Thus $K$ and $L$ are the respective new intersections in the frozen construction. In these coordinates $K,L,A$ are above $FE$, and $L$ and $B$ lie on opposite sides of $AC$. Both $K,C$ have positive $x$, placing them on the same side of $AB$. The first, second and fourth ordinary equalities still follow from the signs in the table. The third ordinary equality holds because both angles are right. The two goal turns now both have positive sign, so the encoded equality makes the ordinary angles equal. The dot product $KA\cdot KB=-1/20$ makes this common angle obtuse, and their sum exceeds $\pi$. [Frozen clauses](../../../problems/latvia/geometry_translated/tst/2024_imo/day2/p1.txt)
