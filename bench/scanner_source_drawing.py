"""Choose a source-conforming original figure before looking at its goal."""
from dataclasses import dataclass

from bench.scanner_placements import check_drawing


@dataclass
class SourceDrawing:
    setup: object | None
    coordinates: list | None
    rejected: list
    attempt: int | None


def select_source_drawing(problem, review, builder, limit):
    from newclid.jgex.formulation import JGEXFormulation

    figure = JGEXFormulation.from_text(problem)
    bare = JGEXFormulation(name="problem", setup_clauses=figure.setup_clauses, goals=())
    builder.with_problem(bare)
    rejected = []
    for attempt in range(1, limit + 1):
        try:
            setup = builder.build(max_attempts_to_satisfy_goals_numerically=1)
        except ValueError as error:
            rejected.append({"attempt": attempt, "reason": str(error)[:240]})
            continue
        coords = [[str(point.name), float(point.num.x), float(point.num.y)] for point in setup.points]
        failed = check_drawing(review, {"input": problem, "original_figure": coords})
        if failed:
            rejected.append({"attempt": attempt, "placement_failures": failed})
            continue
        return SourceDrawing(setup.with_new(new_goals=figure.goals), coords, rejected, attempt)
    return SourceDrawing(None, None, rejected, None)


def add_auxiliary_to_source_drawing(original, clauses, builder):
    """Construct auxiliary points without regenerating the accepted original figure."""
    from newclid.jgex.clause import JGEXClause
    from newclid.jgex.to_newclid import add_clause_to_problem

    updated = original
    for clause in JGEXClause.from_str("; ".join(clauses)):
        updated, _ = add_clause_to_problem(updated, clause, defs=builder.jgex_defs, rng=builder.rng,
                                           max_attempts=builder.max_attempts_per_clause)
    return updated
