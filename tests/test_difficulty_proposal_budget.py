import unittest

from bench.difficulty_proposal_budget import agree_at_one, backfill, counts, first_hit, outcomes, scanner_candidates


def candidate(text, finished=True):
    return {"text": text, "finished": finished}


class ProposalBudgetTest(unittest.TestCase):
    def test_exact_hit_requires_the_full_finished_reference(self):
        row = {"target": "one;two",
               "candidates": [candidate("one;two", False), candidate("one"), candidate("one;two")]}
        self.assertEqual(first_hit(row), 3)
        self.assertEqual(first_hit({**row, "candidates": row["candidates"][:2]}), 0)

    def test_fixed_slots_do_not_backfill(self):
        self.assertEqual(outcomes(3, 0), (True, False, False, True))
        self.assertEqual(outcomes(0, 2), (False, True, True, True))
        self.assertEqual(outcomes(0, 0), (False, False, False, False))

    def test_backfill_walks_both_beams_and_skips_duplicate_or_unfinished_items(self):
        left = [candidate("a"), candidate("c", False), candidate("d")]
        right = [candidate("a"), candidate("b"), candidate("e"), candidate("f")]
        self.assertEqual([item["text"] for item in backfill(left, right)], ["a", "b", "d", "e"])
        self.assertEqual(backfill(left, right, limit=0), [])

    def test_agreement_requires_two_finished_first_candidates(self):
        first = {"candidates": [candidate("same")]}
        self.assertTrue(agree_at_one(first, first))
        self.assertFalse(agree_at_one(first, {"candidates": [candidate("same", False)]}))
        self.assertFalse(agree_at_one(first, {"candidates": []}))

    def test_joint_miss_does_not_count_an_agreed_late_hit(self):
        result = counts([(False, 3, 0, True), (True, 0, 2, False), (True, 0, 0, True)])
        self.assertEqual(result["all"]["agreement_at_one"], 2)
        self.assertEqual(result["all"]["agreement_and_joint_miss"], 1)
        self.assertEqual(result["one"]["split_two_plus_two"], 0)
        self.assertEqual(result["multiple"]["split_two_plus_two"], 1)
        self.assertEqual(result["all"]["union_eight"], 2)

    def test_agreement_stop_counts_both_first_slots_and_can_lose_late_hits(self):
        result = counts([(False, 1, 1, True), (False, 2, 0, True), (True, 0, 2, False)])["all"]
        self.assertEqual(result["agreement_stop_slots"], 8)
        self.assertEqual(result["split_two_plus_two"], 3)
        self.assertEqual(result["agreement_stop_hits"], 2)

    def test_scanner_counts_only_distinct_usable_one_point_candidates(self):
        good = {**candidate("P : line A B"), "translatable": True}
        two = {**candidate("P : line A B;Q : line C D"), "translatable": True}
        other = {**candidate("Q : line A C"), "translatable": True}
        left = [{"candidates": [good, two, good]}]
        right = [{"candidates": [other, {**good, "finished": False}]}]
        result = scanner_candidates((left, right))
        self.assertEqual(result["left_four"], {"total_distinct": 1, "rows_with_any": 1})
        self.assertEqual(result["split_two_plus_two"], {"total_distinct": 2, "rows_with_any": 1})
