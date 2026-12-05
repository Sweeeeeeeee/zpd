"""Pārbauda apmācības un validācijas datu pārklāšanos.

Palaišana no repozitorija saknes: python -m datagen.audit_genesisgeo_split
"""

import gzip
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "genesisgeo"
SAMPLE_SIZE = 200
CRITERIA = (
    "Sākuma figūras precīzs pieraksts",
    "Sākuma figūra pēc normalizēšanas",
    "Figūra un mērķis pēc normalizēšanas",
    "Figūra, mērķis un palīgkonstrukcija pēc normalizēšanas",
)


def example_keys(line):
    """Numurē punktus ieviešanas secībā un sakārto deklarācijas nosacījumus."""
    statement, aux_separator, aux = line.partition("<aux>")
    initial, goal_separator, goal = statement.partition("?")
    if not aux_separator or not goal_separator or not aux.strip():
        raise ValueError(f"Nederīga GenesisGeo rinda: {line!r}")

    point_ids = {}

    def predicate(text):
        name, *arguments = text.split()
        return name, tuple(point_ids.get(arg, arg) for arg in arguments)

    def declarations(text):
        columns = [clause.split(":", 1) for clause in text.split(";") if clause.strip()]
        groups = [(points.split(), predicates) for points, predicates in columns]
        for points, _ in groups:
            for point in points:
                point_ids.setdefault(point, len(point_ids))
        return tuple(
            (
                tuple(point_ids[point] for point in points),
                tuple(sorted((predicate(p) for p in predicates.split(",") if p.strip()), key=repr)),
            )
            for points, predicates in groups
        )

    figure = declarations(initial)
    problem = figure, predicate(goal)
    return initial.strip(), figure, problem, (problem, declarations(aux))


def main():
    with gzip.open(DATA / "val.txt.gz", "rt", encoding="utf-8") as stream:
        validation_rows = [example_keys(line) for line in stream]
    validation_columns = list(zip(*validation_rows, strict=True))
    validation_keys = [set(keys) for keys in validation_columns]
    overlaps = [set() for _ in CRITERIA]
    with gzip.open(DATA / "train.txt.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            for key, candidates, matched in zip(example_keys(line), validation_keys, overlaps, strict=True):
                if key in candidates:
                    matched.add(key)

    for label, keys, matched in zip(CRITERIA, validation_columns, overlaps, strict=True):
        hits = [i for i, key in enumerate(keys, 1) if key in matched]
        sample = [str(i) for i in hits if i <= SAMPLE_SIZE]
        rows = f" Rindu numuri izlasē {', '.join(sample)}." if sample else ""
        print(
            f"{label}. Validācijā {len(hits)}/{len(keys)}, "
            f"izlasē {len(sample)}/{min(len(keys), SAMPLE_SIZE)}.{rows}"
        )


if __name__ == "__main__":
    main()
