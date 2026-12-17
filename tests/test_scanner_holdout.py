"""Source-domain checks do not run the solver or evaluate the target."""
from hashlib import sha256

import pytest

from bench.scanner_holdout import check_segment_divisions
from bench.scanner_placement_preflight import draw_case
from bench.scanner_placements import (
    check_drawing, convex, inside_triangle, internal_bisector, opposite, ray, scalene, segment,
)


def test_empty_placement_constraints_accept_finite_figures_with_arbitrary_names():
    problem = "p q = segment p q; m = midpoint m p q ? cong m p m q"
    review = {"placement_review": {"draft_sha256": sha256(problem.encode()).hexdigest(), "checks": []}}
    figure = [["p", 0, 0], ["q", 2, 0], ["m", 1, 0]]
    assert check_drawing(review, {"input": problem, "original_figure": figure}) == []
    with pytest.raises(ValueError):
        check_drawing(review, {"input": problem, "original_figure": [["p", float("inf"), 0]]})


def test_endpoint_distances_distinguish_the_two_sides_of_a_line_segment():
    source = {"point": "x", "from": "a", "to": "b", "parameter": "1/3"}
    check_segment_divisions("x = rconst a b a x 3/1, rconst b a b x 3/2", [source])
    with pytest.raises(ValueError, match="signed segment division"):
        check_segment_divisions("x = rconst a b a x 3/1, rconst a b b x 3/4", [source])
    check_segment_divisions("x = rconst a b a x 3/1, rconst a b b x 3/4",
                            [{**source, "parameter": "-1/3"}])


def test_agreeing_projection_does_not_establish_that_a_point_is_on_the_line():
    source = {"point": "x", "from": "a", "to": "b", "parameter": "1/2"}
    with pytest.raises(ValueError, match="signed segment division"):
        check_segment_divisions("x = rconst a b a x 1/1, rconst a b b x 1/1", [source])


def test_source_branch_checks_detect_wrong_intersections():
    a, b, c = 0j, 2+0j, 2j
    assert internal_bisector(1+1j, a, b, c)
    for wrong in (-1-1j, 1-1j, 1+0.5j):
        assert not internal_bisector(wrong, a, b, c)
    with pytest.raises(ValueError, match="Sakrīt punkti"):
        internal_bisector(a, a, b, c)
    assert convex(a, b, 2+2j, c)
    assert not convex(a, 2+2j, b, c)
    assert opposite(a, b, 1+1j, 1-1j)
    assert not opposite(a, b, 1+1j, 2+1j)
    assert not opposite(a, b, 1+1j, 1+0j)
    assert segment(1+0j, a, b)
    assert not segment(b, a, b)
    assert segment(b, a, b, closed=True)
    assert not segment(3+0j, a, b, closed=True)


def test_convexity_rejects_a_star_with_consistent_local_turns():
    pentagon = (0j, 3+0j, 4+2j, 1+4j, -1+2j)
    assert convex(*pentagon)
    assert convex(*reversed(pentagon))
    assert not convex(*(pentagon[i] for i in (0, 2, 4, 1, 3)))


def test_ray_and_triangle_interior_enforce_source_side_of_boundary():
    a, b, c = 0j, 2+0j, 2j
    assert ray(3+0j, a, b)
    assert not ray(-1+0j, a, b)
    assert not ray(1+1j, a, b)
    assert inside_triangle(0.5+0.5j, a, b, c)
    assert inside_triangle(0.5+0.5j, a, c, b)
    assert not inside_triangle(1+1j, a, b, c)
    assert not inside_triangle(1.5+1.5j, a, b, c)
    assert not scalene(a, b, c)
    assert scalene(a, b, 3j)


def test_saved_figure_check_binds_to_reviewed_input_and_ignores_outcome():
    text = "synthetic input for placement check"
    row = {"placement_review": {"draft_sha256": sha256(text.encode()).hexdigest(),
                                "checks": [["different q b", "Q and B must differ."]]}}
    data = {"input": text, "original_figure": [["a", 0, 0], ["b", 1, 0], ["c", 0, 1], ["q", 1, 0]],
            "independently_verified": True}
    assert check_drawing(row, data) == ["Q and B must differ."]
    data["original_figure"][-1][1] = -1
    assert check_drawing(row, data) == []
    with pytest.raises(ValueError, match="ievade atšķiras"):
        check_drawing(row, {**data, "input": "a different input"})


def test_placement_preflight_keeps_same_drawing_when_goal_is_false():
    def run(goal):
        text = f"a b c = triangle a b c; p = midpoint p a b ? {goal}"
        row = {"revised_draft": text, "placement_review": {
            "draft_sha256": sha256(text.encode()).hexdigest(),
            "checks": [["open_segment p a b", "P lies inside AB."]],
        }}
        return draw_case("preview", row, [0], attempt_limit=3)["drawings"][0]

    valid = run("cong a p p b")
    invalid = run("cong a p a b")
    assert valid["status"] == "drawing_and_goal_passed"
    assert invalid["status"] == "numeric_goal_failed"
    assert valid["selected_attempt"] == invalid["selected_attempt"] == 1
    assert valid["figure_sha256"] == invalid["figure_sha256"]


def test_reviewed_export_uses_exact_input_and_preserves_every_original_group(tmp_path):
    import json

    from bench.scanner_holdout import decision_template, draft_targets, export_reviewed

    review = {"cohort_sha256": "frozen", "latvian": [
        {"id": "a", "construction_draft": "a b = segment a b", "goal_drafts": ["cong a b a b"]},
        {"id": "b"},
    ], "usamo": [{"id": "c"}]}
    decisions = decision_template(draft_targets(review))
    decisions["latvian"]["a"].update(decision="include", reason="Source conditions checked.")
    decisions["latvian"]["b"].update(decision="exclude", reason="Area condition unavailable.")
    decisions["usamo"]["c"].update(decision="exclude", reason="Center not acceptable.")
    output = tmp_path / "accepted"
    export_reviewed(review, decisions, output)
    assert (output / "latvian-inputs.txt").read_text() == "a\na b = segment a b ? cong a b a b\n"
    assert json.loads((output / "latvian-groups.json").read_text()) == {"a": ["a"], "b": []}
    assert json.loads((output / "usamo-groups.json").read_text()) == {"c": []}
    plan = json.loads((output / "reviewed-inputs.json").read_text())
    assert plan["decisions"]["usamo"]["c"]["reason"] == "Center not acceptable."
    assert len(plan["files_sha256"]) == 4

    review["latvian"][0]["goal_drafts"][0] = "cong b a b a"
    stale = tmp_path / "stale"
    with pytest.raises(ValueError, match="hash does not match"):
        export_reviewed(review, decisions, stale)
    assert not stale.exists()


def test_reviewed_scanner_rejects_goals_reassigned_to_a_different_group(tmp_path):
    import json

    from bench.scanner_holdout import MANIFEST, check_prepared_inputs, decision_template, draft_targets, export_reviewed
    from bench.scanner_reviewed import reviewed_placements

    review = check_prepared_inputs(json.loads(MANIFEST.read_text()))
    drafts = draft_targets(review)
    decisions = decision_template(drafts)
    included = {"1990_p5", "2008_p2"}
    for cohort, groups in decisions.items():
        for ident, decision in groups.items():
            decision.update(decision="include" if cohort == "usamo" and ident in included else "exclude",
                            reason="Synthetic review for the plan test.")
    directory = tmp_path / "plan"
    export_reviewed(review, decisions, directory)
    dataset = directory / "usamo-inputs.txt"
    groups_path = directory / "usamo-groups.json"
    plan_path = directory / "reviewed-inputs.json"
    names_and_inputs = dataset.read_text().splitlines()
    inputs = [{"id": name, "input": problem} for name, problem in
              zip(names_and_inputs[::2], names_and_inputs[1::2], strict=True)]
    assert set(reviewed_placements(dataset, plan_path, inputs)) == included

    groups = json.loads(groups_path.read_text())
    groups["1990_p5"], groups["2008_p2"] = groups["2008_p2"], groups["1990_p5"]
    groups_path.write_text(json.dumps(groups))
    plan = json.loads(plan_path.read_text())
    plan["files_sha256"][groups_path.name] = sha256(groups_path.read_bytes()).hexdigest()
    plan_path.write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="included goals differ"):
        reviewed_placements(dataset, plan_path, inputs)


def test_latvian_circle_positions_and_source_checks_are_orientation_invariant():
    from bench.scanner_placements import PREDICATES, placement_reviews

    inside = PREDICATES["inside_circumcircle"]
    outside = PREDICATES["outside_circumcircle"]
    a, b, c = 0j, 2+0j, 2j
    assert inside(1+1j, a, b, c)
    assert inside(1+1j, a, c, b)
    assert outside(3+3j, a, b, c)
    assert not inside(a, a, b, c) and not outside(a, a, b, c)
    with pytest.raises(ValueError, match="nenosaka"):
        inside(1+1j, a, b, 4+0j)
    reviews = placement_reviews("latvian")
    assert len(reviews) == 21
    nonparallel = PREDICATES["nonparallel"]
    assert nonparallel(a, b, b, c) and nonparallel(b, a, c, b)
    assert not nonparallel(a, b, c, c + b)
    group = "latvia/regional/2024-25_75/grade10/p3"
    assert reviews[group+"-goal1"]["placement_review"]["checks"] == reviews[group+"-goal2"]["placement_review"]["checks"]
    assert reviews[group+"-goal1"]["placement_review"]["draft_sha256"] != reviews[group+"-goal2"]["placement_review"]["draft_sha256"]


def test_circle_placement_requires_the_nearer_of_two_segment_intersections():
    from bench.scanner_placements import nearer_circle_hit

    assert nearer_circle_hit(1 + 0j, 0j, 4 + 0j, 2 + 1j)
    assert nearer_circle_hit(1 + 0j, 0j, 3 + 0j, 2 + 1j)
    assert not nearer_circle_hit(3 + 0j, 0j, 4 + 0j, 2 + 1j)
    assert not nearer_circle_hit(1 + 0j, 0j, 2 + 0j, 2 + 1j)
    assert not nearer_circle_hit(2 + 0j, 0j, 4 + 0j, 2 + 1j)


def test_selected_source_figure_is_reused_when_adding_an_auxiliary():
    from hashlib import sha256

    from bench.scanner_source_drawing import add_auxiliary_to_source_drawing, select_source_drawing
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import nc_problem_is_valid

    setup = "a b c = triangle a b c; m = midpoint m b c"
    true_problem = setup + " ? cong b m m c"
    false_problem = setup + " ? cong a b a c"

    def review(problem):
        return {"placement_review": {"draft_sha256": sha256(problem.encode()).hexdigest(),
                                      "checks": [["acute a b c", "ABC is acute."]]}}

    picked = select_source_drawing(true_problem, review(true_problem), JGEXProblemBuilder(rng=0), 32)
    wrong = select_source_drawing(false_problem, review(false_problem), JGEXProblemBuilder(rng=0), 32)
    assert picked.setup is not None and wrong.setup is not None
    assert picked.coordinates == wrong.coordinates and picked.attempt == wrong.attempt
    assert nc_problem_is_valid(picked.setup) and not nc_problem_is_valid(wrong.setup)

    child = add_auxiliary_to_source_drawing(picked.setup, ["n = midpoint n a b"], JGEXProblemBuilder(rng=0))
    assert child.points[:-1] == picked.setup.points
    assert child.goals == picked.setup.goals
    assert str(child.points[-1].name) == "n" and nc_problem_is_valid(child)


def test_reviewed_scanner_can_build_the_regional_disk_case_at_seed_31():
    from bench.scanner_placements import check_drawing, placement_reviews
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from pipeline.tools import DDARTool, ProofState

    case = placement_reviews("latvian")["latvia/regional/2000-01_51/grade12/p2"]
    problem = case["revised_draft"]
    engine = DDARTool(source_review=case["placement_review"], seed=31)
    setup = engine._build_with_source_review(ProofState.from_text(problem), JGEXProblemBuilder(rng=31))
    points = [[str(point.name), float(point.num.x), float(point.num.y)] for point in setup.points]
    assert check_drawing(case, {"input": problem, "original_figure": points}) == []
