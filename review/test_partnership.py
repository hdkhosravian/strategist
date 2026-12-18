from decimal import Decimal
import unittest

from review.test_analysis import evaluate


def offer(fee=12, rebate=0, success=1, **changes):
    data = dict(op="partnership", unit="points", owner_cost=100,
                owner_margin=18, partner_margin=6, fee=fee, rebate=rebate, threshold=5,
                owner_outside=0, partner_outside=0, responses=[
                    dict(name="effort", cost=15, outcomes=[
                        dict(paid=5, probability=success),
                        dict(paid=4, probability=str(1 - Decimal(success)))]),
                    dict(name="coast", cost=0, outcomes=[dict(paid=3, probability=1)])])
    return evaluate(dict(data, **changes))


class PartnershipTests(unittest.TestCase):
    def test_s047_reverse_fee_and_positive_reservations(self):
        for unit in ("rial", "تومان"):
            args = dict(fee_direction="owner_pays", unit=unit, owner_cost=20,
                        owner_outside=24, partner_outside=28)
            result = offer(10, **args)
            row = result["responses"]["coast"]
            self.assertEqual((row["min_fee"], row["max_fee"]), ("10", "10"))
            self.assertTrue(result["partner_indifferent"])
            self.assertEqual(result["status"], "eligible")
            for fee in (9, 11):
                self.assertEqual(offer(fee, **args)["status"], "decline")
            self.assertEqual(offer(10, **dict(args, partner_outside=29))["status"], "decline")
        with self.assertRaises(ValueError):
            offer(fee_direction="unknown")

    def test_equivalent_names_cannot_create_a_false_tie(self):
        action = dict(name="café", cost=0, outcomes=[dict(paid=10, probability=1)])
        with self.assertRaises(ValueError):
            offer(responses=[action, dict(action, name="cafe\u0301")])

    def test_s004_participation_is_conditional_on_response(self):
        effort = offer()["responses"]["effort"]
        self.assertEqual((effort["min_fee"], effort["max_fee"]), ("10", "15"))
        self.assertTrue(effort["interval_exists"])
        four = offer(success=0)["responses"]["effort"]
        self.assertEqual((four["min_fee"], four["max_fee"]), ("28", "9"))
        self.assertFalse(four["interval_exists"])
        self.assertEqual(offer(owner_outside=2)["responses"]["effort"]["min_fee"], "12")
        self.assertEqual(offer(partner_outside=3)["responses"]["effort"]["max_fee"], "12")

    def test_s005_sunk_fee_cannot_change_response(self):
        response = offer()["responses"]
        self.assertEqual((response["effort"]["partner"], response["coast"]["partner"]), ("3", "6"))
        for fee in (0, 12, 20, 100):
            self.assertEqual(offer(fee)["best_responses"], ["coast"])
        self.assertEqual(offer(rebate=4)["best_responses"], ["effort"])

    def test_s006_rebate_incidence_and_outside_options(self):
        result = offer(12, 4)
        self.assertEqual(result["status"], "decline")
        self.assertEqual(result["responses"]["effort"]["owner"], "-2")
        result = offer(16, 4)
        self.assertEqual(result["status"], "eligible")
        self.assertEqual(result["responses"]["effort"]["partner"], "3")
        self.assertEqual(result["responses"]["coast"]["partner"], "2")
        self.assertEqual(offer(16, 4, partner_outside=4)["status"], "decline")

    def test_s007_no_cherry_picking_tied_or_unprofitable_responses(self):
        result = offer(16, 4, "0.88")
        self.assertEqual(result["responses"]["effort"]["owner"], "0.32")
        self.assertEqual(result["responses"]["effort"]["partner"], "1.8")
        self.assertEqual(result["best_responses"], ["coast"])
        self.assertEqual(result["owner_if_signed"], ["-30"])
        self.assertEqual(result["status"], "decline")
        tie = offer(16, 4, "0.90")
        self.assertEqual(tie["best_responses"], ["coast", "effort"])
        self.assertEqual(tie["status"], "resolve_tie")
        self.assertEqual(offer(16, 4, "0.95")["status"], "eligible")

    def test_invalid_outcomes_and_transfer_conservation(self):
        for change in (dict(threshold=False), dict(fee=-1), dict(responses=[]),
                       dict(responses=[dict(name="x", cost=0, outcomes=[dict(paid=3, probability="0.9")])])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                offer(**change)
        for fee, rebate in ((12, 0), (12, 4), (16, 4), (100, 25)):
            effort = offer(fee, rebate)["responses"]["effort"]
            self.assertEqual(int(effort["owner"]) + int(effort["partner"]), 5)
