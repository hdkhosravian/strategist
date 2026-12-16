"""Public development cases. All numbers and source references are synthetic."""
import unittest

from review.test_analysis import evaluate


def report():
    return dict(op="report_growth", document="filing-1", scope="consolidated", unit="million rial",
                coverage="table_and_notes", comparable=True,
                prior=dict(period="2024", locator="row 7 col B", reported=100, excluded=0),
                current=dict(period="2025", locator="row 7 col C", reported=120, excluded=30),
                footnote=dict(locator="note 4", excerpt="Exclude the sold division."))


class ReportTests(unittest.TestCase):
    def test_s086_footnote_reverses_growth(self):
        result = evaluate(report())
        self.assertEqual(result["continuing"], {"prior": 100, "current": 90})
        self.assertEqual(result["growth_percent"], "-10")
        self.assertEqual(result["source"]["footnote"], report()["footnote"])
        self.assertFalse(result["verified"])

    def test_truncation_or_unknown_scope_holds_conclusion(self):
        for change in (dict(coverage="snippet"), dict(coverage="table_only"),
                       dict(comparable=False), dict(footnote=None)):
            with self.subTest(change=change):
                result = evaluate(dict(report(), **change))
                self.assertIsNone(result["growth_percent"])
                self.assertIsNone(result["continuing"])
                self.assertTrue(result["gaps"])
        for field in ("reported", "excluded"):
            data = report()
            data["current"][field] = None
            self.assertIn("current." + field, evaluate(data)["gaps"])

    def test_nonpositive_base_and_invalid_comparisons(self):
        data = report()
        data["prior"]["reported"] = 0
        self.assertIsNone(evaluate(data)["growth_percent"])
        for field, value in (("period", "2024"), ("reported", True), ("excluded", "30")):
            data = report()
            data["current"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                evaluate(data)
