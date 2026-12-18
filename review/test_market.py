"""Public synthetic examples, no field observations."""

import unittest
from council.simulation.market import allocate, campaign, path


def actor(q=50, capacity=100, **changes):
    return dict(dict(role="competitor", orders=[q] * 4, capacity=capacity), **changes)


def market(**changes):
    return dict(dict(stock=90, policy="equal", actors={"p1": actor(), "p2": actor()}), **changes)


def option(**changes):
    return dict(dict(orders=[50] * 4, capacity=100, margin=8, cost=0), **changes)


class Market(unittest.TestCase):
    def test_s056_conservation_and_guarantee(self):
        for keys in (["p0", "p1", "p2"], ["p2", "p1", "p0"]):
            demands = dict.fromkeys(keys, 50)
            self.assertEqual(allocate(90, demands, {}, "equal"), dict.fromkeys(keys, 30))
            self.assertEqual(allocate(90, demands, {}, "priority"), dict(p0=50, p1=40, p2=0))
            self.assertEqual(
                allocate(90, demands, {"p2": 40}, "priority"), dict(p0=50, p1=0, p2=40)
            )
            self.assertEqual(
                allocate(43, dict(demands, p2=2), {"p2": 40}, "equal"), dict(p0=21, p1=20, p2=2)
            )
        with self.assertRaises(ValueError):
            allocate(39, demands, {"p1": 40}, "equal")
        run = path(market(), option(), 4)
        one, two = run["turns"][:2]
        self.assertEqual(
            (one["free"], one["stock"], two["delivered"], two["backlog"]["p0"]), (90, 0, 0, 70)
        )
        run = path(
            market(
                reserved=10,
                events=[dict(turn=2, returns=3, arrivals=14, loss=2)],
                guarantees={"p1": 40},
            ),
            option(wait=False),
            4,
        )
        self.assertEqual(run["turns"][0]["free"], 40)
        self.assertEqual(run["turns"][1]["stock"], 10)
        self.assertGreater(run["turns"][1]["lost"]["p0"], 0)

    def test_s052_information_and_shift(self):
        cut = option(orders=[80] * 4, margin=6)
        hold = option()
        expand = option(orders=[65] * 4, cost=75)

        def run(cap, opt, **kwargs):
            return path(
                market(
                    stock=0,
                    events=[dict(turn=i, arrivals=100) for i in range(1, 5)],
                    actors={"p1": actor(80, cap, **kwargs)},
                ),
                opt,
                4,
            )

        low, high = [[run(c, o)["contribution"] for o in (expand, cut, hold)] for c in (20, 80)]
        self.assertEqual((low.index(max(low)), high.index(max(high))), (0, 2))
        private = run(20, expand)["turns"][0]["views"]["p1"]
        self.assertEqual(private, run(20, cut)["turns"][0]["views"]["p1"])
        shifted = run(20, cut, shift={"confirmed": 1, "capacity": 80})["turns"]
        self.assertEqual([x["allocated"]["p1"] for x in shifted], [20, 50, 50, 50])
        self.assertEqual(shifted[0]["backlog"]["p1"], 60)
        self.assertNotIn("shift", private)

    def test_s055_copy_and_contract_clocks(self):
        def run(start, lag):
            return path(
                market(stock=900, actors={"p1": actor(0, copy_lag=lag)}),
                option(launch=start, partner=3 - start, exclusive=2, churn=10),
                3,
            )

        self.assertEqual(run(1, 2)["copy_turn"], 3)
        self.assertEqual(run(2, 2)["copy_turn"], None)
        self.assertEqual(run(1, 1)["exposed"], [2])
        self.assertEqual(run(1, 1)["remaining"], 40)
        self.assertEqual(run(2, 1)["exposed"], [])
        with self.assertRaises(ValueError):
            run(1, 0)

    def test_s059_campaign(self):
        dynamic = campaign(orders=100, sellers=5, capacity=12, cycles=3, fixed=False)
        fixed = campaign(orders=100, sellers=5, capacity=12, cycles=3, fixed=True)
        self.assertEqual(dynamic[0]["backlog"], 40)
        self.assertEqual((dynamic[1]["traffic"], fixed[1]["traffic"]), (50, 100))
        self.assertEqual(dynamic[1]["capacity"], 48)
        self.assertGreater(fixed[2]["backlog"], dynamic[2]["backlog"])

    def test_impossible_orders_and_exit(self):
        for val in (-1, True, 1.3, float("nan"), 10**30):
            with self.assertRaises(ValueError):
                path(market(stock=val), option(), 1)
        for event in (dict(turn=1, loss=91), dict(turn=2, returns=91)):
            with self.assertRaises(ValueError):
                path(market(events=[event]), option(), 2)
        with self.assertRaises(ValueError):
            path(market(actors={"p1": actor(exit=2)}), option(), 2)
