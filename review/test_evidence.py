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
    def test_challenge_removes_all_translations_and_preserves_counterevidence(self):
        copies = [source(), source("b", document="translation")]
        self.assertEqual(check(*copies)["without_family"], {"bank": "unknown"})
        independent = source("c", document="account", family="owner")
        self.assertEqual(check(*copies, independent)["sensitive_to"], [])
        contrary = dict(independent, stance="contradicts")
        self.assertEqual(check(*copies, contrary)["without_family"],
                         {"bank": "contradicted", "owner": "supported"})
        self.assertEqual(check(*copies, contrary)["sensitive_to"], ["bank", "owner"])
        self.assertEqual(check(source(), source("b", stance="contradicts"))["without_family"],
                         {"bank": "unknown"})

    def test_s062_s069_notice_window_venue_and_exemptions(self):
        notice = source(stage="observation", scope="venue-A.stock", effective_from="2026-04-03T10:00Z",
                        expires="2026-04-04T10:00Z", excerpt="دامنه نوسان")
        claim = dict(scope=notice["scope"], stage="observation", claim="rule in effect")
        self.assertIn("effective_from", check(notice, **claim)["excluded"]["a"])
        claim["as_of"] = notice["effective_from"]
        self.assertEqual(check(notice, **claim)["status"], "supported")
        for change in (dict(stage="settlement"), dict(scope="venue-A.exempt-fund"),
                       dict(scope="venue-B.stock"), dict(as_of=notice["expires"])):
            self.assertEqual(check(notice, **dict(claim, **change))["status"], "unknown")
        with self.assertRaises(ValueError):
            check(dict(notice, expires=notice["effective_from"]), **claim)

    def test_s081_s083_bilingual_queries_do_not_establish_identity(self):
        from council.evidence import research_plan
        data = dict(op="research_plan", period="۱۴۰۵", subject_fa="شرکت نمونه",
                    subject_en="Example", topic="identity")
        for topic in ("identity", "settlement", "service", "trading", "filing", "band"):
            result = research_plan(dict(data, topic=topic))
            self.assertTrue(result["manual_only"])
            self.assertFalse(result["snippets_are_evidence"])
            for language in ("fa", "en"):
                original, contrary = result["queries"][language]
                self.assertNotEqual(original, contrary)
                self.assertIn(data["subject_" + language], original)
                self.assertIn(data["period"], contrary)
        original = "شركت\u200cيك ۱۲"
        plan = research_plan(dict(data, subject_fa=original))
        self.assertIn(original, plan["queries"]["fa"][0])
        self.assertEqual(plan["lookup_keys"]["fa"], "شرکت یک 12")
        for change in (dict(subject_fa=" "), dict(subject_en="a\nb"), dict(topic="other"),
                       dict(period="year\n"), dict(url="private")):
            with self.assertRaises(ValueError):
                research_plan(dict(data, **change))
        self.assertEqual(check(source(scope="registry-2"), scope="registry-1")["status"], "unknown")

    def test_invisible_provenance_cannot_support_a_claim(self):
        for field in ("issuer", "document", "locator", "excerpt", "limitations", "period"):
            for value in (" \u200c\u200f", "\u200b", "\ufeff", "\ud800"):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    check(source(**{field: value}))
        original = "صورت\u200cحساب ۱۲"
        self.assertEqual(check(source(excerpt=original))["sources"][0]["excerpt"], original)

    def test_document_aliases_cannot_claim_independent_origins(self):
        for first, second in (
            ("private-42", " private-42 "),
            ("café", "cafe\u0301"),
            ("HTTPS://Example.org/Doc#page=1", "https://example.org/Doc#page=2"),
        ):
            with self.subTest(first=first), self.assertRaises(ValueError):
                check(source(document=first), source("b", family="other", document=second))
        # A query may select an entirely different report.
        docs = [source(document="https://example.org/r?id=1"),
                source("b", family="other", document="https://example.org/r?id=2")]
        self.assertEqual(len(check(*docs)["families"]), 2)
        for invalid in ("https:///missing-host", "https://name@example.org/doc",
                        "https://example.org:99999/doc", "https://example.org/a b"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check(source(document=invalid))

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
