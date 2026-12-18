import unittest
from council.simulation.finance import project, customs


def at(day, hour=0):
    return f"2026-01-{day:02d}T{hour:02d}:00Z"


def book(**changes):
    return dict(dict(flows=[dict(id="pay", kind="payment", at=at(8), amount=60)]), **changes)


def fill(day=6, volume=35, price=1, **changes):
    return dict(dict(at=at(day), volume=volume, price=price, access="open"), **changes)


def sale(*windows):
    return dict(
        contract="sale",
        venue="exchange",
        instrument="bond",
        quantity=35,
        mark=1,
        windows=list(windows),
        group="trade",
    )


def run(**changes):
    return project(book(**changes), at(1), at(14), "rial", 10, 40, 0, 0, at(2))


class Liquidity(unittest.TestCase):
    def test_s063_mark_execution_clearing_and_payroll(self):
        for window, gap in (
            (fill(), 0),
            (fill(7), 20),
            (fill(8), 20),
            (fill(volume=12), 8),
            (fill(access="halt"), 20),
            (fill(access="unknown"), 20),
        ):
            report = run(asset=sale(window))
            self.assertEqual((report["mark"], report["shortfall"]), (35, gap))
        early = run(asset=sale(fill(at=at(6, 23))))
        self.assertEqual(early["closing"], 15)
        reserve = dict(
            id="line",
            kind="reserve",
            amount=25,
            at=at(7),
            independent=True,
            included=False,
            committed=True,
        )
        for args, gap in (({}, 0), ({"independent": False}, 20), ({"included": True}, 20)):
            report = run(
                flows=book()["flows"] + [dict(reserve, **args)], asset=sale(fill(access="halt"))
            )
            self.assertEqual(report["shortfall"], gap)
            if not gap:
                self.assertEqual(report["closing"], 5)

    def test_phased_execution_and_missing_rules(self):
        report = run(asset=sale(fill(3, 10), fill(6, 40), fill(7, 3)))
        self.assertEqual([x["filled"] for x in report["trades"]], [10, 25, 0])
        self.assertEqual(report["closing"], 15)
        for windows in ((fill(4), fill(4)), (fill(6), fill(3))):
            with self.assertRaises(ValueError):
                run(asset=sale(*windows))
        for flows in (book()["flows"] * 2, [dict(book()["flows"][0], unit="toman")]):
            with self.assertRaises(ValueError):
                run(flows=flows)
        rule = dict(
            effective=at(1),
            until=at(11),
            calendar={},
            cutoff_hour=15,
            grandfathered=[],
            group="trade",
            confirm="approve-notice",
        )
        self.assertTrue(run(asset=sale(fill()), rules=[rule])["unknown"])
        calendar = {at(d)[:10]: d != 7 for d in range(6, 12)}
        current = dict(rule, calendar=calendar)
        exception = dict(current, grandfathered=["sale"])
        self.assertEqual(run(asset=sale(fill()), rules=[current])["shortfall"], 20)
        self.assertEqual(run(asset=sale(fill()), rules=[exception])["shortfall"], 0)
        self.assertTrue(run(asset=sale(fill()), rules=[current, exception])["unknown"])

    def test_s098_one_dependency(self):
        flow = [
            dict(id="c", kind="collection", amount=40, at=at(5), dependency="route"),
            dict(id="r", kind="replacement", amount=10, at=at(6), dependency="route"),
            *book()["flows"],
        ]
        shock = dict(
            at=at(3),
            until=at(10),
            dependency="route",
            delay_hours=144,
            surcharge=15,
            channel="route",
        )
        ordinary = run(flows=flow)
        stress = run(flows=flow, shock=shock)
        backup = run(flows=flow, shock=dict(shock, backup=at(6), independent=True))
        self.assertEqual((ordinary["shortfall"], stress["shortfall"]), (0, 45))
        self.assertEqual(stress["minimum"], backup["minimum"])
        self.assertEqual(backup["fallback_at"][:10], at(6)[:10])
        self.assertEqual(len(stress["timeline"]), 3)

    def test_s067_selective_enforcement_and_reversal(self):
        notice = dict(
            authority="a",
            goods="g",
            announced=at(1),
            effective=at(3),
            until=at(31),
            implemented={"a": at(3), "b": at(10)},
            exempt_cleared=True,
        )

        def trip(port, day, i):
            return dict(
                id=str(i),
                port=port,
                goods="g",
                shipped=at(2),
                cleared=at(day),
                transaction=at(4 if day < 4 else day),
                units=15,
            )

        lots = [
            trip("a", 2, 1),
            trip("a", 3, 2),
            trip("b", 4, 3),
            trip("a", 31, 4),
            trip("c", 7, 5),
        ]

        def states(rule):
            return [r["state"] for r in customs(rule, lots)]

        self.assertEqual(states(notice), ["exempt", "blocked", "delayed", "reversed", "unknown"])
        self.assertEqual(states(dict(notice, exempt_cleared=False))[0], "blocked")
        with self.assertRaises(ValueError):
            customs(notice, [trip("a", 1, 1)])

    def test_payroll_shortage_is_not_clearing(self):
        for window, gap in (
            (fill(), 0),
            (fill(7), 20),
            (fill(volume=12), 8),
            (fill(access="halt"), 20),
        ):
            report = run(asset=sale(window))
            payroll = report["events"][0]
            self.assertEqual(payroll["cleared"], gap == 0)
            self.assertEqual((payroll["funded"], payroll["short_at_due"]), (60 - gap, gap))
        flows = [
            *book()["flows"],
            dict(id="second", kind="payment", amount=7, at=at(8)),
            dict(id="late", kind="collection", amount=40, at=at(9)),
        ]
        result = project(book(flows=flows), at(1), at(14), "toman", 10, 40, 5, 0, at(2))
        self.assertEqual(result["shortfall"], 320)
        self.assertEqual([x["short_at_due"] for x in result["events"][:2]], [250, 70])
        self.assertEqual(result["events"][1]["funded"], 0)
        self.assertEqual(result["recovered_at"][:10], at(9)[:10])
        self.assertTrue(result["events"][2]["cleared"])
