"""Replay supported geometric steps and exact constant-length ratios from their cited premises."""

import re
from collections import defaultdict
from fractions import Fraction

from bench.latvia.ar_audit import parse_appendix


PRINTED_POINT = re.compile(r"[A-Z](?:_[a-z_]|[₀-₉])*")
REFERENCE = re.compile(r"(.+?) \[([A-Z]*[0-9]+)\]")
STEP = re.compile(r"(\d+)\.\s*\|\s*(.+?) =\((r\d+ (?:[^()\r\n]|\([^()\r\n]*\))+|AR Deduction)\)> (.+)")


def printed(name):
    subscripts = "₀₁₂₃₄₅₆₇₈₉"
    return name[0].upper() + "".join(subscripts[int(c)] if c.isdigit() else "_" + c for c in name[1:])


def ratio_follows(premises, goal):
    """Prove a single equality of lengths up to a positive rational multiple."""
    if goal[0] != "length" or not premises or any(row[0] != "length" for row in premises):
        return False
    _, left, right, expected = goal
    links = defaultdict(list)
    for _, first, second, ratio in premises:
        if ratio <= 0 or first[0] == first[1] or second[0] == second[1]:
            return False
        # A ratio states first = ratio * second. Store distances from the left
        # segment as exact quotients, in both directions.
        links[first].append((second, ratio))
        links[second].append((first, 1 / ratio))
    if left not in links or right not in links:
        return False
    scale = {left: Fraction(1)}
    pending = [left]
    while pending:
        current = pending.pop()
        for other, factor in links[current]:
            value = scale[current] * factor
            if other in scale:
                if scale[other] != value:
                    return False
            else:
                scale[other] = value
                pending.append(other)
    return scale.get(right) == expected


def replay(problem, proof, allowed_rules, *, ratio_algebra=False):
    """Return checked numbered steps or the first limit of this replay language."""
    givens, point_names = set(), {}
    setup, goal = problem.split(" ? ")
    for clause in setup.split("; "):
        names, rhs = clause.split(" = ")
        point_names.update((printed(n), n) for n in names.split())
        for expression in rhs.split(", "):
            call = expression.split()
            if call[0] == "circle" and len(call) == 5:
                givens.add(("circle", call[1], tuple(sorted(call[2:]))))
            if call[0] == "midpoint" and len(call) == 4:
                givens.add(("midp", call[1], tuple(sorted(call[2:]))))
            if call[0] == "on_line" and len(call) == 4:
                givens.add(("coll", tuple(sorted(call[1:]))))

    def points(token, count):
        names = PRINTED_POINT.findall(token)
        if "".join(names) != token or len(names) != count:
            raise ValueError("unrecognized geometric object")
        return tuple(sorted(point_names[n] for n in names))

    def proportion(left, right, value):
        if left > right:
            left, right, value = right, left, 1 / value
        return "length", left, right, value

    def fact(value):
        if " is the circumcenter of the circle ●" in value:
            name, vertices = value.split(" is the circumcenter of the circle ●")
            return "circle", point_names[name], points(vertices, 3)
        if " is the midpoint of " in value:
            name, side = value.split(" is the midpoint of ")
            return "midp", point_names[name], points(side, 2)
        if value.endswith(" are collinear"):
            names = value.removesuffix(" are collinear").split(", ")
            if len(names) != 3 or len(set(names)) != 3:
                raise ValueError("Expected three distinct points")
            return "coll", tuple(sorted(point_names[name] for name in names))
        left, right = value.split(" = ")
        if ":" in left:
            a, b = left.split(":")
            return proportion(points(a, 2), points(b, 2), Fraction(right))
        return proportion(points(left, 2), points(right, 2), Fraction(1))

    def follows(rule, premises, conclusion):
        if rule not in allowed_rules:
            return False
        if rule == "r54" and conclusion[0] == "midp" and len(premises) == 2:
            _, center, vertices = conclusion
            halves = sorted(tuple(sorted((center, vertex))) for vertex in vertices)
            return (("coll", tuple(sorted((center, *vertices)))) in premises and
                    ("length", *halves, Fraction(1)) in premises)
        if len(premises) != 1:
            return False
        premise, = premises
        if rule == "r56" and premise[0] == "midp":
            _, center, vertices = premise
            return conclusion == ("coll", tuple(sorted((center, *vertices))))
        if conclusion[0] != "length" or premise[0] not in ("circle", "midp"):
            return False
        _, left, right, scale = conclusion
        kind, center, vertices = premise
        if rule == "r72" and kind == "circle":
            radii = [tuple(sorted((center, p))) for p in vertices]
            return left != right and left in radii and right in radii and scale == 1
        if rule == "r55" and kind == "midp":
            halves = {tuple(sorted((center, p))) for p in vertices}
            return left != right and {left, right} == halves and scale == 1
        if rule == "r51" and kind == "midp":
            lengths = {tuple(sorted((center, p))): 1 for p in vertices}
            lengths[vertices] = 2
            return (left != right and vertices in (left, right) and left in lengths and right in lengths
                    and Fraction(lengths[left], lengths[right]) == scale)
        return False

    def pending(reason):
        return {"status": "unchecked", "reason": reason}

    try:
        op, *args = goal.split()
        if op == "cong":
            target = proportion(tuple(sorted(args[:2])), tuple(sorted(args[2:])), Fraction(1))
        elif op == "midp":
            target = ("midp", args[0], tuple(sorted(args[1:])))
        elif op == "coll":
            target = ("coll", tuple(sorted(args)))
        else:
            return pending("Step replay currently supports length, midpoint and collinearity goals.")
        known, steps = {}, []
        assumptions, rest = proof.split("## Assumptions:", 1)[1].split("# Goals", 1)
        goals, proof_text = rest.split("# Proof:", 1)
        body, appendix = proof_text.split("# Appendix: AR deductions:", 1)
        algebra = {entry["step"]: entry for entry in parse_appendix(appendix, "live")}
        lines = [line.strip() for line in appendix.splitlines() if line.strip()]
        expected_lines = 1 + sum(2 + len(entry["premises"]) for entry in algebra.values())
        if not lines or lines[-1] != "End of proof." or len(lines) != expected_lines:
            return pending("The algebra appendix contains unrecognized text.")
        for line in assumptions.strip().splitlines():
            ref, text = line.split(" : ", 1)
            if not re.fullmatch(r"\[C\d+\]", ref) or ref[1:-1] in known:
                return pending("A printed assumption needs separate verification.")
            item = fact(text)
            if item not in givens:
                return pending("A printed assumption could not be matched to the input.")
            known[ref[1:-1]] = item
        for line in body.strip().splitlines():
            match = STEP.fullmatch(line.strip())
            if not match:
                return pending("A numbered inference is outside the midpoint and circumradius rule replay.")
            number, cite, label, conclusion = match.groups()
            output = REFERENCE.fullmatch(conclusion)
            sources = [REFERENCE.fullmatch(item) for item in re.split(r"(?<=\]), ", cite)]
            if not output or not all(sources):
                return pending("A proof step has unsupported premises or references.")
            statement, target_id = output.groups()
            parsed = fact(statement)
            ids = [source[2] for source in sources]
            texts = [source[1] for source in sources]
            if (target_id in known or target_id != str(int(number)) or
                    any(key not in known or known[key] != fact(text) for key, text in zip(ids, texts))):
                return pending("A proof step cites a missing or different fact.")
            if label == "AR Deduction":
                entry = algebra.pop(int(number), None)
                if (not ratio_algebra or not entry or entry["kind"] != "Ratio" or entry["goal"] != statement
                        or sorted(entry["premises"]) != sorted(texts)
                        or not ratio_follows([known[key] for key in ids], parsed)):
                    return pending("The cited length relations do not establish this ratio step in the selected mode.")
                step = {"rule": "AR:ratio", "premises": ids}
            else:
                rule = label.partition(" ")[0]
                if ((rule == "r51") != (":" in statement)
                        or not follows(rule, [known[key] for key in ids], parsed)):
                    return pending("A proof step did not follow from its cited premise under the selected rules.")
                step = {"rule": rule, **({"premise": ids[0]} if len(ids) == 1 else {"premises": ids})}
            steps.append({"step": int(number), **step, "conclusion": statement})
            known[target_id] = parsed
        if algebra:
            return pending("An algebra appendix entry has no matching numbered step.")
        printed_goal, ref = goals.strip().split(" : Proved ")
        if (not re.fullmatch(r"\[(?:C)?\d+\]", ref) or known.get(ref[1:-1]) != target or
                fact(printed_goal) != target):
            return pending("The cited final fact could not be matched to the submitted goal.")
        return {"status": "verified", "steps": steps, "goal_reference": ref}
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        return pending("The printed facts are outside the current step-replay language.")
