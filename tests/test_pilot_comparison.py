import json
import unittest
from collections import Counter
from types import SimpleNamespace

from bench.latvia.pilot_comparison import EXAMPLES, STUDY, TRANSLATIONS, compare, pilot_members, transformer_invocation
from bench.latvia.pilot_probe import summarize, unique_offers
from pipeline.tools import AuxConstruction


class PilotComparisonTests(unittest.TestCase):
    def test_published_comparison_matches_raw_archive(self):
        outcome = compare(STUDY / "completed", TRANSLATIONS, EXAMPLES)
        published = json.loads((STUDY / "pilot/summary.json").read_text())
        self.assertEqual(outcome, published)
        pilot = {r["name"] for r in outcome["pilot_members"] if r["in_frozen_scan"]}
        self.assertEqual((len(outcome["pilot_members"]), len(pilot)), (10, 9))
        originals = outcome["pilot_originals"]
        self.assertEqual(len(originals), 18)
        for run in originals.values():
            self.assertEqual(run["runs"], 9)
            self.assertFalse(run["added_point_proofs"])
        self.assertEqual(len(originals["no_similarity-deduction"]["proved"]), 3)
        self.assertEqual(len(originals["no_similarity-combined"]["proved"]), 2)
        self.assertTrue(all(not row["combined_only"] and not row["heuristics_only"]
                            for row in outcome["pilot_matched_policies"].values()))
        retries = outcome["pilot_targeted_retries"].values()
        self.assertEqual(sum(row["runs"] for row in retries), 12)
        self.assertTrue(all(not row["proved"] for row in retries))
        invocations = Counter()
        for run in originals.values():
            invocations.update(run.get("transformer_invocations", {}))
        self.assertEqual(invocations, {"called": 10, "not_called": 10, "unknown": 34})
        point_witnesses = outcome["corpus_original_point_proofs"]
        self.assertEqual(len({row["name"] for row in point_witnesses}), 2)
        self.assertFalse(pilot.intersection(row["name"] for row in point_witnesses))
        self.assertEqual(outcome["archived_examples"]["paired_cells"], 30)

    def test_missing_counter_is_unknown(self):
        self.assertEqual(transformer_invocation({"tool_calls": {}}), "unknown")
        self.assertEqual(transformer_invocation({"tool_calls": {"transformer": 0}}), "not_called")
        self.assertEqual(transformer_invocation({"tool_calls": {"transformer": 1}}), "called")

    def test_pilot_members_follow_archive_and_preserve_current_registry_stage(self):
        working_set = {"a": {"pilot": "yes"}, "b": {"pilot": "yes"}, "c": {"pilot": ""}}
        status = {name: {**row, "stage": "accepted"} for name, row in working_set.items()}
        self.assertEqual(pilot_members(working_set, status, {"b", "c"}), [
            {"name": "a", "in_frozen_scan": False, "registry_stage": "accepted"},
            {"name": "b", "in_frozen_scan": True, "registry_stage": "accepted"},
        ])
        status["b"]["pilot"] = ""
        with self.assertRaisesRegex(ValueError, "Pilot flags disagree"):
            pilot_members(working_set, status, {"b", "c"})


class PilotProbeTests(unittest.TestCase):
    def test_identical_offers_are_shared_but_keep_transformer_first(self):
        transformer = SimpleNamespace(name="transformer", run=lambda _: [
            AuxConstruction(("same",), "transformer", note="raw"),
        ])
        heuristics = SimpleNamespace(name="heuristics", run=lambda _: [
            AuxConstruction(("different",), "heuristics"),
            AuxConstruction(("same",), "heuristics"),
        ])
        shared, other = unique_offers([transformer, heuristics], None)
        self.assertEqual(shared["tool_rank"], {"transformer": 1, "heuristics": 2})
        self.assertEqual(shared["proposal"].source, "transformer")
        self.assertEqual(shared["combined_rank"], 1)
        self.assertEqual(other["combined_rank"], 2)

    def test_seed_comparison_uses_only_roots_that_build_and_checks_goals_separately(self):
        row = {"cohort": "pilot", "seed_0_eligible": True,
               "root_drawings": [{"seed": 0, "outcome": "all_goals_hold"},
                                 {"seed": 1, "outcome": "unbuilt"},
                                 {"seed": 2, "outcome": "goal_failed"}],
               "offers": [{"tool_rank": {"transformer": 1}, "in_first_branches": True,
                           "drawings": [{"seed": 0, "outcome": "goal_failed"},
                                        {"seed": 1, "outcome": "all_goals_hold"},
                                        {"seed": 2, "outcome": "unbuilt"}]}]}
        stats = summarize([row])["pilot"]["tools"]["transformer"]
        self.assertEqual(stats["eligible_seed_draws"], 2)
        self.assertEqual(stats["built_seed_draws"], 1)
        self.assertEqual(stats["root_goal_true_seed_draws"], 1)
        self.assertEqual(stats["preserved_goal_draws"], 0)
        self.assertEqual(stats["builds_on_some_seed"], 1)
        self.assertEqual(stats["builds_on_all_seeds"], 0)

    def test_published_probe_counts_match_recorded_drawings(self):
        report = json.loads((STUDY / "pilot/root-probe.json").read_text())
        self.assertEqual(summarize(report["cases"]), report["cohorts"])
        self.assertEqual([report["cohorts"][group]["cases"] for group in ("pilot", "examples", "negative_control")],
                         [9, 4, 1])
        pilot = report["cohorts"]["pilot"]
        self.assertEqual(pilot["seed_0_eligible"], 8)
        model = pilot["tools"]["transformer"]
        self.assertEqual((model["offers"], model["seed_zero_builds"], model["builds_on_all_seeds"]), (32, 27, 27))
        controls = [row for row in report["cases"] if row["cohort"] == "negative_control"]
        self.assertTrue(all(draw["outcome"] == "goal_failed" for draw in controls[0]["root_drawings"]))
        for row in report["cases"]:
            self.assertEqual([draw["seed"] for draw in row["root_drawings"]], report["protocol"]["draws"])
            for rank, offer in enumerate(row["offers"], 1):
                self.assertEqual(offer["combined_rank"], rank)
                self.assertEqual(offer["in_first_branches"], rank <= report["protocol"]["branch_limit"])
                self.assertEqual([draw["seed"] for draw in offer["drawings"]], report["protocol"]["draws"])
