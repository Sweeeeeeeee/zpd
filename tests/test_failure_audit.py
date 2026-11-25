import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.failure_audit import audit, fresh_drawings, merge_pairs, scheduled_context, termination
from bench.latvia.fresh_drawings import END, FIRST, MIN_DISTANCE
from bench.latvia.restricted_budget import digest


class FailureAuditTests(unittest.TestCase):
    def test_fresh_drawings_keep_failed_goals_with_their_seed(self):
        row = {"name": "example", "formalization_sha256": "example-digest",
               "unbuilt": [], "degenerate": [], "failed_goals": [{"seed": FIRST, "goals": ["perp"]}],
               "all_goals_hold": END - FIRST - 1}
        doc = {"first_seed": FIRST, "exclusive_end_seed": END, "degenerate_distance": MIN_DISTANCE,
               "records": [row]}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "drawings.json"
            path.write_text(json.dumps(doc))
            self.assertEqual(fresh_drawings(path, {"example": "example-digest"}), {"example": row})
            row["unbuilt"] = [FIRST]
            path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, "Inconsistent seed outcomes"):
                fresh_drawings(path, {"example": "example-digest"})

    def test_scheduler_rejects_duplicate_cases_completed_before_change(self):
        with TemporaryDirectory() as folder:
            inputs = Path(folder) / "inputs.json"
            inputs.write_text("{}")
            execution = Path(folder) / "execution.json"
            execution.write_text(json.dumps({"input_sha256": hashlib.sha256(inputs.read_bytes()).hexdigest(),
                                             "completed_before_parallel": {"full": ["example", "example"]},
                                             "scheduled_cases": [], "solver_commit": "test"}))
            with self.assertRaisesRegex(ValueError, "coverage differs"):
                scheduled_context(execution, inputs, {("full", "example")})

    def test_termination_preserves_missing_outcome_and_different_limits(self):
        base = {"name": "example", "solved": False, "proof": None}
        for reason, expected in (
            (None, "unknown_termination"),
            ("time limit (60s)", "wall_time_limit"),
            ("load limit (120s)", "load_time_limit"),
            ("memory limit (2048 MB)", "memory_limit"),
            ("budget: 60 DDAR calls", "search_budget_limit"),
            ("not solved within depth 1", "depth_limited"),
            ("no usable proposals", "no_usable_proposals"),
            ("deduction engine failed: TypeError: unhashable type: 'LineMerge'", "line_merge_error"),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(termination(dict(base, failure_reason=reason)), expected)
        with self.assertRaisesRegex(ValueError, "Inconsistent proof"):
            termination(dict(base, solved=True, proof=" ", failure_reason=None))
        with self.assertRaisesRegex(ValueError, "Inconsistent proof"):
            termination(dict(base, proof="a transcript", failure_reason=None))

    def test_merge_retry_must_match_original_digest_and_complete_selection(self):
        key = ("full-deduction", "example")
        original = {"config": key[0], "name": key[1], "solved": True,
                    "proof": "a =(Line merge)> b", "failure_reason": None}
        retry = dict(original, baseline_record_sha256=digest(original))
        self.assertEqual(merge_pairs({key: original}, [retry]), {key: retry})
        with self.assertRaisesRegex(ValueError, "source digest"):
            merge_pairs({key: original}, [dict(retry, baseline_record_sha256="changed")])
        with self.assertRaisesRegex(ValueError, "lack a merge retry"):
            merge_pairs({key: original}, [])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            merge_pairs({key: original}, [retry, retry])

    def test_complete_archive_keeps_originals_and_followups_separate(self):
        summary, cases = audit()
        self.assertEqual(summary["original_terminations"], {
            "proved": 136, "wall_time_limit": 569, "line_merge_error": 190,
            "deduction_exhausted": 151, "depth_limited": 124,
        })
        self.assertEqual(summary["merge_retry_terminations"], {
            "proved": 3, "wall_time_limit": 125, "deduction_exhausted": 28, "depth_limited": 34,
        })
        self.assertEqual(len(cases), 65)
        self.assertEqual(len(summary["problems_with_no_proof_in_original_or_merge_retry"]), 43)
        self.assertEqual(summary["timeouts"]["problems_with_no_proof_and_with_a_timeout"], 43)
        self.assertEqual(len(summary["timeouts"]["problems_with_no_proof_and_with_timeouts_only_in_retries"]), 3)
        recovered = "latvia/national/2024-25_75/grade09/p2"
        self.assertEqual(summary["additional_problems_proved_by_merge_retry"], [recovered])
        case = next(row for row in cases if row["name"] == recovered)
        self.assertEqual(case["original"]["full-deduction"], "line_merge_error")
        self.assertEqual(case["merge_retry"]["full-deduction"], "proved")
        self.assertEqual(case["revised_ar_pair"], {})

    def test_budget_followups_keep_matched_configuration_and_solver_version(self):
        summary, _ = audit()
        extended = summary["extended_budget_pairs"]
        self.assertEqual(len(extended), 4)
        self.assertEqual({row["prior_termination"] for row in extended}, {"wall_time_limit"})
        proved = {row["solver_version"]: row for row in extended if row["extended_termination"] == "proved"}
        self.assertEqual(proved["original"]["config"], "no_similarity-deduction")
        self.assertTrue(proved["original"]["same_proof_as_original_full_deduction"])
        self.assertEqual(proved["revised"]["config"], "full-deduction")
        self.assertFalse(proved["revised"]["same_proof_as_original_full_deduction"])
        for comparisons in summary["original_paired_transitions"].values():
            for comparison in comparisons:
                self.assertEqual(sum(row["count"] for row in comparison["transitions"]), 65)
