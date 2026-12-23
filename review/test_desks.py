"""The calculator and the data desks, on made-up data: no network."""
import json
import math
import random
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from council import calc, committee, desks, market_desk, scout, web_mcp


def bars(n=600, drift=0.0, seed=5, volume=1000.0):
    rng, price, out, day = random.Random(seed), 100.0, [], date(2024, 1, 1)
    while len(out) < n:
        day += timedelta(days=1)
        if day.weekday() < 5:
            last, price = price, price * math.exp(rng.gauss(drift, 0.01))
            out.append((day.isoformat(), last, max(last, price) * 1.002, min(last, price) * 0.998, price, volume))
    return out


class CalcTests(unittest.TestCase):
    ROWS = [dict(claim="Rent is 45,000,000 toman a month"), dict(claim="Prices rose 42 percent in 2025"), dict(claim="اجاره ۴۵ میلیون تومان است")]

    def run_it(self, formula, *inputs, question="زن ۶۲ ساله با کراتینین ۱٫۶"):
        return calc.compute(dict(formula=formula, inputs=[dict(name=n, value=v, **{"from": s}, **more) for n, v, s, more in inputs]), self.ROWS, question)

    def test_values_are_found_where_they_are_said_to_stand(self):
        self.assertEqual(self.run_it("rent * 12", ("rent", 45e6, "row 1", {}))["value"], 540e6)
        self.assertEqual(self.run_it("rent * 12", ("rent", 45e6, "row 3", {}))["value"], 540e6)
        self.assertAlmostEqual(self.run_it("1 + p", ("p", 0.42, "row 2", {}))["value"], 1.42)
        self.assertAlmostEqual(self.run_it("egfr(cr, age, 1)", ("cr", 1.6, "question", {}), ("age", 62, "question", {}))["value"], 36.24, places=1)

    def test_an_assumption_gives_a_range(self):
        out = self.run_it("rent * m", ("rent", 45e6, "row 1", {}), ("m", 3, "assumption", dict(low=2, high=5)))
        self.assertEqual((out["low"], out["value"], out["high"]), (90e6, 135e6, 225e6))

    def test_what_cannot_be_trusted_is_refused(self):
        rent = ("rent", 45e6, "row 1", {})
        for formula, inputs in (("rent * 2", [("rent", 50e6, "row 1", {})]), ("rent * 2", [("rent", 45e6, "row 9", {})]),
                                ("rent * m", [rent, ("m", 3, "assumption", {})]), ("m * 2", [("m", 3, "assumption", dict(low=2, high=5))]),
                                ("rent * 2", [rent, ("age", 62, "question", {})]), ("rent / 0", [rent]), ("rent ** 1e9", [rent]),
                                ("__import__('os').getcwd() + rent", [rent]), ("rent.real", [rent]), ("[rent]", [rent])):
            with self.assertRaises(ValueError, msg=formula):
                self.run_it(formula, *inputs)

    def test_a_figure_written_into_the_formula_is_refused(self):
        rent = ("rent", 45e6, "row 1", {})
        for formula in ("rent * 6", "rent * 1.37", "rent + 50000000", "min(rent, 9)"):
            with self.assertRaisesRegex(ValueError, "without a source"):
                self.run_it(formula, rent)
        self.assertEqual(self.run_it("rent * 12 / 100", rent)["value"], 5.4e6)

    def test_the_study_shows_what_the_result_hangs_on_and_where_it_flips(self):
        rows = [dict(claim="Rent is 45,000,000 toman a month"), dict(claim="A comparable shop costs 80,000,000 toman a month")]
        request = dict(formula="(new - rent) * months - offer", threshold=0, inputs=[
            dict(name="rent", value=45e6, **{"from": "row 1"}), dict(name="new", value=80e6, **{"from": "row 2"}),
            dict(name="months", value=6, low=3, high=6, **{"from": "assumption"}), dict(name="offer", value=300e6, low=0, high=600e6, **{"from": "assumption"})])
        out = calc.study(request, rows, "q")
        self.assertEqual((out["value"], out["low"], out["high"]), (-90e6, -495e6, 210e6))
        self.assertEqual([s["name"] for s in out["swings"]], ["offer", "months"])           # the widest swing first
        self.assertAlmostEqual(out["swings"][0]["flips_at"], 210e6, delta=1)
        self.assertIsNone(out["swings"][1]["flips_at"])                                     # months alone never bring it to zero
        self.assertIsNone(calc.study(dict(request, threshold=None), rows, "q")["swings"][0]["flips_at"])
        self.assertEqual(calc.compute(request, rows, "q"), {k: out[k] for k in ("value", "low", "high", "used", "assumed")})

    def test_rates_and_shares(self):
        self.assertAlmostEqual(calc.FUNCTIONS["chance_in_window"](5, 500, 100), 1 - math.exp(-1))
        low, high = calc.FUNCTIONS["share_low"](7, 9), calc.FUNCTIONS["share_high"](7, 9)
        self.assertTrue(0.44 < low < 0.46 and 0.93 < high < 0.95)
        self.assertAlmostEqual(calc.FUNCTIONS["payment"](1000, 0.01, 12), 88.85, places=2)


class MarketDeskTests(unittest.TestCase):
    def test_the_market_is_the_one_named_first(self):
        self.assertEqual(market_desk.market_of("XAUUSD against bitcoin"), "gold")
        self.assertEqual(market_desk.market_of("سیگنال طلا"), "gold")
        self.assertIsNone(market_desk.market_of("Will the shop lease end?"))

    def test_indicators_and_volume(self):
        up = [(f"d{i}", 100 + i, 101.5 + i, 99.5 + i, 101 + i, 1000.0 + 10 * i) for i in range(80)]
        strength, plus, minus = market_desk.adx(up)
        self.assertTrue(strength > 90 and plus > minus)
        facts = market_desk.volume_facts(up)
        self.assertIsNone(facts["up_down"])
        self.assertTrue(facts["balance_20"] > 0 and facts["last_vs_usual"] > 1)
        profile = market_desk.volume_profile([("a", 10, 11, 10, 11, 1.0)] * 3 + [("b", 20, 21, 20, 21, 50.0)])
        self.assertTrue(20 <= profile["busiest"] <= 21 and profile["value_low"] >= 19)

    def test_an_indicator_state_on_random_prices_is_called_chance(self):
        rows = market_desk.signal_history(bars(2000))
        told = [r[h] for r in rows for h in (5, 20) if "rose" in r[h]]
        self.assertTrue(told)
        self.assertLessEqual(sum(t["beyond_chance"] for t in told), 3)

    def test_drivers_find_the_planted_cause(self):
        rng, dollar = random.Random(1), bars(300, seed=2)
        gold, price = [], 100.0
        for i, b in enumerate(dollar):
            price *= math.exp(-1.5 * math.log(b[4] / dollar[i - 1][4]) + rng.gauss(0, 0.001)) if i else 1
            gold.append((b[0], price, price, price, price, 1.0))
        found = market_desk.drivers(dict(GLD=gold, UUP=dollar))
        self.assertAlmostEqual(found["beta"]["UUP"], -1.5, delta=0.05)
        self.assertGreater(found["r_squared"], 0.95)

    def test_a_planted_shock_is_found_and_recognised_when_it_comes_back(self):
        rng, shares, market, day = random.Random(4), [], [], date(2018, 1, 1)
        for i in range(1500):
            day += timedelta(days=1)
            hit = any(start <= i < start + 10 for start in range(100, 1500, 150)) or i >= 1490
            shares.append((day.isoformat(), rng.gauss(0, 0.005) - (0.03 if hit else 0)))
            market.append((day.isoformat(), rng.gauss(0, 0.005) - (0.02 if hit else 0)))

        def history(moves):
            price, out = 100.0, []
            for d, m in moves:
                price *= math.exp(m)
                out.append((d, price, price, price, price, 1.0))
            return out
        found = {s["shock"]: s for s in market_desk.shocks(dict(GLD=history(market), SPY=history(shares)))}
        self.assertEqual(set(found), {"shares fall hard"})
        row = found["shares fall hard"]
        self.assertEqual((row["windows"], row["rose"]), (8, 0))
        self.assertLess(row["median"], -0.1)
        self.assertGreater(row["likeness"], 0.9)

    def test_similar_days_on_random_prices_say_nothing(self):
        found = market_desk.alike(dict(GLD=bars(1500), UUP=bars(1500, seed=8)))
        self.assertEqual(found["cases"], 25)
        self.assertFalse(found["after"][20]["beyond_chance"])
        self.assertIsNone(market_desk.alike(dict(GLD=bars(600), UUP=bars(600, seed=8))))

    def test_options_give_back_the_volatility_that_made_the_prices(self):
        now, rate = datetime(2026, 12, 22, 21, tzinfo=timezone.utc), 0.045
        years = 30 / 365.25
        chain = [dict(expirygroup="January 21, 2027")]
        for strike in range(80, 121, 2):
            quote = {}
            for side, call in (("c", True), ("p", False)):
                value = market_desk._black(100.0, strike, years, 0.25, rate, call)[0]
                quote.update({f"{side}_Bid": f"{value * 0.999:.4f}", f"{side}_Ask": f"{value * 1.001:.4f}", f"{side}_Openinterest": "10", f"{side}_Volume": "1"})
            chain.append(dict(quote, expirygroup="", strike=f"{strike}.00"))
        found = market_desk.options(chain, now, rate)[0]
        self.assertAlmostEqual(found["at_the_money"], 0.25, delta=0.01)
        self.assertAlmostEqual(found["skew"], 0, delta=0.01)
        self.assertAlmostEqual(market_desk.chance_above(found, 100), 0.49, delta=0.02)

    def test_positions_are_compared_with_a_report_at_least_five_days_older(self):
        row = lambda day, long: dict(report_date_as_yyyy_mm_dd=f"{day}T00:00", m_money_positions_long_all=str(long), m_money_positions_short_all="10",
                                     open_interest_all="1000")
        start = date(2026, 6, 2)
        rows = [row((start + timedelta(days=7 * i)).isoformat(), 100 + i) for i in range(20)]
        last = start + timedelta(days=7 * 19)
        rows.append(row((last + timedelta(days=2)).isoformat(), 500))
        found = market_desk.positions(rows)
        self.assertEqual((found["previous"], found["net_change"]), ((last - timedelta(days=7)).isoformat(), 382))

    def test_a_weekend_event_is_measured_on_the_next_trading_day(self):
        history = bars(100)
        friday = next(i for i, b in enumerate(history) if i > 70 and date.fromisoformat(b[0]).weekday() == 4)
        saturday = (date.fromisoformat(history[friday][0]) + timedelta(days=1)).isoformat()
        found = market_desk.event_moves([dict(date=saturday, event="attack"), dict(date="2030-01-01", event="later")], history)
        self.assertEqual([e["traded"] for e in found], [history[friday + 1][0]])


class DeskTests(unittest.TestCase):
    def test_a_field_without_a_desk_and_a_source_that_fails(self):
        self.assertIsNone(desks.measure(dict(field="medicine"), "creatinine"))
        with mock.patch.object(desks, "crisis_markets", side_effect=ValueError("down")), \
                mock.patch.object(desks, "shipping", return_value=dict(topic="Ships", url="u", observed="2026-12-20", text="4 a day")):
            found = desks.measure(dict(field="geopolitics", terms_en=["iran strike"]), "Will there be a strike?")
        self.assertEqual((len(found["sections"]), found["missing"]), (1, ["crisis markets"]))
        self.assertIn("Not available: crisis markets", desks.as_text(found))

    def test_ship_traffic_is_compared_with_a_year_earlier(self):
        start = date(2025, 11, 1)
        rows = [dict(attributes=dict(date=(start + timedelta(days=i)).isoformat(), n_total=60 if i < 100 else 4, n_tanker=30 if i < 100 else 1))
                for i in range(415)]
        with mock.patch.object(desks, "_json", return_value=dict(features=rows)):
            text = desks.shipping("Strait of Hormuz")["text"]
        self.assertIn("last 7 days 4 a day", text)
        self.assertIn("a year earlier: 60 a day, 30 tankers", text)


class ScoutTests(unittest.TestCase):
    def test_a_pull_that_does_not_fit_its_service_is_never_made(self):
        bad = [dict(service="world_bank", subject="iran", detail="x"), dict(service="fetch", subject="http://127.0.0.1"), dict(service="github", subject="../../etc/passwd"),
               dict(service="stock", subject="AAPL; rm"), dict(service="fx", subject="USD"), dict(service="drug_label", subject="metformin", detail="extra")]
        with mock.patch.object(scout, "_json") as read:
            out = scout.run(bad)
        read.assert_not_called()
        self.assertEqual((out["sections"], len(out["missing"])), ([], 6))
        self.assertIsNone(scout.run([]))
        self.assertEqual(len(scout.catalogue().splitlines()), len(scout.SERVICES))

    def test_a_yearly_figure_is_set_beside_its_own_past(self):
        rows = [dict(date=str(year), value=value, indicator=dict(value="Inflation"), country=dict(value="Iran")) for year, value in
                ((2025, 42.0), (2024, 32.0), (2020, 30.0), (2015, 12.0), (1995, 50.0), (2026, None))]
        with mock.patch.object(scout, "_json", return_value=[{}, rows]) as read:
            out = scout.run([dict(service="world_bank", subject="IRN", detail="FP.CPI.TOTL.ZG")], date(2026, 12, 22))
        self.assertIn("/country/IRN/indicator/FP.CPI.TOTL.ZG", read.call_args.args[0])
        text = out["sections"][0]["text"]
        self.assertIn("2025: 42; earlier 2024: 32; 2020: 30; 2015: 12. Highest since 1995: 50 (1995)", text)
        self.assertEqual(out["sections"][0]["observed"], "2025-12-31")

    def test_a_service_that_does_not_answer_costs_only_its_own_pull(self):
        def read(url):
            if "github" in url:
                raise web_mcp.FetchFailure("down", "transient")
            return dict(data=dict(last_day=1, last_week=7, last_month=30))
        with mock.patch.object(market_desk, "_get", side_effect=lambda url: (_ for _ in ()).throw(web_mcp.FetchFailure("down", "transient"))), \
                mock.patch.object(scout, "_json", side_effect=read):
            out = scout.run([dict(service="github", subject="a/b"), dict(service="pypi", subject="requests")], date(2026, 12, 22))
        self.assertEqual(([s["topic"] for s in out["sections"]], out["missing"]), (["PyPI package requests"], ["github a/b: no answer"]))


class CommitteeRules(unittest.TestCase):
    SEATS = [dict(seat=n) for n in ("A", "B", "C", "D")]

    def test_every_field_has_a_team(self):
        for field in json.loads(web_mcp.SOURCES_FILE.read_text(encoding="utf-8"))["fields"]:
            self.assertIn(field, committee.HOUSES)
            self.assertGreaterEqual(len(committee.staff([], field)), 5)

    def test_every_finding_is_read_and_none_by_everyone(self):
        shares = [dict(seat=n.lower(), items=["N1", "N1", "N2", "N9"]) for n in "ABCD"]
        out = committee.assign(shares, self.SEATS, ["N1", "N2", "N3", "D1"])
        read = [key for keys in out.values() for key in keys]
        self.assertEqual(set(read), {"N1", "N2", "N3", "D1"})
        self.assertEqual((read.count("N1"), read.count("N3")), (3, 1))

    def test_a_withdrawn_stop_no_longer_counts(self):
        paper = dict(stance=1, probability=0.4, stop="too risky")
        self.assertEqual(committee.tally(dict(A=paper), {})["stops"], dict(A="too risky"))
        self.assertEqual(committee.tally(dict(A=paper), dict(A=dict(stance=1, probability=None)))["stops"], {})
        # A final answer may carry its own stop, also as the word "none": that crashed the count once.
        kept = committee.tally(dict(A=paper, B=dict(stance=2)), dict(A=dict(stance=-1, probability=0.3, stop="still too risky")))
        self.assertEqual((kept["stops"], kept["changed_after_objections"], kept["split"]), (dict(A="still too risky"), ["A"], True))
        self.assertEqual(committee.tally(dict(A=paper), dict(A=dict(stance=1, stop="none")))["stops"], {})

    def test_a_seat_that_moves_without_evidence_is_counted_with_its_first_figures(self):
        papers = dict(A=dict(stance=1, probability=0.7), B=dict(stance=1, probability=0.3), C=dict(stance=1, probability=0.35))
        shown = "OBJECTIONS: see https://data.example.org/report"
        moved = dict(stance=1, probability=0.4, moved_by="the others are probably right")
        cited = dict(stance=1, probability=0.4, moved_by="the count in https://data.example.org/report.")
        self.assertEqual([committee.grounded(moved, papers["A"], shown), committee.grounded(cited, papers["B"], shown),
                          committee.grounded(dict(cited, moved_by="see https://other.example.org/x"), papers["B"], shown),     # a link the seat was never shown
                          committee.grounded(dict(papers["C"], moved_by="nothing"), papers["C"], shown)], [False, True, False, True])
        vote = committee.tally(papers, dict(A=dict(moved, grounded=False), B=dict(cited, grounded=True)))
        self.assertEqual((vote["moved_without_evidence"], vote["spread_before"], vote["probabilities"]["A"]), (["A"], 0.4, 0.4))
        self.assertEqual((vote["median"], vote["split"]), (0.4, True))          # counted: 0.7, 0.4 and 0.35
        old = committee.tally(papers, dict(A=moved, B=cited))                   # answers stored before this rule: counted as they were said
        self.assertEqual((old["split"], old["median"], old["moved_without_evidence"]), (False, 0.4, []))

    def test_only_a_whole_address_that_was_shown_is_a_ground(self):
        paper, shown = dict(stance=1, probability=0.7), "- [1A] claim (https://a.example/x2)\nowner says owner://answer-3.md\n<https://a.example/y>"
        moved = lambda by: committee.grounded(dict(stance=1, probability=0.4, moved_by=by), paper, shown)
        self.assertEqual([moved(by) for by in ("https://a.example/x", "https://a.example/x23", "[the count](https://a.example/x2)",
                                               "(https://a.example/x2).", "'https://a.example/x2'", "`https://a.example/y`,", "owner://answer-3.md", "owner://other.md")],
                         [False, False, True, True, True, True, True, False])

    def test_the_blind_answer_is_judged_against_the_counted_stances(self):
        papers = {seat: dict(stance=1) for seat in "ABC"}
        vote = committee.tally(papers, {seat: dict(stance=-1, grounded=False) for seat in "ABC"})
        self.assertEqual((vote["counted_stances"], vote["stances"]), (dict(A=1, B=1, C=1), dict(A=-1, B=-1, C=-1)))
        blind = dict(answer="a", stance=-1, because="b", differs_if="d")
        self.assertTrue(committee.rival(dict(vote=vote), blind))
        self.assertEqual(committee.rival(dict(vote={k: v for k, v in vote.items() if k != "counted_stances"}), blind), "")     # stored before the key

    def test_a_true_citation_survives_what_follows_it(self):
        paper = dict(stance=1, probability=0.7)
        moved = lambda by, shown: committee.grounded(dict(stance=1, probability=0.4, moved_by=by), paper, shown)
        x = "see https://a.example/x now"
        after = ["؟", "!", "?", "۔", "|", "}", "،", "؛", "؟ادامه", "|title", "در گزارش", "\u200cها", "/", "»است"]
        self.assertEqual([tail for tail in after if not moved("https://a.example/x" + tail, x)], [])
        self.assertTrue(moved("https://a.example/x", "see https://a.example/x/ now"))
        self.assertTrue(moved("HTTPS://A.Example/x", x))
        for other in ("http://a.example/x", "https://a.example/X", "https://a.example/x2", "https://a.example/x?page=2", "https://a.example/xy"):
            self.assertFalse(moved(other, x), other)
        fa = ["https://fa.wikipedia.org/wiki/تهران", "https://fa.wikipedia.org/wiki/می\u200cشود", "https://fa.wikipedia.org/wiki/%D8%AA%D9%87",
              "https://a.example/s?q=تهران", "https://a.example/café"]
        for url in fa:
            self.assertEqual([moved(url + tail, f"- claim ({url})") for tail in ("", "؟", "\u200c")], [True] * 3, url)
        self.assertFalse(moved("https://fa.wikipedia.org/wiki/شیراز", f"- claim ({fa[0]})"))

    def test_an_owner_file_name_is_compared_whole(self):
        paper, shown = dict(stance=1, probability=0.7), "- [1A] claim owner://my file.md\n- claim (owner://گزارش Q1 (نهایی).PDF)"
        moved = lambda by: committee.grounded(dict(stance=1, probability=0.4, moved_by=by), paper, shown)
        self.assertEqual([moved(by) for by in ("the rent in owner://my file.md.", "owner://my file.mdدر", "owner://گزارش Q1 (نهایی).PDF",
                                               "owner://my other.md", "owner://my", "owner://my file.mdx", "owner://گزارش Q2.pdf")],
                         [True, True, True, False, False, False, False])

    def test_rounding_noise_and_a_missing_figure_are_no_move(self):
        paper = dict(stance=1, probability=0.3)
        self.assertTrue(committee.grounded(dict(stance=1, probability=0.1 + 0.2, moved_by="nothing"), paper, ""))
        self.assertTrue(committee.grounded(dict(stance=1, moved_by="nothing"), paper, ""))          # the paper's figure stands
        self.assertTrue(committee.grounded(dict(stance=1, probability=None), dict(stance=1), ""))
        self.assertFalse(committee.grounded(dict(stance=1, probability=0.5), dict(stance=1), ""))   # a figure that appears is a move
        self.assertFalse(committee.grounded(dict(stance=-1), paper, ""))
        vote = committee.tally(dict(A=dict(stance=1), B=paper), dict(A=dict(stance=-1, probability=0.9, grounded=False)))
        self.assertEqual((vote["median"], vote["spread_before"], vote["split"]), (0.3, None, True))

    def test_code_limits_the_size(self):
        vote = dict(split=False, stops={})
        self.assertEqual(committee.limit(dict(size="large", has_edge=True), vote)["size"], "large")
        for has_edge, change in ((False, {}), (True, dict(split=True)), (True, dict(stops=dict(A="x")))):
            cut = committee.limit(dict(size="Large", has_edge=has_edge), dict(vote, **change))
            self.assertEqual(cut["size"], "small")
            self.assertTrue(cut["size_limited_by"])
        self.assertEqual(committee.limit(dict(size="none", has_edge=False), vote)["size"], "none")


if __name__ == "__main__":
    unittest.main()
