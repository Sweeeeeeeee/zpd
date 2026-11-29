"""Supply the geometrically proved internal-bisector relation missing in the 2023 trace."""

import sympy as sp

from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, write
from bench.latvia.restore_historical_algebra import restore, verify_equations

NAME = "latvia/tst/2023_imo/day2/p5"
DIRECTORY = DOMAIN / "mapper-transfer/exports" / NAME
LEMMA = "AB:AC = BX:CX"


def main():
    source = REPO / "problems/latvia/geometry_translated/tst/2023_imo/day2/p5.txt"
    (line,) = [
        r for r in source.read_text().splitlines() if r and not r.startswith("#")
    ]
    if "j = incenter j a b c; x = on_line x b c, on_line x a j;" not in line:
        raise ValueError("The source no longer constructs X on the internal A-bisector")
    # Put A at the origin and its internal bisector on the positive x-axis.
    # A rational chart parametrizes unit vectors along the two sides.
    b, c, t = sp.symbols("b c t", positive=True)
    cosine, sine = (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)
    B = sp.Matrix([b * cosine, b * sine])
    C = sp.Matrix([c * cosine, -c * sine])
    X = (c * B + b * C) / (b + c)
    differences = {
        "unit_direction": cosine**2 + sine**2 - 1,
        "AB_squared": B.dot(B) - b**2,
        "AC_squared": C.dot(C) - c**2,
        "X_on_internal_bisector": X[1],
        "BX_squared": (X - B).dot(X - B) - (b / (b + c)) ** 2 * (C - B).dot(C - B),
        "CX_squared": (X - C).dot(X - C) - (c / (b + c)) ** 2 * (C - B).dot(C - B),
        "AB_squared_CX_squared_minus_AC_squared_BX_squared": b * b * (X - C).dot(X - C)
        - c * c * (X - B).dot(X - B),
    }
    residuals = {k: sp.factor(value) for k, value in differences.items()}
    if any(residuals.values()):
        raise ValueError(residuals)
    wrong = (B + C) / 2
    negative = sp.factor(
        (b * b * (wrong - C).dot(wrong - C) - c * c * (wrong - B).dot(wrong - B)).subs(
            {b: 2, c: 3, t: sp.Rational(1, 3)}
        )
    )
    if not negative:
        raise ValueError("Displaced X control failed")
    graphfile = DIRECTORY / "sas.json"
    source_graph = read(graphfile)["result"]
    original = read(DIRECTORY / "sas-restored.json")
    if any(original["goals"].values()) or LEMMA in source_graph["assumptions"]:
        raise ValueError("The reference no longer needs this construction consequence")
    restored = restore(
        dict(source_graph, assumptions=[*source_graph["assumptions"], LEMMA])
    )
    verify_equations(restored)
    if not all(restored["goals"].values()) or restored["unresolved"]:
        raise ValueError("The added lemma did not complete this graph")
    write(
        DIRECTORY / "sas-geometric-restoration.json",
        dict(
            original_graph_sha256=digest(graphfile),
            prior_restoration_sha256=digest(DIRECTORY / "sas-restored.json"),
            source_sha256=digest(source),
            lemma=LEMMA,
            parameters="b=AB>0, c=AC>0, t=tan(BAX/2) between 0 and 1. The direction of AX bisects the internal angle at A.",
            B=list(map(str, B)),
            C=list(map(str, C)),
            X=list(map(str, map(sp.factor, X))),
            witness="X = (cB+bC)/(b+c) is on BC and on the positive internal bisector. Distinct positive lengths reduce the squared residual to the asserted ordinary ratio.",
            residuals={k: str(value) for k, value in residuals.items()},
            negative_control=dict(
                AB=2, AC=3, t="1/3", X="midpoint of BC", ratio_residual=str(negative)
            ),
            restored=restored,
        ),
    )
    print(
        "One additional verified angle-bisector consequence recovers all",
        len(restored["goals"]),
        "goals",
    )


if __name__ == "__main__":
    main()
