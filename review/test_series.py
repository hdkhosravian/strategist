"""Series and judgement calculators: indicators, touch odds, analogues, correlation, ACH and the lens scorecard."""
import math
import random
import unittest

from council import series


class SeriesTests(unittest.TestCase):
    def test_indicators_on_a_known_series(self):
        close = [float(i) for i in range(1, 251)]          # steady uptrend
        out = series.series_stats(dict(close=close))
        self.assertAlmostEqual(out["sma_20"], sum(range(231, 251)) / 20)
        self.assertEqual(out["rsi_14"], 100.0)               # no losses at all
        self.assertGreater(out["macd"], 0)
        self.assertEqual(out["drawdown_from_high_pct"], 0.0)
        self.assertEqual(out["percentile_rank_252"], 100.0)
        down = series.series_stats(dict(close=[100 - i * 0.1 for i in range(100)]))
        self.assertLess(down["rsi_14"], 1)
        with self.assertRaises(ValueError):
            series.series_stats(dict(close=[1, "x", 3]))

    def test_rsi_matches_wilder_reference(self):
        # Wilder's classic 14-period example closes; reference RSI about 70.5 after the first 15 values.
        closes = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03, 45.61, 46.28, 46.28]
        self.assertAlmostEqual(series.rsi(closes, 14), 70.53, delta=0.1)

    def test_plan_odds(self):
        rng, close = random.Random(3), [100.0]
        for _ in range(600):
            close.append(close[-1] * math.exp(rng.gauss(0.002, 0.01)))                          # a strong trend that must not count
        plan = dict(close=close, spot=100, entry=100, stop=95, target=105, steps=300)
        even = series.plan_odds(plan)
        self.assertEqual((even["fills"], even["break_even"]), (1.0, 0.5))
        self.assertAlmostEqual(even["target_before_stop_when_one_is_hit"], 0.5, delta=0.08)
        self.assertEqual(even, series.plan_odds(plan))                                          # the same question, the same answer
        far = series.plan_odds(dict(plan, target=115))
        self.assertLess(far["target_before_stop_when_one_is_hit"], even["target_before_stop_when_one_is_hit"])
        short = series.plan_odds(dict(plan, stop=105, target=95))
        self.assertAlmostEqual(short["target_before_stop_when_one_is_hit"], 0.5, delta=0.08)
        waiting = series.plan_odds(dict(plan, entry=104, trigger=103, stop=99, target=110, cancel=99.5))
        self.assertLess(waiting["fills"], 1.0)
        self.assertGreater(waiting["cancelled_before_fill"], 0)
        for bad in (dict(stop=101), dict(steps=0), dict(entry=0)):
            with self.assertRaises(ValueError):
                series.plan_odds(dict(plan, **bad))

    def test_touch_probability(self):
        near = series.touch_probability(dict(spot=100, level=101, volatility_annual=0.2, days=20))
        far = series.touch_probability(dict(spot=100, level=130, volatility_annual=0.2, days=20))
        self.assertGreater(near["touch_probability"], far["touch_probability"])
        self.assertLess(far["touch_probability"], 0.01)
        self.assertGreaterEqual(near["touch_probability"], near["finish_beyond_probability"])

    def test_analogues_find_non_overlapping_episodes(self):
        close = [100 + 10 * math.sin(i / 15) for i in range(800)]
        out = series.analogues(dict(close=close, horizon=20, condition=dict(rsi_below=35)))
        self.assertGreater(out["episodes"], 3)
        gaps = [b - a for a, b in zip(out["dates"], out["dates"][1:])]
        self.assertTrue(all(g >= 20 for g in gaps))       # episodes never overlap their horizon
        self.assertIn("median_pct", out)
        with self.assertRaises(ValueError):
            series.analogues(dict(close=close, horizon=20, condition=dict(moon_phase=1)))

    def test_correlation(self):
        a = [100 * (1.01 ** i) * (1 + 0.01 * ((-1) ** i)) for i in range(50)]
        self.assertAlmostEqual(series.correlation(dict(a=a, b=a))["correlation"], 1.0, places=6)

    def test_ach_ranks_by_inconsistency(self):
        out = series.ach(dict(hypotheses=["war", "coercion", "status quo"], evidence=[
            dict(id="carrier moves", weight=3, scores={"war": "C", "coercion": "C", "status quo": "I"}),
            dict(id="reservists not called", weight=4, scores={"war": "II", "coercion": "C", "status quo": "C"}),
            dict(id="harsh rhetoric", weight=1, scores={"war": "C", "coercion": "C", "status quo": "C"})]))
        self.assertEqual(out["ranking"][0], "coercion")
        self.assertIn("harsh rhetoric", out["non_diagnostic_evidence"])

    def test_composite_scorecard(self):
        out = series.composite(dict(lenses=[
            dict(name="macro", weight=3, confidence="high", scores={"weeks": -1}),
            dict(name="positioning", weight=2, confidence="moderate", scores={"weeks": 1}),
            dict(name="flows", weight=2, confidence="high", scores={"weeks": -2})]))
        self.assertLess(out["horizons"]["weeks"]["signal"], 0)
        self.assertEqual(out["horizons"]["weeks"]["dissenting_lenses"], ["positioning"])


if __name__ == "__main__":
    unittest.main()
