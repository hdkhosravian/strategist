import io
import json
import unittest
from contextlib import redirect_stdout

from council.cli import run


def request():
    return dict(op="evidence", claim="وجه تسویه شد", as_of="2026-04-02T10:00Z",
                scope="order42", jurisdiction="IR", unit="toman", stage="settlement",
                period="2026-04", sources=[])


def source(ref="a", **changes):
    item = dict(id=ref, family="bank", issuer="بانک", document="private-42",
                locator="صفحه ۱، سطر ۳", excerpt="پرداخت شد", limitations="One transfer",
                observed="2026-04-01T10:00Z", published="2026-04-01T11:00Z",
                retrieved="2026-04-01T12:00Z", coverage="complete", stance="supports",
                scope="order42", jurisdiction="IR", unit="toman", stage="settlement",
                period="2026-04")
    return dict(item, **changes)


def check(*sources, **changes):
    data = dict(request(), sources=sources)
    data.update(changes)
    output = io.StringIO()
    with redirect_stdout(output):
        run(None, io.StringIO(json.dumps(data)))
    return json.loads(output.getvalue())


class EvidenceTests(unittest.TestCase):
    def test_syndication_and_minority_survive_reordering(self):
        a = source()
        b = source("b", document="paper", issuer="Other", excerpt="Paid")
        c = source("c", family="recipient", document="private-7", stance="contradicts",
                   excerpt="هنوز واریز نشده است")
        result = check(a, b, c)
        self.assertEqual(result["status"], "disputed")
        self.assertEqual(result["families"], {"bank": ["a", "b"], "recipient": ["c"]})
        self.assertEqual(result["sources"], [a, b, c])
        self.assertEqual(check(c, b, a)["status"], "disputed")
        self.assertEqual(check(a, b)["status"], "supported")
        self.assertEqual(check(c)["status"], "contradicted")
        self.assertFalse(result["verified"])

    def test_conflict_inside_one_family_still_counts(self):
        result = check(source(), source("b", stance="contradicts"))
        self.assertEqual(result["status"], "disputed")
        self.assertEqual(len(result["families"]), 1)

    def test_mismatch_and_partial_sources_are_only_leads(self):
        self.assertEqual(check()["status"], "unknown")
        for field, value in (("unit", "rial"), ("period", "2025-04"), ("scope", "other"),
                             ("jurisdiction", "other"), ("stage", "invoice"),
                             ("stage", "quote"), ("coverage", "partial"),
                             ("coverage", "snippet")):
            with self.subTest(field=field, value=value):
                result = check(source(**{field: value}))
                self.assertEqual(result["status"], "unknown")
                self.assertIn(field, result["excluded"]["a"])
                self.assertEqual(result["families"], {})

    def test_late_and_expired_sources_do_not_leak_into_review(self):
        for field in ("observed", "published", "retrieved"):
            item = source(**{field: "2026-04-02T13:31+03:30"})
            if field != "retrieved":
                item["retrieved"] = item[field]
            self.assertIn(field, check(item)["excluded"]["a"])
        quote = source(stage="quote")
        self.assertEqual(check(quote, stage="quote")["status"], "unknown")
        quote["expires"] = "2026-04-02T13:30+03:30"
        self.assertEqual(check(quote, stage="quote")["status"], "unknown")
        quote["expires"] = "2026-04-02T13:31+03:30"
        self.assertEqual(check(quote, stage="quote")["status"], "supported")

    def test_reject_ambiguous_provenance(self):
        for sources in ([source(), source()], [source(), source("b", family="other")],
                        [source(stance="maybe")], [source(locator=" ")], [source(extra=True)],
                        [source(retrieved="2026-04-01T08:00Z")], [None]):
            with self.subTest(sources=sources), self.assertRaises(ValueError):
                check(*sources)
        with self.assertRaises(ValueError):
            check(source(), as_of="yesterday")
