"""Certify the three remaining algebra steps in the 1992–93 supplied-circumcenter transcript."""


import sympy as sp

from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, write

NAME = "latvia/national/1992-93_43/extra/grade11/p1"
OUTPUT = DOMAIN / "mapper-transfer"
u, v = sp.symbols("u v", positive=True)


def vec(x, y):
    return tuple(sp.factor(t) for t in (x, y))


def sub(p, q):
    return vec(p[0] - q[0], p[1] - q[1])


def dot(p, q):
    return sp.factor(p[0] * q[0] + p[1] * q[1])


def det(p, q):
    return sp.factor(p[0] * q[1] - p[1] * q[0])


def reflect(point, vertex, other):
    direction = sub(other, vertex)
    scale = sp.factor(
        2 * dot(sub(point, vertex), direction) / dot(direction, direction)
    )
    return vec(*(2 * vertex[i] + scale * direction[i] - point[i] for i in (0, 1)))


def center(p, q, r):
    first, second = sub(q, p), sub(r, p)
    d = 2 * det(first, second)
    first_sq, second_sq = dot(first, first), dot(second, second)
    return vec(
        p[0] + (first_sq * second[1] - first[1] * second_sq) / d,
        p[1] + (first[0] * second_sq - first_sq * second[0]) / d,
    )


def equal_angle(a, b, c, d):
    return sp.factor(det(a, b) * dot(c, d) - dot(a, b) * det(c, d))


def residuals(points):
    def line(x, y):
        return sub(points[y], points[x])

    return {
        "∠(BD,BE) = ∠(FO,FI)": equal_angle(
            line("B", "D"), line("B", "E"), line("F", "O"), line("F", "I")
        ),
        "∠(BE,CE) = ∠(BO,BF)": equal_angle(
            line("B", "E"), line("C", "E"), line("B", "O"), line("B", "F")
        ),
        "AW = IO": sp.factor(
            dot(line("A", "W"), line("A", "W")) - dot(line("I", "O"), line("I", "O"))
        ),
    }


def main():
    # BC is horizontal, its incircle has center (0,1) and radius 1.
    # The second tangents out of B=(-u,0), C=(v,0) meet at A.
    B, C, I = vec(-u, 0), vec(v, 0), vec(0, 1)
    m, n = 2 * u / (u * u - 1), -2 * v / (v * v - 1)
    x = sp.factor(-(m * u + n * v) / (m - n))
    A = vec(x, m * (x + u))
    D, E = reflect(C, B, I), reflect(B, C, I)
    F, O, W = center(A, B, I), center(A, B, C), center(A, D, E)
    pts = dict(A=A, B=B, C=C, D=D, E=E, F=F, I=I, O=O, W=W)
    actual = residuals(pts)
    checks = {
        "A on tangent through B": sp.factor(A[1] - m * (A[0] + u)),
        "A on tangent through C": sp.factor(A[1] - n * (A[0] - v)),
        "AB tangent at radius one": sp.factor((1 - m * u) ** 2 - (1 + m * m)),
        "AC tangent at radius one": sp.factor((1 + n * v) ** 2 - (1 + n * n)),
    }
    for label, triangle in {"F": "ABI", "O": "ABC", "W": "ADE"}.items():
        radii = [
            dot(sub(pts[a], pts[label]), sub(pts[a], pts[label])) for a in triangle
        ]
        checks[label + " equal radii 1"] = sp.factor(radii[0] - radii[1])
        checks[label + " equal radii 2"] = sp.factor(radii[0] - radii[2])
    if any(checks.values()) or any(actual.values()):
        raise ValueError({k: str(r) for k, r in (checks | actual).items() if r != 0})
    audit = read(OUTPUT / "transcript-audit.json")
    (case,) = [c for c in audit["cases"] if c["name"] == NAME]
    pending = {
        r["goal"]
        for r in case["context"]["steps"]
        if not r["status"].startswith("certified")
    }
    if pending != set(actual):
        raise ValueError("The selected transcript or its unresolved goals changed")
    sample = {u: sp.Rational(4, 3), v: sp.Rational(3, 2)}
    numeric = {k: vec(*(x.subs(sample) for x in value)) for k, value in pts.items()}
    sides = [
        dot(sub(numeric[a], numeric[b]), sub(numeric[a], numeric[b]))
        for a, b in ("AC", "AB", "BC")
    ]
    if not (sides[0] > sides[1] > sides[2] > 0 and sides[1] + sides[2] > sides[0]):
        raise ValueError(
            "Negative control does not start with the source side ordering and an acute triangle"
        )
    changed = dict(numeric)
    for point in ("F", "W"):
        changed[point] = vec(numeric[point][0] + 1, numeric[point][1])
    negative = residuals(changed)
    if not all(negative.values()):
        raise ValueError(
            "A displaced-center control unexpectedly satisfies an equality"
        )
    evidence = dict(
        case=NAME,
        proof_sha256=case["proof_sha256"],
        translation_sha256=digest(
            REPO
            / "problems/latvia/geometry_translated/national/1992-93_43/extra/grade11/p1.txt"
        ),
        source="acute triangle with the internal incenter, D and E the stated reflections, F the supplied circumcenter of ABI",
        normalization="Set the incircle radius to one and its tangency with BC to (0,0). A lies above BC, B=(-u,0), C=(v,0), I=(0,1). For acute B,C the half-angle cotangents satisfy u,v>1.",
        domain="Nondegenerate triangles with the stated acute angles, distinct points for each angle, and defined circumcircles. The printed side ordering AC>AB>BC gives u<v and excludes the equal-side collapses.",
        points={k: list(map(str, p)) for k, p in pts.items()},
        construction_residuals={k: str(a) for k, a in checks.items()},
        goal_residuals={k: str(a) for k, a in actual.items()},
        metric="cross(a,b)*dot(c,d) - dot(a,b)*cross(c,d) for two directed line angles modulo pi, or difference of squared lengths",
        negative_control=dict(
            u=str(sample[u]),
            v=str(sample[v]),
            squared_sides=list(map(str, sides)),
            intervention="Shift both F and W one unit horizontally with the other named points fixed",
            residuals={k: str(a) for k, a in negative.items()},
        ),
    )
    write(OUTPUT / "circumcenter-certificate.json", evidence)
    print(
        "Verified",
        len(actual),
        "symbolic goals and",
        len(checks),
        "construction identities",
    )


if __name__ == "__main__":
    main()
