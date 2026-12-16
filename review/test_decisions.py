"""Numerical answer keys for the synthetic exercises. These do not run an LLM."""
import unittest
from fractions import Fraction as F
from itertools import accumulate


def balance(advance):
    """Millions of toman, advance deducted from the final invoice."""
    outlay = F(850_000_000, 10 * 1_000_000)
    return list(accumulate([-outlay, advance, -30, 100 - advance], initial=460))


def information_policy(delay):
    strong = F(2, 5)
    positive = (F(4, 5), F(1, 5))  # given strong and weak demand
    now = max(0, strong * 120 - (1 - strong) * 60)
    gross = 0
    posteriors = []
    for hit, false_alarm in (positive, tuple(1 - p for p in positive)):
        chance = strong * hit + (1 - strong) * false_alarm
        posterior = strong * hit / chance
        posteriors.append(posterior)
        gross += chance * max(0, posterior * 120 - (1 - posterior) * 60)
    return now, posteriors, gross, gross - 12 - delay


def fee_bounds(paying):
    return 60 + 5 * 8 - 18 * paying, 6 * paying - 15


def contract(fee, rebate):
    """Owner with effort, partner with effort, partner without effort."""
    return (5 * 18 - 100 + fee - rebate, 5 * 6 - 15 - fee + rebate, 3 * 6 - fee)


def additions(support, months):
    active = 0
    for _ in range(months):
        available = 45 - 15 - support * active
        if available < 0:
            raise ValueError("Existing obligations exceed capacity")
        new = available // 6
        yield new
        active += new


def regret(signal_day, loss_limit):
    staged = (48, -12) if signal_day + 12 <= 32 else (-12, -12)
    options = {"full": (90, -80), "staged": staged, "wait": (0, 0)}
    feasible = {k: v for k, v in options.items() if min(v) >= -loss_limit}
    best = [max(col) for col in zip(*feasible.values())]
    return {k: max(a - b for a, b in zip(best, v)) for k, v in feasible.items()}


class DecisionTests(unittest.TestCase):
    def test_interim_floor(self):
        self.assertEqual(balance(0), [460, 375, 375, 345, 445])
        self.assertEqual(17 - 7, 10)

    def test_advance_does_not_inflate_income(self):
        for advance in range(101):
            path = balance(advance)
            self.assertEqual(path[-1], 445)
            self.assertEqual(min(path) >= 350, advance >= 5)
        self.assertEqual(min(balance(10)), 355)

    def test_noisy_test(self):
        now, posteriors, gross, net = information_policy(4)
        self.assertEqual(posteriors, [F(8, 11), F(1, 7)])
        self.assertEqual((now, gross, net), (12, F("31.2"), F("15.2")))
        self.assertEqual(F(2, 5) * 120 - now, 36)
        self.assertEqual(gross - now, F("19.2"))

    def test_delay_changes_recommendation(self):
        now, _, _, net = information_policy(10)
        self.assertLess(net, now)
        self.assertEqual(net, F("9.2"))

    def test_selection_reversal(self):
        def rates(warm, cold):
            overall = F(warm[0] + cold[0], warm[1] + cold[1])
            return overall, (F(*warm) + F(*cold)) / 2
        discount = rates((72, 90), (2, 10))
        full = rates((9, 10), (27, 90))
        self.assertEqual(discount[0] - full[0], F("0.38"))
        self.assertEqual(discount[1] - full[1], F("-0.10"))

    def test_no_agreement_after_nonpayment(self):
        self.assertEqual(fee_bounds(5), (10, 15))
        self.assertEqual(fee_bounds(4), (28, 9))
        self.assertEqual(F(60 + 40 + 15, 5 * (18 + 6)), F(23, 24))

    def test_fixed_fees_do_not_restore_effort(self):
        for fee in range(61):
            _, effort, coast = contract(fee, 0)
            self.assertEqual(effort - coast, -3)

    def test_performance_rebate(self):
        self.assertEqual(contract(12, 4), (-2, 7, 6))
        self.assertEqual(contract(16, 4), (2, 3, 2))

    def test_effort_under_uncertainty(self):
        owner, partner, coast = contract(16, 4)
        owner_four = 4 * 18 - 100 + 16
        partner_four = 4 * 6 - 15 - 16
        owner_threshold = F(-owner_four, owner - owner_four)
        effort_threshold = F(coast - partner_four, partner - partner_four)
        self.assertEqual(owner_threshold, F(6, 7))
        self.assertEqual(effort_threshold, F(9, 10))
        # At 88%, the owner would break even given effort, yet effort is irrational.
        self.assertLess(owner_threshold, F("0.88"))
        self.assertGreater(effort_threshold, F("0.88"))

    def test_best_response_reverses_the_owner_profit(self):
        def outcomes(fee, rebate):
            q = F(88, 100)
            owner, partner, coast = contract(fee, rebate)
            owner_if_effort = q * owner + (1 - q) * (4 * 18 - 100 + fee)
            partner_if_effort = q * partner + (1 - q) * (4 * 6 - 15 - fee)
            self.assertNotEqual(partner_if_effort, coast)
            realized_policy = owner_if_effort if partner_if_effort > coast else 3 * 18 - 100 + fee
            return partner_if_effort, coast, owner_if_effort, realized_policy

        self.assertEqual(outcomes(16, 4), (F("1.80"), 2, F("0.32"), -30))
        self.assertEqual(outcomes(18, 6), (F("1.56"), 0, F("0.56"), F("0.56")))

    def test_support_means_pilot_does_not_scale(self):
        self.assertEqual(list(additions(2, 8)), [5, 3, 2, 1, 1, 1, 0, 0])
        self.assertEqual(sum(additions(2, 24)), 13)
        self.assertEqual(sum(additions(1, 4)), 15)

    def test_timing_and_feasibility(self):
        self.assertEqual(regret(20, 80), {"full": 80, "staged": 42, "wait": 90})
        self.assertEqual(regret(25, 80), {"full": 80, "staged": 102, "wait": 90})
        self.assertEqual(regret(25, 50), {"staged": 12, "wait": 0})

    def test_calendar_veto(self):
        protected = {"Mon", "Wed"}
        self.assertFalse(protected.isdisjoint({"Mon", "Tue", "Thu", "Fri"}))
        self.assertTrue(protected.isdisjoint({"Tue", "Thu", "Fri"}))


if __name__ == "__main__":
    unittest.main()
