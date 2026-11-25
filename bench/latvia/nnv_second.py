"""Unmeasured NNV 2024–25 round 5 second-homework candidates, score columns 5–8."""

EPSILON = 1e-8
SOURCE = ("https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/"
          "Arhivs/NNV/NNV_2024-2025/NNV_5_md_2.pdf")
SOURCE_SHA256 = "8b2e870e59e675714825c1753449ac6680238adb364a232e73a892072f053ce5"

FORMALIZATIONS = {
    5: (
        "a b c d = isquare a b c d; s = midpoint s a c; "
        "u = on_bline u a c; v = on_bline v b d; "
        "p = on_circle p u a, on_circle p v b; q = intersection_cc q u v p "
        "? coll s p q"
    ),
    6: (
        "a b c = triangle a b c; m = midpoint m b c; n = midpoint n a m; "
        "u = on_tline u a a c, on_bline u a n; p = intersection_lc p b u a; "
        "v = circle v b p m ? perp v m a m"
    ),
    7: (
        "o = free o; b = free b; c = on_circle c o b; "
        "a = on_tline a b o b, on_tline a c o c; "
        "k = between_bound k a b; l = between_bound l a c; "
        "p = on_line p k l, on_circle p o b; q = intersection_lc q k o p; "
        "s = on_line s b c, on_pline s k a c; t = on_line t b c, on_pline t l a b "
        "? cyclic p q s t"
    ),
    8: (
        "a b c = triangle a b c; f = midpoint f b c; "
        "u = on_tline u f b c, on_bline u a f; "
        "m = intersection_lc m b u a; n = intersection_lc n c u a; "
        "x = on_line x c m, on_line x b n; "
        "v = circle v b m x; w = circle w c n x; "
        "p = intersection_cc p v w x ? coll a f p"
    ),
}


def parallel(u, v):
    length_product = abs(u) * abs(v)
    return bool(length_product and abs((u.conjugate() * v).imag) <= EPSILON * length_product)


def perpendicular(u, v):
    length_product = abs(u) * abs(v)
    return bool(length_product and abs((u.conjugate() * v).real) <= EPSILON * length_product)


def collinear(a, b, p):
    return p == a or parallel(b - a, p - a)


def equal_lengths(a, b):
    return abs(a - b) <= EPSILON * max(a, b)


def midpoint(p, a, b):
    return a != b and abs(p - (a + b) / 2) <= EPSILON * abs(b - a)


def inside_segment(p, a, b):
    if a == b:
        return False
    t = (p - a) / (b - a)
    return abs(t.imag) <= EPSILON and EPSILON < t.real < 1 - EPSILON


def common_circle(center, reference, *points):
    radius = abs(reference - center)
    return radius > 0 and all(equal_lengths(abs(p - center), radius) for p in points)


def source_conditions(item, z):
    """Check statement premises before goal evaluation on a complete nondegenerate drawing."""
    a, b, c = (z[name] for name in "abc")
    if item == 5:
        d, s, u, v, p, q = (z[name] for name in "dsuvpq")
        return (
            perpendicular(b - a, c - b)
            and equal_lengths(abs(b - a), abs(c - b))
            and parallel(b - a, c - d)
            and parallel(c - b, d - a)
            and midpoint(s, a, c) and midpoint(s, b, d)
            and u != v and p != q
            and common_circle(u, a, c, p, q)
            and common_circle(v, b, d, p, q)
        )
    if item == 6:
        m, n, u, p, v = (z[name] for name in "mnupv")
        return (
            midpoint(m, b, c) and midpoint(n, a, m)
            and perpendicular(u - a, c - a)
            and inside_segment(p, a, b)
            and common_circle(u, a, n, p)
            and common_circle(v, b, p, m)
        )
    if item == 7:
        o, k, l, p, q, s, t = (z[name] for name in "oklpqst")
        return (
            perpendicular(b - o, a - b) and perpendicular(c - o, a - c)
            and common_circle(o, b, c, p, q)
            and inside_segment(k, a, b) and inside_segment(l, a, c)
            and p != q and collinear(k, l, p) and collinear(k, l, q)
            and inside_segment(s, b, c) and inside_segment(t, b, c)
            and parallel(s - k, c - a) and parallel(t - l, b - a)
        )
    if item == 8:
        f, u, m, n, x, v, w, p = (z[name] for name in "fumnxvwp")
        return (
            midpoint(f, b, c) and perpendicular(u - f, c - b)
            and common_circle(u, f, a, m, n)
            and inside_segment(m, a, b) and inside_segment(n, a, c)
            and collinear(c, m, x) and collinear(b, n, x)
            and v != w and p != x
            and common_circle(v, b, m, x, p)
            and common_circle(w, c, n, x, p)
        )
    raise KeyError(item)
