# Why the equilateral triangle exists although the historical extractor timed out

The 2001–02 regional grade 12 problem asks for two equalities, $BX=BZ$ and $BX=XZ$. The 600-second historical run reached its goals and timed out in proof extraction. A separate inspection of its goal dependencies found two cyclic components. The graph reconstruction left at least one goal unresolved. The argument below proves both encoded equalities directly. [Historical record](../original-budget-pairs/records/latvia/regional/2001-02_52/grade12/p3/1-600.json) · [Diagnostic graph](records/latvia/regional/2001-02_52/grade12/p3.json) · [Formalization](../../../problems/latvia/geometry_translated/regional/2001-02_52/grade12/p3.txt)

Put the origin at $A$, write the position vectors of $B,D$ as $b,d$, and let $s=|b|^2>0$. Triangle $ABD$ is equilateral, so $d\cdot d=s$ and $b\cdot d=s/2$. These relations allow either orientation of the triangle. The fourth rhombus vertex is $C=b+d$. Since $Y$ lies on $AC$, write $Y=t(b+d)$. The two parallel constructions give $X=td$ and $Z=d+tb$.

Thus the displacements $X-B,Z-B,Z-X$ have coefficient pairs $(-1,t),(t-1,1),(t,1-t)$ in the basis $b,d$. The squared length of $u b+v d$ is $s(u^2+uv+v^2)$. Substitution gives

$$
  BX^2=BZ^2=XZ^2=s(t^2-t+1).
$$

The common value is positive for every real $t$. The encoded equalities therefore hold throughout the nondegenerate construction, including both orientations. The independent coordinate check also returns zero residuals for both goals on both branches. [Exact residuals](../exact-coordinates/residuals.json)
