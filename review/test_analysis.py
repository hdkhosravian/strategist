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


def comparison():
    return dict(op="compare_rates", assignment="selected", groups=[
        dict(name="warm", weight=1, offer=[72, 90], baseline=[9, 10]),
        dict(name="cold", weight=1, offer=[2, 10], baseline=[27, 90]),
    ])


class ComparisonTests(unittest.TestCase):
    def test_equivalent_group_names_cannot_double_weight_the_same_population(self):
        data = comparison()
        data["groups"][0]["name"] = "café"
        data["groups"][1]["name"] = " cafe\u0301 "
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_s003_reversal_is_not_a_causal_conclusion(self):
        data = comparison()
        result = evaluate(data)
        self.assertEqual(result["aggregate"]["difference_pp"], "38")
        self.assertEqual(result["standardized"],
                         {"offer": "0.5", "baseline": "0.6", "difference_pp": "-10"})
        self.assertTrue(result["reversal"])
        self.assertFalse(result["causality_established"])
        self.assertEqual(result["groups"]["warm"]["difference_pp"], "-10")
        data["groups"].reverse()
        self.assertEqual(evaluate(data), result)
        data["assignment"] = "randomized"
        trial = evaluate(data)
        self.assertFalse(trial["causality_established"])
        self.assertNotEqual(trial["next_check"], result["next_check"])

    def test_unequal_target_weights_and_small_denominators(self):
        data = comparison()
        data["groups"][0].update(name="گرم", offer=[1, 3], weight=3)
        data["groups"][1].update(offer=[0, 1])
        result = evaluate(data)
        self.assertEqual(result["groups"]["گرم"]["offer"], "1/3")
        self.assertEqual(result["standardized"]["offer"], "0.25")
        self.assertEqual(result["standardized"]["baseline"], "0.75")
        self.assertFalse(result["reversal"])

    def test_reject_absent_or_invalid_comparison_groups(self):
        for change in (dict(weight=0), dict(name="cold"), dict(baseline=[0, 0]),
                       dict(offer=[2, 1]), dict(offer=[True, 1]), dict(offer=[-1, 5]),
                       dict(offer=[]), dict(offer=[1, 2, 3]), dict(new=1)):
            data = comparison()
            data["groups"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(data)
        for change in (dict(assignment="inferred"), dict(groups=[])):
            with self.assertRaises(ValueError):
                evaluate(dict(comparison(), **change))


def scenario(signal=20, limit=80):
    return dict(op="regret", unit="points", loss_limit=limit, options={
        "full": dict(payoffs=dict(high=90, low=-80)),
        "stage": dict(payoffs=dict(high=48, low=-12), timing=dict(
            signal_day=signal, lead_days=12, deadline=32, late_payoffs=dict(high=-12, low=-12))),
        "wait": dict(payoffs=dict(high=0, low=0))})


class RegretTests(unittest.TestCase):
    def test_duplicate_option_and_state_labels_are_ambiguous(self):
        data = scenario()
        data["options"][" wait "] = data["options"]["full"]
        with self.assertRaises(ValueError):
            evaluate(data)
        data = scenario()
        for option in data["options"].values():
            option.pop("timing", None)
            option["payoffs"][" high "] = 0
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_s009_deadline_and_binding_loss_limit(self):
        early = evaluate(scenario())
        self.assertEqual(early["worst_regret"], {"full": "80", "stage": "42", "wait": "90"})
        self.assertEqual(early["choices"], ["stage"])
        late = evaluate(scenario(25))
        self.assertEqual(late["late"], ["stage"])
        self.assertEqual(late["worst_regret"]["stage"], "102")
        self.assertEqual(late["choices"], ["full"])
        constrained = evaluate(scenario(25, 50))
        self.assertEqual(constrained["excluded"], ["full"])
        self.assertEqual(constrained["worst_regret"], {"stage": "12", "wait": "0"})
        self.assertEqual(constrained["choices"], ["wait"])

    def test_ties_and_no_feasible_choice(self):
        data = scenario(25, 0)
        data["options"]["pause"] = data["options"]["wait"]
        self.assertEqual(evaluate(data)["choices"], ["pause", "wait"])
        del data["options"]["wait"], data["options"]["pause"]
        self.assertEqual(evaluate(data)["choices"], [])

    def test_incomplete_or_misaligned_states_fail_even_when_unused(self):
        for changes in (dict(lead_days=-1), dict(signal_day=True),
                        dict(late_payoffs={"high": 12}), dict(late_payoffs=dict(high="?", low=0))):
            data = scenario()
            data["options"]["stage"]["timing"].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                evaluate(data)
