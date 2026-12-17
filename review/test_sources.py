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


def quote(ref="vendor", **changes):
    data = dict(id=ref, kind="signed_quote", scope="order", cohort="public", unit="rial",
                quantity=10, unit_price=80, tax=10, delivery=20, fees=5, terms="confirmed",
                observed="2026-04-01T10:00Z", valid_from="2026-04-01T10:00Z",
                expires="2026-04-04T10:00Z")
    return dict(data, **changes)


def review(*offers, **changes):
    data = dict(op="quote_review", scope="order", cohort="public", quantity=10, unit="rial",
                as_of="2026-04-01T12:00Z", purchase_at="2026-04-03T10:00Z", offers=offers)
    return evaluate(dict(data, **changes))


class QuoteTests(unittest.TestCase):
    def test_s064_executable_route_and_expiry(self):
        route = quote("route", quantity=1000, unit_price=70, tax=0, delivery=0, fees=1400)
        news = dict(route, id="news", kind="listing", unit_price=60, fees=None)
        result = review(news, route, quantity=1000)
        self.assertEqual(result["eligible"], {"route": 71400})
        expired = review(news, route, quantity=1000, purchase_at=route["expires"])
        self.assertTrue(expired["request_fresh_terms"])
        self.assertEqual(expired["expired_reference_only"], {"route": 71400})

    def test_s087_member_price_and_withdrawn_coupon(self):
        member = quote("coupon", kind="checkout", cohort="member", unit_price=60)
        result = review(quote(), member)
        self.assertEqual(result["eligible"], {"vendor": 835})
        self.assertIn("cohort", result["excluded"]["coupon"])
        self.assertEqual(review(member, cohort="member")["eligible"], {"coupon": 635})
        member["terms"] = "withdrawn"
        self.assertEqual(review(member, cohort="member")["eligible"], {})
        with self.assertRaises(ValueError):
            review(dict(member, account_id="private"))

    def test_s088_undated_screenshot_and_expiration(self):
        image = quote("old", kind="screenshot", unit_price=75, observed=None, expires=None)
        result = review(image, quote())
        self.assertEqual(result["eligible"], {"vendor": 835})
        self.assertIn("observed", result["excluded"]["old"])
        self.assertIn("kind", result["excluded"]["old"])
        expired = review(image, quote(), purchase_at="2026-04-04T13:30+03:30")
        self.assertTrue(expired["request_fresh_terms"])
        self.assertEqual(expired["expired_reference_only"], {"vendor": 835})
        self.assertEqual(expired["eligible"], {})
        self.assertFalse(expired["verified"])

    def test_terms_must_match_and_unknown_costs_are_never_zero(self):
        for field, value in (("unit", "toman"), ("quantity", 5), ("tax", None), ("fees", None),
                             ("delivery", None), ("terms", "unknown"), ("scope", "other"),
                             ("observed", "2026-04-02T10:00Z"), ("valid_from", "2026-04-04T06:00Z")):
            with self.subTest(field=field):
                result = review(quote(**{field: value}))
                self.assertIn(field, result["excluded"]["vendor"])
                self.assertEqual(result["eligible"], {})
        for changes in (dict(tax=True), dict(quantity=0), dict(unit_price=-1)):
            with self.assertRaises(ValueError):
                review(quote(**changes))
        with self.assertRaises(ValueError):
            review(quote(), quote())
        with self.assertRaises(ValueError):
            review(quote(), purchase_at="2026-04-01T11:59Z")
