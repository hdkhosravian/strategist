"""Public development fixtures for offline calculations through the CLI."""
from contextlib import redirect_stdout
from fractions import Fraction
import io
import json
import unittest

from council.cli import run


def evaluate(request):
    output = io.StringIO()
    with redirect_stdout(output):
        run(None, io.StringIO(json.dumps(request)))
    return json.loads(output.getvalue())


def information(**changes):
    base = dict(op="information", unit="points", prior="0.4", positive_if_strong="0.8",
                positive_if_weak="0.2", strong_payoff=120, weak_payoff=-60,
                test_cost=12, delay_cost=4)
    return evaluate(dict(base, **changes))


class InformationTests(unittest.TestCase):
    def test_s002_costs_change_the_choice(self):
        result = information()
        self.assertEqual(result["now"], {"action": "act", "value": "12"})
        self.assertEqual(result["signals"]["positive"],
                         {"probability": "0.44", "posterior": "8/11", "action": "act"})
        self.assertEqual(result["signals"]["negative"]["posterior"], "1/7")
        self.assertEqual(result["signals"]["negative"]["action"], "abstain")
        self.assertEqual(result["gross"], "31.2")
        self.assertEqual(result["net"], "15.2")
        self.assertEqual(result["advantage"], "3.2")
        self.assertEqual(result["choice"], "test")
        self.assertEqual(information(delay_cost=10)["net"], "9.2")
        self.assertEqual(information(delay_cost=10)["choice"], "now")
        self.assertEqual(information(delay_cost="7.2")["choice"], "tie")

    def test_loss_cap_includes_costs_and_possible_false_positives(self):
        result = information(loss_limit=50)
        self.assertEqual(result["now"]["action"], "abstain")
        self.assertEqual(result["signals"]["positive"]["action"], "abstain")
        self.assertEqual(result["net"], "-16")
        self.assertEqual(information(loss_limit=75)["choice"], "now")
        self.assertEqual(information(loss_limit=76)["choice"], "test")
        self.assertEqual(information(positive_if_weak=0, loss_limit=50)["choice"], "test")
        impossible = information(loss_limit=15)
        self.assertIsNone(impossible["net"])
        self.assertEqual(impossible["choice"], "now")

    def test_impossible_signals_and_uninformative_results(self):
        result = information(prior=0, positive_if_weak=0)
        self.assertIsNone(result["signals"]["positive"]["posterior"])
        self.assertIsNone(result["signals"]["positive"]["action"])
        self.assertEqual(result["now"]["value"], "0")
        self.assertEqual(information(positive_if_weak="0.8")["advantage"], "-16")

    def test_expected_value_agrees_with_enumerated_policies(self):
        # Directly enumerate all four rules without calculating a posterior.
        for p in (0, 1, 4, 10):
            for hit in (0, 2, 8, 10):
                for false in (0, 2, 8, 10):
                    result = information(prior=f"0.{p}" if p < 10 else 1,
                                         positive_if_strong=f"0.{hit}" if hit < 10 else 1,
                                         positive_if_weak=f"0.{false}" if false < 10 else 1)
                    pos = p * hit * 120 - (10 - p) * false * 60
                    neg = p * (10 - hit) * 120 - (10 - p) * (10 - false) * 60
                    gross = Fraction(max(0, pos, neg, pos + neg), 100)
                    self.assertEqual(Fraction(result["net"]), gross - 16)

    def test_reject_ambiguous_values(self):
        for change in (dict(prior="1.1"), dict(test_cost=-1), dict(unit=""),
                       dict(positive_if_weak=False), dict(positive_if_strong=0.1),
                       dict(weak_payoff="NaN"), dict(delay_cost="1e3"), dict(extra=1),
                       dict(loss_limit=-1), dict(prior="40%")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                information(**change)
