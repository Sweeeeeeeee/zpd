"""Relate supplied assignments to rule literals, lookup tables and declared repetition constraints."""

from collections import Counter

from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write
from ddar.engine import prepare_rule
from ddar.rule_config import RULES_BY_ID
from newclid.rule_matching.mapping_matcher import SYMBOLIC_PREDICATE_TYPES_NAMES

OUTPUT = DOMAIN / "explicit-rule-witnesses"
INITIAL = DOMAIN / "frontier-rule-check"


def main():
    initial = read(INITIAL / "summary.json")["cases"]
    results = read(OUTPUT / "summary.json")["cases"]
    cases = {}
    for name, observed in results.items():
        ref = INITIAL / "records" / (name + ".json")
        path = OUTPUT / "records" / (name + ".json")
        old = read(ref)["result"]
        new = read(path)["result"]
        saved = old["check"]
        rule = prepare_rule(RULES_BY_ID[old["rule"]])
        if (
            list(rule.premises_txt) != saved["rule_premises"]
            or list(rule.conclusions_txt) != saved["rule_conclusions"]
        ):
            raise ValueError(
                "The archived declaration does not match the installed one"
            )
        variables = set(rule.variables)
        assigned = saved["valid"]["mapping"]
        literal = [k for k in assigned if k not in variables and not k[0].isalpha()]
        if any(assigned[k] != k for k in literal):
            raise ValueError("Literal assignment changed")
        indices = new.get("indices", {})
        symbolic = [
            p for p in rule.premises if p.name in SYMBOLIC_PREDICATE_TYPES_NAMES
        ]
        inspected = indices.get("premises", [])
        for declared, seen in zip(symbolic, inspected):
            if (
                str(declared.name) != seen["predicate"]
                or list(declared.variables) != seen["variables"]
            ):
                raise ValueError("Premise index order changed")
        rejected = [p["predicate"] for p in inspected if not p["compatible"]]
        outcome = observed["status"]
        if literal:
            reason = "literal_not_enumerated"
        elif indices.get("repeat_in_assignment") and not indices["allow_repetition"]:
            reason = "repeated_assignment_forbidden"
        elif rejected:
            reason = "assignment_missing_from_premise_index"
        elif indices and not indices["index_complete"]:
            reason = "mapper_returned_before_all_indices"
        elif "index_error" in new:
            reason = "index_inspection_censored"
        elif indices:
            reason = "assignment_compatible_with_inspected_indices"
        else:
            reason = "index_unavailable"
        cases[name] = dict(
            ordinary=initial[name]["status"],
            supplied=outcome,
            explanation=reason,
            rule=old["rule"],
            missing_literals=sorted(literal),
            missing_from_indices=rejected,
            first_unbuilt_premise=(
                str(symbolic[len(inspected)].name)
                if indices and len(inspected) < len(symbolic)
                else None
            ),
            initial_sha256=digest(ref),
            repeat_sha256=digest(path),
        )
    table = Counter((v["ordinary"], v["supplied"]) for v in cases.values())
    omitted = Counter(
        v["explanation"]
        for v in cases.values()
        if v["ordinary"] == "valid_mapping_omitted_by_matcher"
    )
    write(
        OUTPUT / "index-analysis.json",
        dict(
            cases=cases,
            omitted_explanations=dict(omitted),
            paired_outcomes=[
                dict(original=a, supplied=b, count=n)
                for (a, b), n in sorted(table.items())
            ],
        ),
    )
    print("Supplied outcomes by original group", table)
    print("Eligible explanations of the 18 unreturned targets", omitted)


if __name__ == "__main__":
    main()
