"""Check source-geometric conclusions left open by algebraic traceback restoration."""

from pathlib import Path

import sympy as sp

from bench.latvia.python_midpoint_control import ARCHIVE, DOMAIN, REPO, digest, read, sha, write
from bench.latvia.translation_status import problem_line

CASE = "latvia/national/2020-21_71/grade09/p4"
OUTPUT = DOMAIN / "historical-trace-restoration/incircle-certificate.json"


def certificate():
    path = REPO / "problems/latvia/geometry_translated/national/2020-21_71/grade09/p4.txt"
    text = problem_line(path)
    if (
        sha(text.encode()) != read(ARCHIVE / "original-inputs.json")["problems"][CASE]
        or text.partition("?")[2].strip() != "perp k b1 b1 a1"
    ):
        raise ValueError("Unexpected frozen incircle statement")
    s, t = sp.symbols("s t", real=True)

    def contact(parameter):
        return sp.Matrix([1 - parameter**2, 2 * parameter]) / (1 + parameter**2)

    u = sp.Matrix([1, 0])
    v, w = contact(s), contact(t)
    # The tangents at V and W have equations V·X = W·X = 1.
    system = sp.Matrix.vstack(v.T, w.T)
    a = (system.inv() * sp.ones(2, 1)).applyfunc(sp.factor)
    # BC is the tangent at U, hence vertical. Intersect x=A_x with UW.
    multiplier = sp.factor((a[0] - u[0]) / (w[0] - u[0]))
    k = (u + multiplier * (w - u)).applyfunc(sp.factor)
    det = lambda x, y: x[0] * y[1] - x[1] * y[0]
    derived = {
        "V_on_circle": v.dot(v) - 1,
        "W_on_circle": w.dot(w) - 1,
        "A_on_tangent_V": a.dot(v) - 1,
        "A_on_tangent_W": a.dot(w) - 1,
        "AK_parallel_BC": k[0] - a[0],
        "K_on_UW": det(k - u, w - u),
        "VK_perpendicular_VU": (k - v).dot(u - v),
    }
    residuals = {name: str(sp.factor(value)) for name, value in derived.items()}
    if any(value != "0" for value in residuals.values()):
        raise ValueError(residuals)
    # Move K one unit along the vertical through A, away from the line UW.
    displaced = sp.factor((k + sp.Matrix([0, 1]) - v).dot(u - v))
    if displaced == 0:
        raise ValueError("Negative control should break the perpendicularity")
    return dict(
        case=CASE,
        formalization_sha256=sha(text.encode()),
        checker_sha256=digest(Path(__file__)),
        normalization="I=(0,0), radius=1, U=A1=(1,0), V=B1, W=C1",
        parameter="P(z)=((1-z^2)/(1+z^2),2z/(1+z^2)); V=P(s), W=P(t)",
        conditions=["s,t real and nonzero", "s != t", "1+s*t != 0"],
        tangent_determinant=str(sp.factor(system.det())),
        A=list(map(str, a)),
        K=list(map(str, k)),
        defining_residuals=residuals,
        displaced_K_dot_product=str(displaced),
    )


def checked_source(name, goals):
    path = REPO / "problems/latvia/geometry_translated" / (name.removeprefix("latvia/") + ".txt")
    text = problem_line(path)
    frozen = read(ARCHIVE / "original-inputs.json")["problems"][name]
    if sha(text.encode()) != frozen or text.partition("?")[2].strip().split("; ") != goals:
        raise ValueError("The source or goal text differs from the original")
    return frozen


def axis_incenter():
    name = "latvia/school/1999-00_50/grade09/p4"
    goals = ["cong i i1 i m", "cong i i2 i m", "cong i i3 i m"]
    signature = checked_source(name, goals)
    d, t = sp.symbols("d t", positive=True)
    sine = 2 * t / (1 + t * t)
    cosine = (1 - t * t) / (1 + t * t)
    vertex, center = sp.Matrix([0, 0]), sp.Matrix([d, 0])
    direction = sp.Matrix([cosine, sine])
    m = d * cosine * direction
    k = sp.Matrix([m[0], -m[1]])
    radius = d * sine
    point = sp.Matrix([d - radius, 0])
    delta = point - center
    normals = sp.Matrix([-sine, cosine])
    residuals = {
        "unit_direction": direction.dot(direction) - 1,
        "M_is_foot": (center - m).dot(direction),
        "K_is_foot": (center - k).dot(sp.Matrix([cosine, -sine])),
        "IM_is_original_radius": (m - center).dot(m - center) - radius**2,
        "J_equal_distances_from_AM_and_MK": (m[0] - point[0]) + normals.dot(point - vertex),
        "IJ_squared_minus_IM_squared": delta.dot(delta) - (m - center).dot(m - center),
    }
    values = {label: str(sp.factor(v)) for label, v in residuals.items()}
    if set(values.values()) != {"0"}:
        raise ValueError(values)
    return dict(
        case=name,
        formalization_sha256=signature,
        goals=goals,
        parameters=["d=vertex-to-incenter distance > 0", "0<t<1, t=tan(one quarter of the vertex angle)"],
        sine_half_angle=str(sine),
        cosine_half_angle=str(cosine),
        I=["d", "0"],
        J=["d-d*sin(theta)", "0"],
        residuals=values,
        application="Apply the same identity at A, B and C. Their perpendicular distances to the original triangle's sides equal its inradius.",
        branch="The new center is on the interior axis between the vertex and the base; its inward distances to all three sides agree.",
    )


def adjacent_bisectors():
    name = "latvia/school/2015-16_66/grade07/p2"
    goals = ["perp o x o y"]
    signature = checked_source(name, goals)
    t = sp.symbols("t", real=True, nonzero=True)
    u = sp.Matrix([1, 0])
    v = sp.Matrix([1 - t * t, 2 * t]) / (1 + t * t)
    x, y = (u + v) / 2, (v - u) / 2
    residuals = {
        "unit_B": v.dot(v) - 1,
        "X_on_AB_midpoint": (2 * x - u - v).dot(2 * x - u - v),
        "Y_on_BC_midpoint": (2 * y - v + u).dot(2 * y - v + u),
        "OX_dot_OY": x.dot(y),
    }
    values = {k: str(sp.factor(w)) for k, w in residuals.items()}
    wrong_branch = sp.factor(x.dot(x))
    if set(values.values()) != {"0"} or wrong_branch == 0:
        raise ValueError(values)
    return dict(
        case=name,
        formalization_sha256=signature,
        goals=goals,
        parameters=["OA=OB=OC=1 and C=-A", "real t != 0, finite, so B is distinct from A and C"],
        reasons=[
            "The internal bisector of each isosceles triangle goes to the midpoint of its opposite side.",
            "The directions of the bisectors are u+v and v-u.",
        ],
        residuals=values,
        wrong_ray_parallel_dot_product=str(sp.factor(x.dot(x))),
    )


if __name__ == "__main__":
    write(OUTPUT, certificate())
    write(
        OUTPUT.with_name("school-source-certificates.json"),
        dict(checker_sha256=digest(Path(__file__)), cases=[axis_incenter(), adjacent_bisectors()]),
    )
