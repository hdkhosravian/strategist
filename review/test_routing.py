import unittest

from council.intake import interview
from council.operations import timeline
from review.test_evidence import check, source


class RoutingTests(unittest.TestCase):
    def test_s031_challenge_premise_and_reopen_operations(self):
        for language, words in (("en", ("announced", "signer", "operations")),
                                ("fa", ("استخدام", "امضاکننده", "عملیات"))):
            for choice, term in zip("ABC", words):
                self.assertIn(term, interview(language, choice)["next_check"])

    def test_s034_six_copies_and_limited_audit(self):
        press = [source(str(i), document=f"paper-{i}", family="press", scope="national",
                        unit="share", stage="observation", excerpt="We lead") for i in range(6)]
        audit = source("audit", scope="city", document="panel", family="auditor",
                       unit="share", stage="observation", excerpt="City only")
        args = dict(claim="Market leadership", stage="observation", unit="share")
        result = check(*press, audit, scope="national", **args)
        self.assertEqual(result["without_family"], {"press": "unknown"})
        self.assertEqual(result["excluded"]["audit"], ["scope"])
        self.assertFalse(result["verified"])
        city = check(*press, audit, scope="city", **args)
        self.assertEqual(city["families"], {"auditor": ["audit"]})

    def test_s042_sequence_and_parallel_research(self):
        steps = [dict(id=name, site="A", start=f"2026-03-0{a}T10:00Z", end=f"2026-03-0{b}T10:00Z")
                 for name, a, b in (("lease", 1, 2), ("install", 2, 5),
                                    ("certify", 5, 6), ("invoice", 6, 7))]
        data = dict(op="timeline", sites=["A"], steps=steps)
        self.assertEqual(timeline(data)["verify_longest"], ["install"])
        self.assertEqual(timeline(data)["parallel_site_checks"], [])
        data["sites"].append("B")
        self.assertEqual(timeline(data)["parallel_site_checks"], ["A", "B"])
        for change in (dict(site="B"), dict(start=steps[0]["start"]), dict(id="lease")):
            with self.assertRaises(ValueError):
                timeline(dict(data, steps=[*steps[:2], dict(steps[2], **change), steps[-1]]))
