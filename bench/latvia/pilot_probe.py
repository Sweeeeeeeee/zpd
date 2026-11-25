"""Probe root auxiliary proposals on CPU without running deduction."""

import argparse
import hashlib
import json
import os
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.fresh_drawings import MIN_DISTANCE
from bench.latvia.pilot_comparison import EXAMPLES, EXAMPLE_NAMES, SETTINGS, STUDY, TRANSLATIONS, pilot_members, read_register
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, freeze, sha256
from bench.latvia.translation_status import problem_line
from pipeline.check_figure import check_figure
from pipeline.tools import ProofState

SEEDS = 5
TOOLS = ("transformer", "heuristics")
BUILT = {"all_goals_hold", "goal_failed"}
PROBE_SOURCES = ("ddar/rule_config.py", "pipeline/check_figure.py", "pipeline/tools.py",
                 "pipeline/transformer_tool.py", "pipeline/translate.py")


def study_inputs():
    archive = STUDY / "completed/original-inputs.json"
    manifest = json.loads(archive.read_text())
    plan = ROOT / "results/latvia-domain-plan.json"
    if sha256(plan) != manifest["configuration_manifest_sha256"]:
        raise ValueError("The plan does not match the original scan manifest")
    sources = manifest["solver_sources"]
    model_sources = [name for name in sources if name.startswith("geo-lm/geo_lm/")]
    inspected_sources = {name: sources[name] for name in sorted([*PROBE_SOURCES, *model_sources])}
    if any(sha256(ROOT / name) != digest for name, digest in inspected_sources.items()):
        raise ValueError("The proposer, model or figure checker differs from the frozen scan")
    with TemporaryDirectory() as directory:
        configs = Path(directory)
        freeze(configs)
        if sha256(configs / "manifest.json") != sha256(plan):
            raise ValueError("The preset configurations or checkpoint changed")
        combined = [json.loads((configs / f"{key}-combined.json").read_text()) for key in SETTINGS]
    settings = combined[0]
    options = {tool: settings["tools"][tool]["options"] for tool in TOOLS}
    branches = settings["search"]["branching"]
    if any(config["proposer_order"] != list(TOOLS)
           or config["search"]["branching"] != branches
           or config["tools"]["ddar"]["options"]["seed"] != 0
           or any(config["tools"][tool]["options"] != options[tool] for tool in TOOLS)
           for config in combined):
        raise ValueError("The six combined configurations do not share a root proposal protocol")

    working_set = read_register(TRANSLATIONS / "working_set.csv")
    status = read_register(TRANSLATIONS / "status.csv")
    frozen = manifest["problems"]
    members = pilot_members(working_set, status, set(frozen))
    cases = []
    for member in members:
        if member["in_frozen_scan"]:
            name = member["name"]
            text = problem_line(TRANSLATIONS / (name.removeprefix("latvia/") + ".txt"))
            if not text or hashlib.sha256(text.encode()).hexdigest() != frozen[name]:
                raise ValueError(f"The pilot formalization differs from the frozen scan for {name}")
            cases.append((name, "pilot", text))
    for name in EXAMPLE_NAMES:
        text = problem_line(ROOT / f"problems/examples/{name}.txt")
        if not text or text != json.loads((EXAMPLES / f"{name}.json").read_text())["text"]:
            raise ValueError(f"Example text differs from its archived runs for {name}")
        cohort = "negative_control" if name == "wrong_translation" else "examples"
        cases.append((f"examples/{name}", cohort, text))

    packages = {name: version(name) for name in manifest["packages"]}
    model = options["transformer"]["checkpoint"]
    return cases, dict(original_manifest_sha256=sha256(archive), plan_sha256=sha256(plan),
                       checkpoint_sha256=sha256(ROOT / model), source_hashes=inspected_sources,
                       python=platform.python_version(), packages=packages, hash_seed=0, cpu_threads=1,
                       draws=list(range(SEEDS)), proposal_seed=0, minimum_distance=MIN_DISTANCE,
                       proposer_order=list(TOOLS), proposer_options=options, branch_limit=branches)


def drawing_record(check):
    if not check.built:
        return dict(seed=check.seed, outcome="unbuilt", error=check.error)
    if not check.goals:
        raise ValueError("A built draw lacks its goal checks")
    if check.min_distance is not None and check.min_distance < MIN_DISTANCE:
        outcome = "degenerate"
    else:
        outcome = "all_goals_hold" if all(check.goals.values()) else "goal_failed"
    return dict(seed=check.seed, outcome=outcome, goals=check.goals)


def draw(text):
    return [drawing_record(check) for check in check_figure(text, seeds=SEEDS)]


def set_proposal_context(state):
    from newclid.jgex.formulation import JGEXFormulation
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    formulation = JGEXFormulation.from_text(state.text())
    setup_only = JGEXFormulation(name="check", setup_clauses=formulation.setup_clauses, goals=())
    state.builder = JGEXProblemBuilder(rng=0).with_problem(setup_only)
    state.problem_setup = state.builder.build(max_attempts_to_satisfy_goals_numerically=1)


def unique_offers(tools, state):
    offers = {}
    for tool in tools:
        proposals = tool.run(state) or []
        for rank, proposal in enumerate(proposals, 1):
            offer = offers.setdefault(proposal.clauses,
                                     dict(tool_rank={}, combined_rank=len(offers) + 1, proposal=proposal))
            if tool.name in offer["tool_rank"] or proposal.source != tool.name:
                raise ValueError(f"Duplicate or mislabeled offer from {tool.name}")
            offer["tool_rank"][tool.name] = rank
            if tool.name == "transformer":
                offer["model_text"] = proposal.note
    return list(offers.values())


def probe_case(name, cohort, text, tools, branch_limit):
    root = draw(text)
    seed_zero = root[0]["outcome"]
    row = dict(name=name, cohort=cohort, formalization_sha256=hashlib.sha256(text.encode()).hexdigest(),
               root_drawings=root, seed_0_eligible=seed_zero in BUILT, offers=[])
    if not row["seed_0_eligible"]:
        return row
    state = ProofState.from_text(text)
    set_proposal_context(state)
    model = tools[0]
    dropped_before = model.untranslatable
    for offer in unique_offers(tools, state):
        proposal = offer.pop("proposal")
        extension = state.child(proposal).text()
        row["offers"].append(dict(clauses=list(proposal.clauses), **offer,
                                  in_first_branches=offer["combined_rank"] <= branch_limit,
                                  drawings=draw(extension)))
    row["finished_untranslatable_model_hypotheses"] = model.untranslatable - dropped_before
    return row


def summarize(rows):
    groups = {}
    for cohort in ("pilot", "examples", "negative_control"):
        group = [row for row in rows if row["cohort"] == cohort]
        totals = Counter()
        by_tool = {name: Counter() for name in TOOLS}
        for row in group:
            row_by_tool = {name: Counter() for name in TOOLS}
            root_ok = {draw["seed"] for draw in row["root_drawings"] if draw["outcome"] in BUILT}
            root_true = {draw["seed"] for draw in row["root_drawings"] if draw["outcome"] == "all_goals_hold"}
            for offer in row["offers"]:
                comparable = [draw for draw in offer["drawings"] if draw["seed"] in root_ok]
                constructed = {draw["seed"] for draw in comparable if draw["outcome"] in BUILT}
                keep_goal = {draw["seed"] for draw in comparable if draw["outcome"] == "all_goals_hold"} & root_true
                ranks = offer["tool_rank"]
                first_tool = next(tool for tool in TOOLS if tool in ranks)
                totals.update(unique_offers=1, shared_offers=int(len(ranks) > 1))
                for tool in ranks:
                    row_by_tool[tool].update(
                        offers=1, exact_unique_in_combined=int(tool == first_tool),
                        in_combined_branch_limit=int(offer["in_first_branches"] and tool == first_tool),
                        eligible_seed_draws=len(comparable), built_seed_draws=len(constructed),
                        seed_zero_builds=int(0 in constructed), builds_on_some_seed=int(bool(constructed)),
                        builds_on_all_seeds=int(constructed == root_ok),
                        root_goal_true_seed_draws=len(root_true), preserved_goal_draws=len(keep_goal),
                    )
            for tool, counts in row_by_tool.items():
                by_tool[tool].update(counts)
                by_tool[tool].update(cases_with_offer=int(counts["offers"] > 0),
                                     cases_with_buildable_offer=int(counts["builds_on_some_seed"] > 0))
        groups[cohort] = dict(cases=len(group), seed_0_eligible=sum(row["seed_0_eligible"] for row in group),
                              unique_offers=totals["unique_offers"], shared_offers=totals["shared_offers"],
                              tools={name: dict(sorted(stats.items())) for name, stats in by_tool.items()})
    return groups


def measure():
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Run with PYTHONHASHSEED=0 to fix Newclid predicate ordering")
    import torch
    from pipeline.tools import HeuristicsTool
    from pipeline.transformer_tool import TransformerTool

    cases, protocol = study_inputs()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    options = protocol["proposer_options"]
    tools = [TransformerTool(**options["transformer"], device="cpu"), HeuristicsTool(**options["heuristics"])]
    with torch.inference_mode():
        rows = [probe_case(*case, tools, protocol["branch_limit"]) for case in cases]
    return dict(protocol=protocol, cohorts=summarize(rows), cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=STUDY / "pilot/root-probe.json")
    args = parser.parse_args()
    write_json(args.output, measure())


if __name__ == "__main__":
    main()
