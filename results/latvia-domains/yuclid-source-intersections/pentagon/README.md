# A signed-area certificate for the 1984–85 pentagon

The frozen construction implies the goal by a single linear identity between signed areas. Stock Yuclid still saturated on two strictly convex drawings when the two unnamed source midpoints were added individually or together. All eight measurements used the same goal and per-input deduction budget. [Protocol and source](protocol.md) · [Raw seed 0](0.json) · [Raw seed 1](1.json) · [Expanded identity and measurements](summary.json)

## Derivation from the actual construction

Take the common point O as origin and write the position vectors of A through E as $a,b,c,d,e$. Write $[u,v]$ for the determinant of two vectors, twice the signed area of the triangle they form with O. The frozen input sets $b_1=(a+c)/2$, $c_1=(b+d)/2$ and $e_1=(d+a)/2$. The constructed points on the first defining line of E are $p=2a-b$ and $q=-b$. The points on its other defining line are $r=2d-c$ and $s=-c$. Thus its four given collinearities have zero residuals

$$
R_A=[e-p,q-p],\quad R_B=[b,b_1],\quad
R_C=[c,c_1],\quad R_D=[e-r,s-r].
$$

The target collinearity has residual $G=[e,e_1]$. After expanding each determinant, the identity is

$$
G+\tfrac14 R_A+R_B+R_C+\tfrac14 R_D=0.
$$

Indeed $R_A/2=[a,b+e]$ and $R_D/2=[d,c+e]$. Multiplying the displayed identity by two leaves the cyclic sum $[a,e+b]+[b,a+c]+[c,b+d]+[d,c+e]+[e,d+a]$. Each adjacent pair cancels by antisymmetry. Since each of the four given residuals vanishes, $G=0$. The program independently expands the identity over all ten symbolic coordinates and records the zero polynomial. Using signed areas extends this incidence conclusion to any nondegenerate drawing of the same frozen clauses. The organizer's proof for the printed convex pentagon uses a median lemma and equal unsigned areas. [Official solution 35.24, pp. 6–7](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/1980-1990/35repol_atr.pdf#page=7) · [Frozen input](../../../../problems/latvia/geometry_translated/national/1984-85_35/extra/grade08-09/p4.txt)

## What changed when the two points were named?

The printed problem gives all five diagonal midpoints. The frozen encoding constructs E using the corresponding image lines and leaves $A_1$ and $D_1$ unnamed. Adding $A_1$ as the midpoint of BE, $D_1$ as the midpoint of CE, or both leaves the engine saturated at seeds 0 and 1. On both drawings the polygon was strictly convex in the printed order, with O inside. These runs test the effect of naming those points. The identity above supplies an independent proof without needing either point in the solver's state.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 10 nice -n 10 python -m bench.latvia.yuclid_pentagon_area "$out"
python -m bench.latvia.yuclid_pentagon_area "$out" --check
```
