"""Recognize construction pairs that can represent a second intersection."""


SECANT_LINES = {"on_line", "on_pline", "on_tline", "on_aline"}


def expand_intersection(call):
    """Expand native intersections into their two defining loci."""
    operation, *points = call
    if operation == "intersection_cc":
        x, o, p, a = points
        return (["on_circle", x, o, a], ["on_circle", x, p, a])
    if operation == "intersection_lc":
        x, a, o, b = points
        return (["on_circle", x, o, b], ["on_line", x, a, b])
    forms = {"intersection_ll": "on_line", "intersection_lp": "on_pline", "intersection_lt": "on_tline"}
    other = forms.get(operation)
    if other is None:
        return (call,)
    x, a, b, *second = points
    return (["on_line", x, a, b], [other, x, *second])


def second_intersection(calls):
    if len(calls) != 2:
        return None
    # Put the circle first even when the line operation sorts before it.
    first, second = sorted(calls, key=lambda call: call[0] in SECANT_LINES)
    if first[0] == second[0] == "on_circle" and first[3] == second[3] and first[2] != second[2]:
        return first, second
    if second[0] in SECANT_LINES and first[0] in ("on_circle", "on_circum"):
        return first, second
    return None
