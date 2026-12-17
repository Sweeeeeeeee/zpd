"""Recognize construction pairs that can represent a second intersection."""


SECANT_LINES = {"on_line", "on_pline", "on_tline", "on_aline"}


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
