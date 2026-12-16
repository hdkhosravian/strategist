import unittest

from review.test_analysis import evaluate


def capacity(**changes):
    return evaluate(dict(dict(op="capacity", hours=45, fixed=15, onboarding=6,
                              support=2, active=0, target=20, months=8), **changes))


def calendar(start, end):
    return evaluate(dict(op="calendar", protected=[
        dict(start="2026-04-06T09:00+03:30", end="2026-04-06T17:00+03:30"),
        dict(start="2026-04-08T09:00+03:30", end="2026-04-08T17:00+03:30")],
        required=[dict(start=start, end=end)]))


class OperationTests(unittest.TestCase):
    def test_s008_recurring_load(self):
        result = capacity()
        self.assertEqual(result["additions"], [5, 3, 2, 1, 1, 1, 0])
        self.assertEqual(result["active"], 13)
        self.assertFalse(result["target_reached"])
        self.assertEqual(capacity(support=1, months=4)["active"], 15)
        self.assertEqual(capacity(support=0, months=4)["active"], 20)

    def test_no_overcommitment_beyond_horizon(self):
        self.assertEqual(capacity(support=12, months=1)["active"], 2)
        self.assertEqual(capacity(target=1)["active"], 1)
        for change in (dict(active=16), dict(months=False), dict(onboarding=0), dict(support=-1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                capacity(**change)

    def test_s010_overlap_in_utc_and_adjacent_time(self):
        monday = calendar("2026-04-06T05:30Z", "2026-04-06T06:00Z")
        self.assertFalse(monday["clear"])
        self.assertEqual(monday["conflicts"], [{"required": 0, "protected": 0}])
        self.assertTrue(calendar("2026-04-06T13:30Z", "2026-04-06T17:00Z")["clear"])
        self.assertTrue(calendar("2026-04-07T08:00Z", "2026-04-07T16:00Z")["clear"])
        self.assertEqual(len(calendar("2026-04-05T00:00Z", "2026-04-09T00:00Z")["conflicts"]), 2)
        with self.assertRaises(ValueError):
            calendar("2026-04-06T06:00Z", "2026-04-06T06:00Z")

    def test_s010_renegotiate_monday(self):
        def slot(day):
            return dict(start=f"2026-04-{day:02d}T09:00Z", end=f"2026-04-{day:02d}T17:00Z")

        data = dict(op="calendar", protected=[slot(6), slot(8)],
                    required=[slot(day) for day in (6, 7, 9, 10)])
        self.assertEqual(evaluate(data)["conflicts"], [{"required": 0, "protected": 0}])
        data["required"].pop(0)
        self.assertTrue(evaluate(data)["clear"])
