"""Regressions for docs/superpowers/specs/2026-12-24-run-review-findings.md. No model is called and nothing is fetched."""
import json
import re
import unittest
from unittest import mock

from council import asking, board, board_mcp, calc, desks, engine, prompts, web_mcp
from council import scout as desks_scout
from test_asking import DeskCase
from test_engine import FakeModel
from test_thinking import Recorder

VAN = "Buy a van for 900 million toman with a loan, or keep the 500 to 600 million in gold?"
ASKED = ["put the money into the bakery", "buy a share of one van"]


class AmountTests(unittest.TestCase):
    def test_an_amount_of_the_owner_leaves_the_query_and_the_subject_stays(self):
        said = VAN + " درآمد من ۴۵ میلیون تومان است و شش میلیارد بدهی دارم."
        for query, left in (("van price 900 million toman 2026", "van price 2026"),
                            ("Did vans sell at 500, then 900 million toman? official data", "did vans sell at? official data"),
                            ("a 900-million-toman van", "a van"),
                            ("قیمت ون ۹۰۰ میلیون تومانی", "قیمت ون"),
                            ("درآمد راننده 45 میلیون تومان", "درآمد راننده"),
                            ("بدهی ۶ میلیارد تومان", "بدهی"),
                            ("van worth 9 billion rial", "van worth")):
            self.assertEqual(asking.without_amounts(query, said), left)

    def test_what_the_owner_did_not_say_stays(self):
        for query in ("van price 700 million toman", "euro 4 van model 2018", "قیمت ون ۷۰۰ میلیون تومان", "Fed rate 900 basis points", "کتاب‌ها ۹۰۰"):
            self.assertEqual(asking.without_amounts(query, VAN), query)


class SearchTests(DeskCase):
    def test_no_search_carries_an_amount_the_owner_stated(self):
        eng = self.start("My reserve is 80 million toman.", is_forecast=False)
        with mock.patch.object(web_mcp, "search_web", return_value=dict(engine="fake", results=[])) as search:
            eng._search(self.need(), "rent 45 million a month Tehran")
            eng._search(self.need("b"), "reserve of 80 million toman")
            eng._search(self.need("c"), "80 million toman")
        self.assertEqual([c.args[0]["query"] for c in search.call_args_list], ["rent a month tehran", "reserve of"])
        self.assertNotIn("80 million", eng._fill("https://x.example.org/?q={q}", dict(title="80 million toman flat")))

    def test_a_forecast_keeps_the_level_it_asks_about(self):
        eng = self.start("", is_forecast=True)
        with mock.patch.object(web_mcp, "search_web", return_value=dict(engine="fake", results=[])) as search:
            eng._search(self.need(), "rent 45 million")
        self.assertEqual(search.call_args.args[0]["query"], "rent 45 million")

    def test_a_planned_address_with_the_owners_amount_is_not_opened(self):
        eng = self.start("", is_forecast=False)
        with mock.patch.object(eng, "fetch", return_value=(None, {})) as fetch:
            eng.gather(self.need(), dict(queries=[], routes=[dict(level=1, url="https://a.example.org/s?q=45%20million%20rent"),
                                                             dict(level=1, url="https://a.example.org/rent")]), set())
        self.assertEqual([c.args[1] for c in fetch.call_args_list], ["https://a.example.org/rent"])

    def test_fallback_queries_are_the_analysts_own_words_in_their_language(self):
        eng = self.start()
        need = self.need("Did rents rise this year")
        with mock.patch.object(eng, "_search", return_value=[]) as search, mock.patch.object(eng, "estimate"):
            eng.deeper(need, "analyst-a", [], ["اجاره بهای تهران", "rent index Tehran"])
        asked = [c.args[1] for c in search.call_args_list]
        self.assertEqual(len(asked), 3)
        self.assertFalse(any("Did rents rise" in query for query in asked))
        self.assertTrue(asked[0].startswith("اجاره بهای تهران ") and not re.search("[a-z]", asked[0]), asked)

    def test_a_host_that_only_fails_is_left_alone_for_the_rest_of_the_run(self):
        eng = self.start()
        for i in range(4):
            need = self.need(f"need number {i} {'abcd'[i] * 5}")
            eng.b("attempt", run_id=eng.run_id, need_id=need["id"], level=1, signature=f"dead.example.org/{i}", url=f"https://dead.example.org/{i}", outcome="transient")
        db = board.connect()
        self.addCleanup(db.close)
        self.assertTrue(board._run_blocked(db, eng.run_id, "dead.example.org"))
        self.assertFalse(board._run_blocked(db, eng.run_id, "alive.example.org"))


class AskedTests(DeskCase):
    def opened(self, **replies):
        frame = dict(FakeModel().reply(engine.SHARPEN, "", 1), is_forecast=False, asked=[*ASKED, "a van for 900 million toman", "  ", 7])
        self.model = Recorder(SHARPEN=frame, **replies)
        eng = engine.Engine(self.model, path=str(self.db), state_dir=self.tmp.name)
        eng.open(VAN, "standard", 60, "We could also put it into the bakery or buy a share of one van.")
        return eng

    def test_what_the_person_asked_for_reaches_every_step_that_draws_the_map(self):
        eng = self.opened()
        self.assertEqual(eng.frame["asked"], [*ASKED, "a van for"])
        eng.expand(["actors"])
        for schema in (engine.NEEDS, engine.CHECKS, engine.OPTIONS, engine.SELECT):
            self.assertIn(ASKED[0], self.model.shown(schema)[0], schema)
            self.assertNotIn("We could also", "".join(self.model.shown(schema)))
        self.assertTrue(set(ASKED) <= eng._titles())

    def test_a_selection_that_drops_a_request_gets_it_back(self):
        eng = self.opened()
        with mock.patch.object(self.model, "select", return_value=dict(needs=[])):
            chosen = eng.select([], 10, "strong")
        self.assertEqual([need["title"] for _, need in chosen][:2], ASKED)

    def test_the_answer_and_its_reader_are_given_the_list(self):
        eng = self.opened()
        with mock.patch.object(eng, "cold_read", return_value="") as read:
            eng.write_answer(None, {}, None)
        self.assertEqual(read.call_args.args[1][:2], ASKED)
        self.assertIn(ASKED[1], self.model.shown(engine.ANSWER)[0])

    def test_a_run_without_the_list_works_as_before(self):
        eng = self.start()
        self.assertEqual((eng.asked(), eng.asked_text()), ([], ""))

    def test_eight_options_are_kept(self):
        eng = self.start()
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=dict(options=[
            dict(name=f"o{i}", what="w", family="f", must_hold="m", test="t", pass_mark="p") for i in range(10)]))
        self.assertEqual(len(eng._options()), 8)

    def test_the_second_selection_sees_what_the_owner_was_asked(self):
        eng = self.opened()
        eng.ask_owner(["What does the van's title deed say?"])
        eng.select([("actors", dict(lens="l", title="t", question="q", serves="s", changes_if="c", decisive=False, value=0.5, uncertainty=0.5))], 5, "mid")
        self.assertIn("What does the van's title deed say?", self.model.shown(engine.SELECT)[-1])

    def test_a_fact_worded_from_the_owners_context_is_not_shown_to_the_selection(self):
        eng = self.opened()
        asking.raise_point(eng, "What does the loan from your brother cost?", source="open")
        eng.select([("actors", dict(lens="l", title="t", question="q", serves="s", changes_if="c", decisive=False, value=0.5, uncertainty=0.5))], 5, "mid")
        self.assertNotIn("brother", self.model.shown(engine.SELECT)[-1])


class CalculatorTests(unittest.TestCase):
    ROWS = [dict(claim="The coin is priced at 31 million and gold at 4,000 dollars an ounce", url="https://a.example.org")]

    def test_constants_of_units_stand_in_a_formula(self):
        item = lambda name, value: dict(name=name, value=value, **{"from": "row 1"})
        for formula, value in (("ounce / 31.1035", 4000 / 31.1035), ("ounce * 1000000000", 4e12), ("ounce / 31.1034768", 4000 / 31.1034768)):
            self.assertAlmostEqual(calc.compute(dict(formula=formula, inputs=[item("ounce", 4000)]), self.ROWS, "")["value"], value)
        with self.assertRaisesRegex(ValueError, "without a source"):
            calc.compute(dict(formula="ounce * 1.7", inputs=[item("ounce", 4000)]), self.ROWS, "")

    def test_a_checked_formula_is_read_at_other_values(self):
        request = dict(formula="12 * income - debt * rate", inputs=[dict(name="income", value=10), dict(name="debt", value=300), dict(name="rate", value=0.5)])
        self.assertEqual((calc.at(request, {}), calc.at(request, dict(income=15, unknown=3))), (-30, 30))


def assumed(name, value, low, high):
    return dict(name=name, value=value, low=low, high=high, why="w", meaning=name, **{"from": "assumption"})


GAIN = dict(possible=True, outcome="gain of the van over gold", unit="million", formula="12 * income - debt * rate", threshold=0.0, decides="Above zero buy.",
            inputs=[dict(name="debt", value=900, meaning="the loan", **{"from": "question"}), assumed("income", 20, 5, 60), assumed("rate", 0.5, 0.2, 0.7)])
VALUES = dict(unit="million", horizon="2027-12-24", inputs=[dict(name="price", value=900, meaning="the van", **{"from": "question"}), assumed("rate", 0.3, 0.2, 0.7),
                                                             assumed("growth", 0.4, 0.1, 0.9)],
              options=[dict(name="Wait", formula="price * (1 + growth)"), dict(name="act", formula="price * (1 + growth) - price * rate")],
              futures=[dict(name="money gets cheap", changes=[dict(input="rate", value=-0.1)]), dict(name="nothing known", changes=[dict(input="x", value=1)])])


class CaseTests(DeskCase):
    def opened(self, **replies):
        self.model = Recorder(**{"SHARPEN": dict(FakeModel().reply(engine.SHARPEN, "", 1), is_forecast=False), "CASE": GAIN, "VALUES": VALUES, **replies})
        eng = engine.Engine(self.model, path=str(self.db), state_dir=self.tmp.name)
        eng.open(VAN, "standard", 60)
        self.eng = eng
        return eng

    def row(self, need, claim, **more):
        self.eng.b("evidence", **dict(dict(run_id=self.eng.run_id, need_id=need["id"], claim=claim, url="https://a.example.org/x", origin="Bank", reliability="A",
                                           credibility="1", rung=1, opened=True, by="analyst-a", observed="2026-12-01"), **more))

    def test_the_case_model_sees_dates_verdicts_and_the_councils_own_estimates(self):
        eng = self.opened()
        need = self.need("prices")
        self.row(need, "Yearly inflation was 42 percent", observed="2025-12-01")
        self.row(need, "Computed here: net income of a van = 30 million (range 17 to 42). Formula: a", computed=True, origin="computed here")
        with mock.patch.object(eng, "digest", return_value="- prices [answered, low]: inflation is 91 percent now") as digest:
            eng.case_model()
        shown = self.model.shown(engine.CASE)[0]
        self.assertIn("(2025-12-01): Yearly inflation was 42 percent", shown)
        self.assertIn("inflation is 91 percent now", shown)
        self.assertIn("net income of a van = 30 million", shown)
        self.assertFalse(digest.call_args.kwargs["public"])

    def test_a_draft_sees_only_what_is_public(self):
        eng = self.opened()
        with mock.patch.object(eng, "digest", return_value="d") as digest:
            eng.case_model(draft=True)
        self.assertTrue(digest.call_args.kwargs["public"])

    def test_every_option_is_valued_on_the_assumptions_of_the_case_model_in_every_future(self):
        eng = self.opened()
        eng.option_checks()
        case = eng.case_model()
        text = eng.value_options(case)
        self.assertIn("Wait = 1,260 million", text)
        self.assertIn("Act = 810 million", text)                    # the case model's rate of 0.5, not the 0.3 of this step
        self.assertIn("money gets cheap: Act 1,350, Wait 1,260", text)
        self.assertNotIn("nothing known", text)
        self.assertEqual(eng.value_options(case), text)
        self.assertEqual(len(self.model.shown(engine.VALUES)), 1)

    def test_an_option_without_a_value_is_asked_for_once_more_and_then_named(self):
        eng = self.opened(VALUES=dict(VALUES, options=VALUES["options"][:1]))
        eng.option_checks()
        text = eng.value_options(eng.case_model())
        self.assertEqual(len(self.model.shown(engine.VALUES)), 2)
        self.assertIn("Act", self.model.shown(engine.VALUES)[1].split("first draft")[1][:300])
        self.assertIn("Act: no value could be computed", text)

    def test_a_forecast_values_no_options(self):
        eng = self.opened()
        eng.frame["is_forecast"] = True
        self.assertEqual(eng.value_options("case"), "")

    def test_a_long_answer_is_cut_by_the_editor_and_a_short_one_is_not(self):
        eng = self.opened()
        eng.edit_answer("word " * 2200)
        eng.edit_answer("word " * 1500)
        long, short = self.model.shown(engine.EDITS)
        self.assertIn("runs to 2200 words", long)
        self.assertNotIn("LENGTH:", short)

    def test_the_writer_is_told_how_to_show_values_and_that_no_meeting_was_held(self):
        eng = self.opened()
        eng.write_answer(None, None, None, "OPTIONS, VALUED by code\nOPTIONS, TESTED\n")
        shown = self.model.shown(engine.ANSWER)[0]
        self.assertIn(prompts.ANSWER_VALUED, shown)
        self.assertNotIn(prompts.ANSWER_VIEWS, shown)

    def sign(self, **more):
        return dict(sign="s", threshold="t", by="2027-01-10", then="buy it for 900 million", **more)

    def test_a_sign_that_does_not_turn_the_case_model_goes_back_to_the_chair(self):
        eng = self.opened()
        case = eng.case_model()
        weak, good = self.sign(at=[dict(input="income", value=30)]), self.sign(at=[dict(input="income", value=40)])
        decision = dict(FakeModel().reply(engine.committee.DECISION, "", 1), size="small")
        replies = iter([dict(decision, reverses=[weak, good]), dict(decision, reverses=[good, good])])
        self.model.replies["DECISION"] = lambda task, n: next(replies)
        room = dict(vote=dict(split=False, stops={}, median=None, stances={}), papers={}, objections={}, finals={})
        made = engine.committee.decide(eng, room, None, None, None, case)
        again = self.model.shown(engine.committee.DECISION)
        self.assertEqual(len(again), 2)
        self.assertIn("sign 1", again[1])
        self.assertIn("-90", again[1])                               # 12 * 30 - 900 * 0.5
        self.assertEqual([s["model_says"] for s in made["reverses"]], ["at these values the case model gives 30 million; the answer changes at 0"] * 2)

    def test_a_sign_the_model_still_contradicts_is_marked_for_the_writer(self):
        eng = self.opened()
        eng.case_model()
        weak = self.sign(at=[dict(input="income", value=30), dict(input="nonsense", value=1)])
        self.model.replies["DECISION"] = dict(FakeModel().reply(engine.committee.DECISION, "", 1), reverses=[weak])
        room = dict(vote=dict(split=False, stops={}, median=None, stances={}), papers={}, objections={}, finals={})
        made = engine.committee.decide(eng, room, None, None, None)
        self.assertIn("does not turn", made["reverses"][0]["model_says"])

    def test_a_sign_for_an_option_is_held_against_the_value_of_that_option(self):
        eng = self.opened()
        eng.option_checks()
        eng.value_options(eng.case_model())
        sign = self.sign(at=[dict(input="rate", value=0.4)], option="Act")
        self.assertEqual(engine.committee.contradicted(eng, dict(reverses=[sign]))[1][:60], "at these values Act comes to 900 million and Wait to 1,260 m")
        turned = self.sign(at=[dict(input="rate", value=-0.1)], option="Act")
        self.assertEqual(engine.committee.contradicted(eng, dict(reverses=[turned])), {})

    def calcs(self, *requests):
        return dict(calculations=[dict(dict(title="cost", unit="million", meaning="m"), **r) for r in requests])

    def test_a_calculation_sees_figures_other_needs_have_found(self):
        eng = self.opened()
        self.row(self.need("market price of vans"), "Used vans rose 22 percent in price this year")
        self.row(self.need("weather"), "It rained on 14 days")
        need = self.need("how much did used vans rise in price")
        eng.calculate(need, "analyst-a", [dict(claim="Loans cost 59 percent", rung=2, reliability="B", url="u", observed="2026-11-01")])
        shown = self.model.shown(engine.CALCS)[0]
        self.assertIn("Used vans rose 22 percent", shown)
        self.assertIn("(2026-11-01): Loans cost 59 percent", shown)
        self.assertNotIn("rained", shown)

    def test_a_refused_calculation_is_corrected_once(self):
        eng = self.opened()
        need = self.need("cost of a loan")
        rows = [dict(claim="The loan is 300 at 59 percent", rung=2, reliability="B", url="u")] * 2
        good = dict(formula="debt * rate", inputs=[dict(name="debt", value=300, **{"from": "row 1"}), dict(name="rate", value=0.59, **{"from": "row 1"})])
        bad = dict(good, formula="debt * rate * 1.7")
        replies = iter([self.calcs(bad), self.calcs(good)])
        self.model.replies["CALCS"] = lambda task, n: next(replies)
        made = eng.calculate(need, "analyst-a", rows)
        self.assertEqual(len(made), 1)
        self.assertIn("1.7", self.model.shown(engine.CALCS)[1])
        # The same result again, for another need: used there, stored once.
        self.model.replies["CALCS"] = self.calcs(good)
        self.assertEqual(len(eng.calculate(self.need("second"), "analyst-a", rows)), 1)
        db = board.connect()
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence WHERE computed=1").fetchone()[0], 1)
        self.assertIn("cost = 177 million", self.model.shown(engine.CALCS)[-1])


class DeskTests(DeskCase):
    def test_a_fact_of_the_owner_that_decides_is_in_the_closing_list_whatever_the_gate_called_it(self):
        eng = self.start()
        choice = [dict(label=str(n), leads_to=f"advice {n}") for n in (1, 2)]
        for text, source, name in (("What does the present van earn in a month?", "open", "income"), ("What will a litre of diesel cost?", "case_model", "fuel")):
            board.handle("point", dict(run_id=eng.run_id, kind="fact", text=text, needs=[], source=source, status="assumed", rung="not_owner", input=name, options=choice))
        request = dict(formula="12 * income - 9 * fuel", unit="million", decides="Above zero buy.", threshold=0.0,
                       inputs=[assumed("income", 20, 5, 60), assumed("fuel", 30, 5, 50)])
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(request=request, text="t", result=dict(
            swings=[dict(name="income", flips_at=22.5), dict(name="fuel", flips_at=26.7)], threshold=0.0, value=-30)))
        text = asking.close(eng)
        self.assertIn("present van earn", text)
        self.assertNotIn("diesel", text)

    def test_a_running_job_shows_each_card_once(self):
        runs = self.db.parent / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        card = dict(id=4, text="What does the present van earn?", options=[])
        write = lambda cards, **more: (runs / "job-cards1.engine.json").write_text(json.dumps(dict(dict(phase="round", step="Options", cards=cards), **more)))
        write([card])
        with mock.patch("time.sleep"):
            first, again = (board_mcp.engine_wait(dict(job_id="job-cards1", seconds=1)) for _ in range(2))
            write([card, dict(card, id=5)])
            more = board_mcp.engine_wait(dict(job_id="job-cards1", seconds=1))
        self.assertEqual((first["show_now"], again.get("show_now"), more["show_now"]), ([card], None, [dict(card, id=5)]))
        self.assertIn("go on waiting", first["next"])
        self.assertEqual(first["step"], "Options")

    def test_the_progress_moves_with_every_stored_analysis(self):
        eng = self.start()
        eng.model.calls = 41
        eng.b("analysis", run_id=eng.run_id, kind="red_team", title="Red team", body=dict(a=1))
        self.assertEqual((eng.progress["step"], eng.progress["model_calls"]), ("Red team", 41))


SECTION = staticmethod(desks.event_section)                    # the engine tests replace it


class DataTests(DeskCase):
    section = SECTION

    ROWS = [[f"{100 + i % 3}", "99", "103", f"{100 + i % 3 + (30 if i >= 300 else 0)}", "", "", (engine.datetime(2025, 9, 1) + engine.timedelta(days=i)).strftime("%Y/%m/%d"), ""]
            for i in range(800)]

    def test_the_gold_desk_covers_the_gram_and_six_months(self):
        self.assertIn("geram18", desks.RIAL)
        with mock.patch.object(desks, "_json", return_value=dict(data=self.ROWS)):
            self.assertIn("180 days ", desks.rial("geram18")["text"])

    def test_a_figure_that_is_years_old_is_named_as_missing(self):
        old = desks._section("Lending rate", "https://x.example.org", "2016-12-31", ["18"])
        new = desks._section("Inflation", "https://x.example.org", "2025-12-31", ["40"])
        service = ("text", "[A-Z]{3}", ".*", lambda subject, *_: dict(OLD=old, NEW=new)[subject])
        with mock.patch.dict(desks_scout.SERVICES, {"s": service}):
            found = desks_scout.run([dict(service="s", subject="OLD"), dict(service="s", subject="NEW")], engine.datetime(2026, 12, 24).date())
        self.assertEqual([s["topic"] for s in found["sections"]], ["Inflation"])
        self.assertIn("2016", found["missing"][0])

    def test_an_iranian_money_question_gets_the_dollar_on_the_days_of_the_events(self):
        frame = dict(field="iran_economy")
        with mock.patch.object(desks, "_json", return_value=dict(data=self.ROWS)), mock.patch.object(desks.market_desk, "fund_history", side_effect=ValueError):
            text = self.section([dict(date="2026-06-28", event="a strike")], frame, "gold or a van", engine.datetime(2027, 1, 1).date())["text"]
        self.assertRegex(text, r"a strike: Free-market US dollar in Iran, rials \+2\d")
        self.assertNotIn("volume", text)
        eng = self.start(field="iran_economy")
        with mock.patch.object(eng.model, "ask", return_value=dict(events=[])) as asked:
            eng.event_study()
        asked.assert_called_once()

    def test_an_iranian_address_is_filled_with_persian_words(self):
        eng = self.start(terms_en=["used van"], terms_fa=["ون دست دوم"])
        self.assertEqual(engine.unquote(eng._fill("https://divar.ir/s/iran?q={q}", dict(title="t"))), "https://divar.ir/s/iran?q=ون دست دوم")
        self.assertEqual(engine.unquote(eng._fill("https://x.example.org/?q={q}", dict(title="t"))), "https://x.example.org/?q=used van")
        self.assertTrue(any("divar.ir" in s["url"] for s in web_mcp.sources(dict(field="iran_economy"))["sources"]))


if __name__ == "__main__":
    unittest.main()
