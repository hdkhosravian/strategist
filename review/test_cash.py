import io
import json
import unittest
from contextlib import redirect_stdout

from council.cli import run


def movement(ref, day, amount, stage="projected"):
    return dict(id=ref, at=f"2026-04-{day:02d}T12:00Z", amount=amount, stage=stage)


def plan():
    return dict(op="cash", opening_at="2026-04-01T00:00Z", as_of="2026-04-01T00:01Z",
                rials_per_toman=10, unit="toman", opening=460, floor=350,
                obligations=[
                    dict(id="sale", unit="toman", total=100, events=[movement("paid", 28, 100)]),
                    dict(id="equipment", unit="rial", total=-850, events=[movement("wire", 1, -850)]),
                    dict(id="expenses", unit="toman", total=-30, events=[movement("rent", 17, -30)])])


def calculate(data):
    output = io.StringIO()
    with redirect_stdout(output):
        run(None, io.StringIO(json.dumps(data)))
    return json.loads(output.getvalue())


class CashTests(unittest.TestCase):
    def test_s001_move_part_of_one_receivable_earlier(self):
        data = plan()  # All amounts in this fixture share a scale of one million.
        result = calculate(data)
        self.assertEqual(result["unit"], "rial")
        self.assertEqual(result["settled_balance"], 4600)
        self.assertEqual(result["minimum"], 3450)
        self.assertEqual(result["closing"], 4450)
        self.assertEqual(result["shortfall"], 50)
        self.assertEqual(result["first_breach"], "rent")
        sale = data["obligations"][0]
        sale["events"].append(movement("advance", 15, 10))
        with self.assertRaises(ValueError):
            calculate(data)
        sale["events"][0]["amount"] = 90
        revised = calculate(data)
        self.assertEqual(revised["minimum"], 3550)
        self.assertEqual(revised["closing"], 4450)
        self.assertEqual(revised["shortfall"], 0)
        self.assertIsNone(revised["first_breach"])

    def test_cleared_cash_excludes_invoices_quotes_and_projections(self):
        data = plan()
        data["as_of"] = "2026-04-02T00:00Z"
        data["obligations"][1]["events"][0]["stage"] = "settlement"
        sale = data["obligations"][0]
        for kind in ("quote", "invoice", "acceptance", "contract"):
            sale["events"].append(movement(kind, 1, 100, kind))
        result = calculate(data)
        self.assertEqual(result["settled_balance"], 3750)
        self.assertEqual(result["closing"], 4450)
        self.assertEqual(len(result["ignored"]), 4)
        self.assertEqual(len(result["timeline"]), 3)

    def test_invoice_only_leaves_the_obligation_unallocated(self):
        data = plan()
        data["obligations"][0]["events"][0]["stage"] = "invoice"
        result = calculate(data)
        self.assertEqual(result["unallocated"], {"sale": 1000})
        self.assertEqual(result["closing"], 3450)
        data["obligations"][0].update(total=0, events=[])
        with self.assertRaises(ValueError):
            calculate(data)

    def test_initial_and_simultaneous_breaches(self):
        data = plan()
        data["floor"] = 461
        self.assertEqual(calculate(data)["first_breach"], "opening")
        data["floor"] = 350
        data["obligations"][0]["events"][0]["at"] = "2026-04-17T15:30+03:30"
        result = calculate(data)
        self.assertEqual(result["first_breach"], "rent")
        self.assertEqual(result["timeline"][1]["balance"], 3450)

    def test_reject_ambiguous_units_signs_dates_and_duplicates(self):
        for field, value in (("unit", "dollar"), ("rials_per_toman", 0), ("opening", True),
                             ("opening", 100.1), ("floor", -1), ("as_of", "2026-03-01T01:00Z")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                calculate(dict(plan(), **{field: value}))
        for field, value in (("stage", "settlement"), ("stage", "received"), ("id", "wire"),
                             ("at", "2026-04-01T00:00Z"), ("amount", -10), ("extra", True)):
            data = plan()
            data["obligations"][0]["events"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                calculate(data)
        data = plan()
        data["as_of"] = "2026-04-02T10:00Z"
        with self.assertRaises(ValueError):
            calculate(data)
