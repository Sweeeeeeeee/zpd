"""Replay printed midpoint and circumradius deductions against the submitted figure."""

import re
from fractions import Fraction


PRINTED_POINT = re.compile(r"[A-Z](?:_[a-z_]|[₀-₉])*")
REFERENCE = re.compile(r"(.+?) \[([A-Z]*[0-9]+)\]")
STEP = re.compile(r"(\d+)\.\s*\|\s*(.+?) =\((r\d+) [^()]+\)> (.+)")


def printed(name):
    subscripts = "₀₁₂₃₄₅₆₇₈₉"
    return name[0].upper() + "".join(subscripts[int(c)] if c.isdigit() else "_" + c for c in name[1:])


def replay(problem, proof, allowed_rules):
    """Return checked numbered steps or the first limit of this replay language."""
    givens, point_names = set(), {}
    setup, goal = problem.split(" ? ")
    for clause in setup.split("; "):
        names, rhs = clause.split(" = ")
        point_names.update((printed(n), n) for n in names.split())
        call = rhs.split()
        if call[0] == "circle" and len(call) == 5:
            givens.add(("circle", call[1], tuple(sorted(call[2:]))))
        if call[0] == "midpoint" and len(call) == 4:
            givens.add(("midp", call[1], tuple(sorted(call[2:]))))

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
        left, right = value.split(" = ")
        if ":" in left:
            a, b = left.split(":")
            return proportion(points(a, 2), points(b, 2), Fraction(right))
        return proportion(points(left, 2), points(right, 2), Fraction(1))

    def follows(rule, premise, conclusion):
        if rule not in allowed_rules or conclusion[0] != "length":
            return False
        _, left, right, scale = conclusion
        kind, center, vertices = premise
        if rule == "r72" and kind == "circle":
            radii = [tuple(sorted((center, p))) for p in vertices]
            return left != right and left in radii and right in radii and scale == 1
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
        else:
            return pending("Step replay currently supports length and midpoint goals.")
        known, steps = {}, []
        assumptions, rest = proof.split("## Assumptions:", 1)[1].split("# Goals", 1)
        goals, proof_text = rest.split("# Proof:", 1)
        body, appendix = proof_text.split("# Appendix: AR deductions:", 1)
        if appendix.strip() != "End of proof.":
            return pending("The transcript includes an algebra appendix outside the current rule replay.")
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
            number, cite, rule, conclusion = match.groups()
            source = REFERENCE.fullmatch(cite)
            output = REFERENCE.fullmatch(conclusion)
            if not source or not output:
                return pending("A proof step has unsupported premises or references.")
            premise, source_id = source.groups()
            statement, target_id = output.groups()
            parsed = fact(statement)
            if (source_id not in known or known[source_id] != fact(premise) or target_id in known or
                    (rule == "r51") != (":" in statement) or
                    target_id != str(int(number)) or not follows(rule, known[source_id], parsed)):
                return pending("A proof step did not follow from its cited premise under the selected rules.")
            steps.append({"step": int(number), "rule": rule, "premise": source_id, "conclusion": statement})
            known[target_id] = parsed
        printed_goal, ref = goals.strip().split(" : Proved ")
        if (not re.fullmatch(r"\[(?:C)?\d+\]", ref) or known.get(ref[1:-1]) != target or
                fact(printed_goal) != target):
            return pending("The cited final fact could not be matched to the submitted goal.")
        return {"status": "verified", "steps": steps, "goal_reference": ref}
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        return pending("The printed facts are outside the current step-replay language.")
