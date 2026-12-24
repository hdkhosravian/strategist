"""Regressions for docs/superpowers/specs/2026-12-24-run-review-findings.md. No model is called and nothing is fetched."""
import re
import unittest
from unittest import mock

from council import asking, board, engine, web_mcp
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


if __name__ == "__main__":
    unittest.main()
