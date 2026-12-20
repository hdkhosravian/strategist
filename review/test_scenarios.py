"""Scenarios calculator: options across futures in nominal and real money against a cash floor."""
import unittest

from council.scenarios import scenarios


def request(**changes):
    data = dict(op="scenarios", unit="toman", inflation_annual="0.44", opening_cash=100, floor=0,
                worlds={"calm": "0.6", "shock": "0.4"},
                options={"hold": {"calm": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 120],
                                  "shock": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 144]},
                         "borrow": {"calm": [-150, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 400],
                                    "shock": [-150, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100]}})
    data.update(changes)
    return data


class ScenariosTests(unittest.TestCase):
    def test_real_terms_floor_and_regret(self):
        result = scenarios(request())
        hold = result["options"]["hold"]["worlds"]
        self.assertEqual(hold["calm"]["nominal_total"], "120")
        self.assertEqual(hold["calm"]["real_total"], "83")   # 120 / 1.44 after twelve months
        self.assertEqual(hold["shock"]["real_total"], "100")
        borrow = result["options"]["borrow"]
        self.assertEqual(borrow["breaches"], ["calm", "shock"])
        self.assertEqual(borrow["worlds"]["calm"]["breach_month"], 0)
        self.assertEqual(result["never_breach_floor"], ["hold"])
        self.assertEqual(result["least_regret"], ["hold"])
        self.assertEqual(result["robust_real_gain"], ["hold"])

    def test_rejects_bad_probabilities_and_missing_worlds(self):
        with self.assertRaises(ValueError):
            scenarios(request(worlds={"calm": "0.6", "shock": "0.3"}))
        bad = request()
        del bad["options"]["hold"]["shock"]
        with self.assertRaises(ValueError):
            scenarios(bad)
        with self.assertRaises(ValueError):
            scenarios(request(inflation_annual=0.44))


if __name__ == "__main__":
    unittest.main()
