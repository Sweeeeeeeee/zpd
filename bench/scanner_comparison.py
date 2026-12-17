"""Compare the two policies in an existing scanner report without starting a search."""
import argparse
import json
import math
from pathlib import Path

from bench.scanner_placements import check_drawing, figure_points, placement_reviews


POLICIES = ("deduction", "one_point")


def proof_checked(result):
    if result.get("independently_verified") is not True:
        return False
    goal_check = result.get("goal_certificate")
    step_check = result.get("transcript_check")
    proof = result.get("proof")
    if (result.get("status") != "transcript" or not isinstance(proof, str) or not proof.strip()
            or not isinstance(goal_check, dict) or goal_check.get("status") != "verified"
            or not isinstance(step_check, dict) or step_check.get("status") != "verified"):
        raise ValueError("Rezultātā atzīmēts pārbaudīts pierādījums, bet trūkst soļu vai mērķa pārbaudes.")
    if result.get("aux") and result.get("proof_uses_auxiliary") is False:
        if result.get("trace_level") != 1:
            raise ValueError("Izdrukai ar sākotnēji dotajiem punktiem jāatbilst I līmenim.")
    elif result.get("aux"):
        auxiliary = result.get("auxiliary_certificate")
        if (not isinstance(auxiliary, dict) or auxiliary.get("status") != "verified"
                or [entry.get("clauses") for entry in result["aux"]] != [[auxiliary.get("clause")]]):
            raise ValueError("Rezultātā atzīmēts pārbaudīts pierādījums, bet trūkst palīgpunkta pamatojuma.")
    return result.get("within_easy_limits") is not False


def check_group_figures(goals, records, inputs, reviews):
    """Compare the drawings actually recorded for every goal and policy of a group."""
    first_figure = first_setup = None
    issues = []
    for key in goals:
        for policy in POLICIES:
            result = records[policy][key]
            try:
                text = result.get("input")
                if not isinstance(text, str) or inputs[key] != text or " ? " not in text:
                    raise ValueError("Nav apstiprināma saistība ar krājuma ievadi.")
                setup = text.partition(" ? ")[0]
                figure = figure_points(result.get("original_figure"))
                declared = {p for clause in setup.split(";") for p in clause.partition("=")[0].split()}
                if set(figure) != declared:
                    raise ValueError("Sākuma figūras punktu vārdi atšķiras no ievades.")
                if first_figure is None:
                    first_setup, first_figure = setup, figure
                elif setup != first_setup or figure != first_figure:
                    raise ValueError("Atšķiras sākuma konstrukcija vai saglabātās koordinātas.")
                if key in reviews:
                    failed = check_drawing(reviews[key], result)
                    if failed:
                        raise ValueError(" ".join(failed))
            except (KeyError, ValueError) as exc:
                issues.append({"id": key, "policy": policy, "reason": str(exc)})
    return issues


def compare(report, domain, algebra, groups=None, *, check_figures=False):
    ids = [row["id"] for row in report["inputs"]]
    if not ids or len(ids) != len(set(ids)) or not all(isinstance(s, str) and s for s in ids):
        raise ValueError("Ievadu sarakstā vajadzīgi unikāli uzdevumu identifikatori.")
    if groups is None:
        groups = {key: [key] for key in ids}
    if not isinstance(groups, dict) or not all(
        isinstance(key, str) and key and isinstance(members, list) and all(isinstance(s, str) for s in members)
        for key, members in groups.items()
    ):
        raise ValueError("Grupu datnē katram uzdevumam norādi visu tā mērķu identifikatoru sarakstu.")
    members = [key for group in groups.values() for key in group]
    if len(set(members)) != len(members) or set(members) != set(ids):
        raise ValueError("Katram ievades identifikatoram jābūt tieši vienā grupā.")
    input_ids = set(members)
    outcomes = {p: {} for p in POLICIES}
    records = {p: {} for p in POLICIES}
    inputs = {row["id"]: row.get("input") for row in report["inputs"]}
    reviews = placement_reviews("latvian", "usamo") if check_figures else {}
    times = {p: [] for p in POLICIES}
    calls = dict.fromkeys(POLICIES, 0)
    errors = dict.fromkeys(POLICIES, 0)
    for row in report["results"]:
        policy = row["policy"]
        if row["domain"] != domain or row["ar_mode"] != algebra or policy not in outcomes:
            continue
        key, result = row["id"], row["result"]
        if key not in input_ids or key in outcomes[policy]:
            raise ValueError("Mērījumu rindās ir lieks vai atkārtots identifikators.")
        status = result.get("status")
        if not isinstance(status, str) or not status:
            raise ValueError("Mērījuma rindai nav galīgā statusa.")
        outcomes[policy][key] = proof_checked(result)
        if check_figures:
            records[policy][key] = result
        if status != "invalid_input":
            calls[policy] += 1
            elapsed = result.get("local_elapsed_s")
            if elapsed is not None:
                if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
                    raise ValueError("Nederīgs kopējā laika mērījums.")
                times[policy].append(elapsed)
        errors[policy] += status == "engine_error"
    if not any(outcomes.values()):
        raise ValueError("Šim teorēmu un algebras režīmam datnē nav mēģinājumu.")
    rows = []
    for key, goals in groups.items():
        figure_issues = []
        if not goals:
            outcome = "excluded"
        elif not all(all(g in outcomes[p] for g in goals) for p in POLICIES):
            outcome = "incomplete"
        else:
            if check_figures:
                figure_issues = check_group_figures(goals, records, inputs, reviews)
            if figure_issues:
                outcome = "unmatched_figure"
            else:
                left, right = (all(outcomes[p][g] for g in goals) for p in POLICIES)
                outcome = {(True, True): "both", (False, True): "gain", (True, False): "loss", (False, False): "neither"}[left, right]
        pair = {"id": key, "outcome": outcome}
        if check_figures:
            pair["source_placement_reviews"] = [g for g in goals if g in reviews]
            pair["figure_issues"] = figure_issues
        rows.append(pair)
    labels = ["both", "gain", "loss", "neither", "incomplete", "excluded"]
    if check_figures:
        labels.append("unmatched_figure")
    counts = {name: sum(row["outcome"] == name for row in rows) for name in labels}
    timing = {}
    for p, samples in times.items():
        ordered = sorted(samples)
        # One request per submitted goal. Preserve an unknown p95 if any actual call lacks a duration.
        p95 = ordered[(95 * len(ordered) + 99) // 100 - 1] if ordered and len(ordered) == calls[p] else None
        timing[p] = {"calls": calls[p], "timed": len(ordered), "p95_local_s": p95, "engine_errors": errors[p]}
    return {"domain": domain, "algebra": algebra, "groups": len(groups), "counts": counts,
            "net_in_complete_pairs": counts["gain"] - counts["loss"], "times": timing, "pairs": rows}


def main():
    parser = argparse.ArgumentParser(description="Salīdzināt divus jau pabeigtus skenera režīmus pēc pārbaudītiem pierādījumiem.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--domain", default="full")
    parser.add_argument("--ar", default="all")
    parser.add_argument("--groups", type=Path, help="JSON: uzdevums un visi tā mērķi. Tukšu grupu saglabā saucējā.")
    parser.add_argument("--check-figures", action="store_true", help="Pārbaudīt vienādu sākuma figūru un reģistrētos avotu novietojumus.")
    parser.add_argument("--json", action="store_true", help="Izvadīt arī katra uzdevuma rezultātu mašīnlasāmi")
    args = parser.parse_args()
    try:
        groups = json.loads(args.groups.read_text()) if args.groups else None
        result = compare(json.loads(args.report.read_text()), args.domain, args.ar, groups,
                         check_figures=args.check_figures)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"Neizdevās salīdzināt mērījumus: {exc}\n")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    c = result["counts"]
    print(f"Uzdevumi: {result['groups']}. Abos režīmos pārbaudīts pierādījums: {c['both']}.")
    print(f"Palīgpunkta meklēšanas ieguvumi: {c['gain']}; zaudējumi: {c['loss']}. "
          f"Starpība pabeigtajos pāros: {result['net_in_complete_pairs']:+d}.")
    print(f"Abos bez pārbaudīta pierādījuma: {c['neither']}. Nepilni pāri: {c['incomplete']}. Izslēgti: {c['excluded']}.")
    if args.check_figures:
        print(f"Nesalīdzināmi sākuma figūras dēļ: {c['unmatched_figure']}. Pamatojumus rāda --json.")
    for p, timing in result["times"].items():
        value = timing["p95_local_s"]
        p95 = "nav nosakāma" if value is None else f"{value:.2f} s"
        print(f"{p}: vietējā izsaukuma 95. procentile {p95} "
              f"({timing['timed']}/{timing['calls']} laiki). Dzinēja kļūdas: {timing['engine_errors']}.")


if __name__ == "__main__":
    main()
