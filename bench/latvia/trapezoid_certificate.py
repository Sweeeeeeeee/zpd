"""Check the missing ratio explanation and verify the trapezoid's Euclidean goal."""

import sympy as sp
from bench.latvia.printed_ar_audit import audit, entail
from bench.latvia.python_midpoint_control import digest, read, write
from bench.latvia.trapezoid_trace import NATIVE, OUTPUT


def certificate():
    native = read(NATIVE)
    proof = native["cells"]["m"]["proof"]
    checks = audit(proof)
    if len(checks) != 8 or any(r["status"] != "certified" for r in checks):
        raise ValueError("Unexpected native algebra steps")
    (step,) = [r for r in checks if r["goal"] == "AM = AD"]
    given = step["premises"]
    necessary = {p: entail(step["goal"], [q for q in given if q != p])[0] for p in given}
    if any(s != "outside_span" for s in necessary.values()):
        raise ValueError("Unexpected redundancy in this ratio explanation")
    # In the oblique basis AD, AB, A=(0,0), D=(1,0), B=(0,1),
    # C=(t,1). The Gram entries represent an arbitrary Euclidean basis.
    t, uu, uv, vv = sp.symbols("t uu uv vv", real=True)
    U, V = sp.Matrix([1, 0]), sp.Matrix([0, 1])
    C = t * U + V
    K = C / (t + 1)
    E = V / (t + 1)
    M = -U
    det = lambda a, b: sp.det(sp.Matrix.hstack(a, b))
    W = E - M
    G = sp.Matrix([[uu, uv], [uv, vv]])
    dot = lambda a, b: (a.T * G * b)[0]
    H = M + 2 * dot(U, W) / dot(W, W) * W
    equations = {
        "K_on_AC": det(K, C),
        "K_on_BD": det(K - V, U - V),
        "EK_parallel_BC": det(K - E, C - V),
        "M_on_CE": det(M - E, C - E),
        "M_on_AD": det(M, U),
        "H_on_CE": det(H - E, C - E),
        "DH_perpendicular_CE": dot(U - H, C - E),
        "AH_squared_minus_AD_squared": dot(H, H) - dot(U, U),
    }
    residuals = {k: str(sp.factor(v)) for k, v in equations.items()}
    if any(v != "0" for v in residuals.values()):
        raise ValueError(residuals)
    historical = {}
    for seed in (0, 4):
        path = OUTPUT / f"reconstructed-{seed}.json"
        row = read(path)
        local = audit(row["proof"])
        historical[str(seed)] = dict(record_sha256=digest(path), replacements=row["rebuilt"], algebra=local)
    data = dict(
        native_sha256=digest(NATIVE),
        native_ar_steps=checks,
        ratio_step=step,
        ratio_leave_one_out=necessary,
        affine_positions={
            "C": "t U + V",
            "K": "C/(t+1)",
            "E": "V/(t+1)",
            "M": "-U",
            "H": "M + 2 (U·W)/(W·W) W",
            "W": "E-M",
        },
        conditions=["U,V independent", "t != 0", "t != -1"],
        residuals=residuals,
        python_reconstructed=historical,
    )
    write(OUTPUT / "certificate.json", data)


if __name__ == "__main__":
    certificate()
