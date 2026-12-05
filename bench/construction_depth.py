"""Salīdzina sākuma figūras konstrukciju dziļumu ar IMO un Latvijas NNV skolēnu punktiem."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from newclid.jgex.clause import is_numerical_argument
from newclid.jgex.formulation import JGEXFormulation

from bench.dataset import without_reference_auxiliaries
from bench.imo_student_scores import compare, shorter_first

ROOT = Path(__file__).resolve().parents[1]
IMO = ROOT / "results/local-cpu/imo"
NNV = ROOT / "results/latvia-audit/official-scores/nnv-2025-round5"


def goal_depth(problem):
    """Brīvam punktam dziļums ir 0. Katrs no tā atkarīgais būvējums to palielina par 1."""
    figure = JGEXFormulation.from_text(without_reference_auxiliaries(problem))
    depths = {}
    for clause in figure.setup_clauses:
        new = {name.partition("@")[0] for name in clause.points}
        if not new or new.intersection(depths):
            raise ValueError(f"Neskaidras jaunā punkta definīcijas: {clause}")
        parents = {arg for construction in clause.constructions for arg in construction.args
                   if not is_numerical_argument(arg)} - new
        if not parents.issubset(depths):
            raise ValueError(f"Konstrukcijā ir nedefinēti punkti: {parents - depths.keys()}")
        level = 1 + max((depths[p] for p in parents), default=-1)
        depths.update(dict.fromkeys(new, level))

    targets = {arg for goal in figure.goals for arg in goal.args if not is_numerical_argument(arg)}
    if not targets or not targets.issubset(depths):
        raise ValueError("Mērķī jābūt sākuma figūrā definētiem punktiem")
    return max(depths[p] for p in targets)


def score_pairs(items):
    counts = Counter()
    for left, right in combinations(items, 2):
        difference = left["punktu_summa"] - right["punktu_summa"]
        prediction = shorter_first(left["dziļumi"], right["dziļumi"])
        if not difference:
            counts["vienādi punkti"] += 1
        elif not prediction:
            counts["neizšķirti"] += 1
        else:
            counts["sakrita" if prediction * difference > 0 else "pretēji"] += 1
    return counts


def cohorts():
    source = json.loads((IMO / "scanner.json").read_text())["records"]
    figures = {row["id"]: row["input"] for row in source}
    for edition in compare(IMO)["editions"]:
        yield f'IMO {edition["year"]}', [
            {"uzdevums": item["number"], "punktu_summa": item["total"],
             "dziļumi": sorted({goal_depth(figures[i]) for i in item["ids"]})}
            for item in edition["items"]
        ]

    scores = json.loads((NNV / "scores.json").read_text())["items"]
    for book in (1, 2):
        cases = json.loads((NNV / f"homework{book}/inputs.json").read_text())["cases"]
        marks = {s["item"]: s for s in scores if s["homework"] == book}
        if len(cases) != len(marks) or {c["item"] for c in cases} != marks.keys():
            raise ValueError(f"NNV {book}. mājasdarba uzdevumi neatbilst punktu tabulai")
        yield f"NNV {book}. mājasdarbs", [
            {"uzdevums": marks[c["item"]]["homework_item"],
             "punktu_summa": marks[c["item"]]["total_points"],
             "dziļumi": [goal_depth(c["formalization"])]}
            for c in cases
        ]


if __name__ == "__main__":
    for label, items in cohorts():
        print(label)
        print(json.dumps({"uzdevumi": items, "pāri": score_pairs(items)}, ensure_ascii=False))
