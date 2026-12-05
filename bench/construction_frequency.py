"""Cik bieži parauga palīgpunktu var uzminēt, zinot tikai sākuma punktu skaitu?"""
from collections import Counter, defaultdict
from pathlib import Path

from bench.eval_proposers import construction

DATA = Path(__file__).resolve().parents[1] / "data/genesisgeo"


def examples(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            prompt, target = line.split("<aux>", 1)
            setup, _ = prompt.split("?")
            points = sum(len(clause.partition(":")[0].split()) for clause in setup.split(";"))
            yield points, construction(target.partition(";")[0])


def evaluate(train, validation):
    frequencies = defaultdict(Counter)
    for points, reference in examples(train):
        if reference is not None:
            frequencies[points][reference] += 1
    # Resolve equally frequent guesses by their spelling, independently of validation.
    guesses = {
        points: sorted(counts, key=lambda answer: (-counts[answer], answer))[:4]
        for points, counts in frequencies.items()
    }
    n = top_one = top_four = 0
    for points, reference in examples(validation):
        candidates = guesses.get(points, [])
        n += 1
        top_one += reference in candidates[:1]
        top_four += reference in candidates
    return n, top_one, top_four


if __name__ == "__main__":
    n, first, four = evaluate(DATA / "train.txt", DATA / "val.txt")
    print(f"Pirmā izvēle {first}/{n}. Kāda no četrām izvēlēm {four}/{n}.")
