"""Coverage gate: every driver on the decision map needs current, sufficiently sourced evidence."""
import unittest

from council.coverage import coverage


def request(**changes):
    data = dict(
        op="coverage", as_of="2026-12-19",
        drivers=[
            dict(id="fx", question="Exchange rate path", max_age_days=7, decisive=True),
            dict(id="inflation", question="Inflation and cost of money", max_age_days=45, decisive=True),
            dict(id="rules", question="Permit rules", max_age_days=400, decisive=False),
            dict(id="alternatives", question="Other uses of the capital", max_age_days=30, decisive=True),
        ],
        claims=[
            dict(driver="fx", observed="2026-12-17", family="market-a", confidence="high"),
            dict(driver="fx", observed="2026-12-18", family="market-b", confidence="medium"),
            dict(driver="inflation", observed="2026-12-01", family="stat-centre", confidence="high"),
            dict(driver="inflation", observed="2026-12-02", family="stat-centre", confidence="high"),
            dict(driver="rules", observed="2026-03-01", family="municipality", confidence="medium"),
            dict(driver="alternatives", observed="2025-12-01", family="news-a", confidence="low"),
            dict(driver="alternatives", observed="2025-11-01", family="news-b", confidence="low"),
        ])
    data.update(changes)
    return data


class CoverageTests(unittest.TestCase):
    def test_states_gaps_and_gate(self):
        result = coverage(request())
        states = {d["id"]: d["state"] for d in result["drivers"]}
        self.assertEqual(states, dict(fx="covered", inflation="single_source", rules="covered",
                                      alternatives="stale"))
        self.assertFalse(result["ready"])
        self.assertEqual([g["driver"] for g in result["gaps"]], ["inflation", "alternatives"])
        self.assertEqual(result["drivers"][0]["freshest_age_days"], 1)
        self.assertEqual(result["drivers"][3]["freshest_age_days"], 383)

    def test_missing_driver_and_ready_when_all_decisive_covered(self):
        data = request()
        data["claims"] = data["claims"][:2]
        missing = coverage(data)
        self.assertEqual([d["state"] for d in missing["drivers"]], ["covered", "missing", "missing", "missing"])
        self.assertFalse(missing["ready"])
        data = request()
        data["claims"] += [dict(driver="inflation", observed="2026-12-10", family="central-bank", confidence="high"),
                           dict(driver="alternatives", observed="2026-12-15", family="market-a", confidence="medium"),
                           dict(driver="alternatives", observed="2026-12-16", family="exchange", confidence="medium")]
        ready = coverage(data)
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["gaps"], [])

    def test_non_decisive_gap_does_not_block_but_is_listed(self):
        data = request()
        data["claims"] = [c for c in data["claims"] if c["driver"] != "rules"]
        data["claims"] += [dict(driver="inflation", observed="2026-12-10", family="central-bank", confidence="high"),
                           dict(driver="alternatives", observed="2026-12-15", family="market-a", confidence="medium"),
                           dict(driver="alternatives", observed="2026-12-16", family="exchange", confidence="medium")]
        result = coverage(data)
        self.assertTrue(result["ready"])
        self.assertEqual(result["open_background"], ["rules"])

    def test_rejects_unknown_drivers_future_dates_and_bad_fields(self):
        for bad in (dict(claims=[dict(driver="ghost", observed="2026-12-01", family="a", confidence="high")]),
                    dict(claims=[dict(driver="fx", observed="2027-01-01", family="a", confidence="high")]),
                    dict(claims=[dict(driver="fx", observed="yesterday", family="a", confidence="high")]),
                    dict(claims=[dict(driver="fx", observed="2026-12-01", family="a", confidence="sure")]),
                    dict(drivers=[]), dict(as_of="soon"),
                    dict(drivers=[dict(id="fx", question="q", max_age_days=0, decisive=True)]),
                    dict(drivers=[dict(id="fx", question="q", max_age_days=7, decisive=True)] * 2)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                coverage(request(**bad))


class EvidenceQualityTests(unittest.TestCase):
    def test_snippets_do_not_count_and_one_site_is_one_family(self):
        result = coverage(request(
            drivers=[dict(id="fx", question="Exchange rate", max_age_days=7, decisive=True),
                     dict(id="wage", question="Wage decree", max_age_days=300, decisive=True)],
            claims=[
                dict(driver="fx", observed="2026-12-18", family="a", confidence="high",
                     url="https://www.news.co.ir/x", opened=True),
                dict(driver="fx", observed="2026-12-18", family="b", confidence="high",
                     url="https://news.co.ir/y", opened=True),
                dict(driver="wage", observed="2026-12-18", family="c", confidence="low",
                     url="https://example.com/z", opened=False),
            ]))
        states = {d["id"]: d["state"] for d in result["drivers"]}
        self.assertEqual(states, dict(fx="single_source", wage="unopened"))
        self.assertEqual(result["drivers"][1]["unopened"], 1)

    def test_rejects_bad_url_and_opened(self):
        base = dict(driver="fx", observed="2026-12-18", family="a", confidence="high")
        for bad in (dict(url="ftp://host.com/a"), dict(url="https://localhost/a"), dict(opened="yes")):
            with self.assertRaises(ValueError):
                coverage(request(claims=[{**base, **bad}]))
