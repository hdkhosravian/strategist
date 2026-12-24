"""The sharper steps of docs/superpowers/plans/2026-12-24-council-thinking.md. No model is called."""
import json
import os
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from council import asking, board, board_mcp, calc, engine, prompts, web_mcp
from council.engine import committee
from test_asking import DeskCase
from test_engine import EngineCase, FakeModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "eval"))
import replay_close  # noqa: E402

QUESTION = "Will there be a war between Iran and the US?"


class Recorder(FakeModel):
    """A fake model that keeps what each step was shown, and answers some schemas as the test says."""

    def __init__(self, **replies):
        super().__init__()
        self.seen, self.replies = [], replies

    def ask(self, tier, task, schema, context=""):
        self.seen.append((schema, task, context))
        return super().ask(tier, task, schema, context)

    def reply(self, schema, task, n):
        for name, value in self.replies.items():
            if schema is getattr(engine, name, None) or schema is getattr(engine.committee, name, None):
                if isinstance(value, Exception):
                    raise value
                return value(task, n) if callable(value) else value
        return super().reply(schema, task, n)

    def shown(self, schema):
        return [task + "\n" + context for asked, task, context in self.seen if asked is schema]


class BenchTests(EngineCase):
    def setUp(self):
        super().setUp()
        self.first = engine.Engine(FakeModel(), job_id="job-first")
        self.first.run(QUESTION, tier="quick", minutes=20)
        self.out = Path(self.tmp.name).resolve().parent / (Path(self.tmp.name).name + "-replay")
        self.addCleanup(lambda: replay_close.shutil.rmtree(self.out, ignore_errors=True))

    def rows(self):
        db = board.connect()
        try:
            return [tuple(r) for table in ("analyses", "runs", "needs") for r in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]
        finally:
            db.close()

    def test_the_bench_writes_only_to_its_copy(self):
        before, address = self.rows(), os.environ["COUNCIL_BOARD_DB"]
        answer = replay_close.replay(self.first.run_id, self.out, live=True, model=FakeModel())
        self.assertEqual((self.rows(), os.environ["COUNCIL_BOARD_DB"]), (before, address))
        self.assertTrue((self.out / "board" / "board.sqlite3").exists())
        self.assertTrue(answer.is_relative_to(self.out) and answer.read_text(encoding="utf-8"))

    def test_without_live_nothing_is_asked(self):
        model = FakeModel()
        self.assertIsNone(replay_close.replay(self.first.run_id, self.out, model=model))
        self.assertEqual((model.calls, self.out.exists()), (0, False))

    def test_the_copy_is_closed_to_other_users(self):
        replay_close.replay(self.first.run_id, self.out, live=True, model=FakeModel())
        self.assertEqual(self.out.stat().st_mode & 0o077, 0)
        shared = self.out / "shared"
        shared.mkdir()
        shared.chmod(0o755)
        with self.assertRaises(ValueError):
            replay_close.replay(self.first.run_id, shared, live=True, model=FakeModel())
        self.assertEqual(list(shared.iterdir()), [])

    def test_a_dropped_integration_is_made_again(self):
        for drop, asked in ((("decision",), 0), (("decision", "integrator"), 1)):
            model = Recorder()
            replay_close.replay(self.first.run_id, self.out / str(asked), drop, True, model)
            self.assertEqual(len(model.shown(engine.INTEGRATE)), asked)

    def test_an_out_folder_beside_the_real_board_is_refused(self):
        for out in (self.db.parent, self.db.parent / "copy", Path(self.tmp.name), Path(self.tmp.name).parent):
            with self.assertRaises(ValueError):
                replay_close.replay(self.first.run_id, out, live=True, model=FakeModel())


class SignTests(DeskCase):
    ROOM = dict(seats=[], papers={}, objections={}, finals={}, vote=dict(split=False, stops={}))

    def decide(self, *signs, register=()):
        """The decision that is kept when the chair answers with these lists of signs, one after the other."""
        eng, left = self.start(), list(signs)
        plain = FakeModel().reply(committee.DECISION, "", 1)
        eng.model = Recorder(DECISION=lambda task, n: dict(plain, reverses=left.pop(0)))
        made = committee.decide(eng, self.ROOM, None, None, None, register=register)
        return made, eng.model.shown(committee.DECISION)

    def test_a_sign_that_only_says_look_again_has_no_act(self):
        signs = [dict(sign="s", threshold="t", by="2027-01-07", then=then) for then in
                 ("sell half on that day", "take a fresh look", "Review the plan", "بررسی دوباره", "none", "")] + [dict(sign="s", threshold="t", by="d")]
        self.assertEqual(committee.toothless(dict(reverses=signs)), [2, 3, 4, 5, 6, 7])

    def test_the_chair_is_asked_once_more_for_a_sign_without_an_act(self):
        bare = dict(sign="price at 90", threshold="t", by="2027-01-07")
        made, asked = self.decide([bare], [dict(bare, then="sell half")])
        self.assertEqual((made["reverses"][0]["then"], len(asked)), ("sell half", 2))
        self.assertIn("no act follows: sign 1 of", asked[1])
        instruction, material = asked[1].split("Question: ", 1)
        self.assertNotIn("price at 90", instruction)               # untrusted words stay with the material
        self.assertIn("price at 90", material)

    def test_a_second_draft_that_loses_an_act_is_dropped(self):
        good = dict(sign="s", threshold="t", by="2027-01-07", then="sell half")
        point = dict(id=12, kind="world", text="the offer holds", answer=None, flips_at=None, unit=None, status="assumed", rung="same_advice")
        with mock.patch.object(asking, "register_text", return_value=""):
            made, asked = self.decide([good], [dict(good, covers=[12], then="")], register=[point])
        self.assertEqual((made["reverses"], made["unsigned"], len(asked)), ([good], [12], 2))

    def test_a_second_draft_that_loses_good_signs_is_dropped(self):
        sign = lambda n, then: dict(sign=f"s{n}", threshold="t", by="2027-01-07", then=then)
        first = [sign(1, ""), *(sign(n, "sell half") for n in range(2, 6))]
        self.assertEqual(self.decide(first, [sign(1, "sell half")])[0]["reverses"], first)
        self.assertEqual(self.decide(first, first[1:])[0]["reverses"], first[1:])

    def test_an_act_is_told_from_another_look(self):
        acts = ["Check out of the lease by paying 90 million", "Look for a buyer and sell 40 units", "بررسی قرارداد و فسخ آن با پرداخت ۹۰ میلیون", "Watchmaker is paid"]
        looks = ["Revisit the decision", "Re-evaluate the plan", "تجدید نظر", "check again in 3 days", "Review on 2027-01-07", "بررسی دوباره بعد از ۲ هفته"]
        self.assertEqual(committee.toothless(dict(reverses=[dict(then=then) for then in acts + looks])), [5, 6, 7, 8, 9, 10])


class ReaderTests(DeskCase):
    READ = dict(purpose="keep the shop", first_act="write to the landlord", by="2027-01-05", stop_sign="no reply", stop_act="give notice", surprise="none")

    def written(self, reply=None, **frame):
        eng = self.start(**dict(dict(is_forecast=False), **frame))
        eng.b("analysis", run_id=eng.run_id, kind="integrator", title="Integration and deception check", body=dict(agreement="HIDDEN RESEARCH"))
        eng.model = Recorder(READER=reply or self.READ)
        text = eng.write_answer(None, dict(agreement="HIDDEN RESEARCH"), None, 'DECISION: {"decision": "HIDDEN DECISION"}\n')
        return eng, text

    def test_the_reader_sees_the_answer_and_nothing_of_the_research(self):
        eng, _ = self.written()
        shown = eng.model.shown(engine.READER)
        self.assertEqual(len(shown), 1)
        self.assertIn("Stay or leave?", shown[0])
        self.assertIn("Answer: 30%", shown[0])
        self.assertNotIn("HIDDEN", shown[0])

    def test_what_the_reader_could_not_find_reaches_the_editor(self):
        eng, _ = self.written(dict(self.READ, by="Not stated."))
        editor = eng.model.shown(engine.EDITS)[0]
        self.assertIn("A reader who saw only the answer could not find: the date of the first act.", editor)
        self.assertIn("- the first act: write to the landlord", editor)

    def test_a_passage_that_is_not_in_the_answer_counts_as_absent(self):
        eng = self.start(is_forecast=True)
        eng.model = Recorder(READER=dict(self.READ, covers=[dict(item=1, passage="notice is **three months**"), dict(item=2, passage="the deposit comes back"),
                                                            dict(item=9, passage="notice is three months")]))
        read = eng.cold_read("The notice is three months from today.", ["the notice period", "the deposit"])
        self.assertIn("the deposit", read)
        self.assertNotIn("the notice period", read)
        self.assertNotIn("the first act", read)                       # a pure forecast has no act to look for
        eng.model = Recorder()
        self.assertEqual((eng.cold_read("30%"), eng.model.calls), ("", 0))

    def test_the_answer_is_edited_when_the_reader_fails(self):
        eng, text = self.written(engine.EngineError("down"))
        self.assertEqual(len(eng.model.shown(engine.EDITS)), 1)
        self.assertIn("The answer is 30%", text)

    def test_only_advice_gets_the_order_of_an_act(self):
        for forecast in (False, True):
            eng, _ = self.written(is_forecast=forecast)
            self.assertEqual("one first act with verb, amount and date" in eng.model.shown(engine.ANSWER)[0], not forecast)

    def test_a_sloppy_reply_of_the_reader_is_still_used(self):
        sloppy = dict(self.READ, by=None, stop_sign="ذکر نشده است.", stop_act="Not stated in the text", surprise=None,
                      covers=[dict(item="1", passage="notice is three months"), dict(item=2, passage=None), "x"])
        self.assertEqual(engine.check(engine.READER, sloppy), [])
        eng = self.start(is_forecast=False)
        eng.model = Recorder(READER=sloppy)
        read = eng.cold_read("The notice is three months from today.", ["the notice period", "the deposit"])
        self.assertIn("could not find: the date of the first act; the sign to stop or turn back; what to do when that sign appears; the deposit.", read)
        self.assertNotIn("نشده", read)


class BeforehandTests(DeskCase):
    PLAIN = dict(usual_answer="SEALED-1", usual_points=["SEALED-2"], signs=[dict(sign=f"sign {n}", question=f"Is trace {n} public?") for n in range(5)],
                 must_cover=["the notice period"], also_matters=["sleep", "the staff"])

    def expect(self, eng, **changes):
        eng.model = Recorder(BEFOREHAND=dict(self.PLAIN, **changes))
        return eng.beforehand()

    def test_the_expectation_reads_the_question_only(self):
        eng = self.start(context="I want to keep the shop.")
        self.assertEqual(self.expect(eng), self.PLAIN)
        shown = eng.model.shown(engine.BEFOREHAND)[0]
        self.assertIn("Stay or leave?", shown)
        self.assertNotIn("keep the shop", shown)
        eng.tier, eng.model = "quick", Recorder()
        with mock.patch.object(eng, "expected", return_value={}):
            self.assertEqual((eng.beforehand(), eng.model.calls), ({}, 0))

    def test_the_usual_answer_stays_sealed(self):
        model = Recorder(BEFOREHAND=self.PLAIN)
        eng = engine.Engine(model, path=str(self.db), state_dir=self.tmp.name)
        answer = eng.run("The rent is 45 million a month. Stay or leave?", "standard", 60)
        self.assertEqual(eng.expected()["usual_answer"], "SEALED-1")
        told = [schema for schema, task, context in model.seen if "SEALED" in task + context]
        self.assertEqual([schema for schema in told if schema is not engine.INSIGHT], [])
        self.assertNotIn("SEALED", answer)

    def test_expected_signs_become_proposals_for_the_same_places(self):
        eng = self.start()
        self.expect(eng)
        checks = eng.sign_checks()
        self.assertEqual([(operator, need["lens"], need["title"]) for operator, need in checks], [("footprints", "Expected signs", f"sign {n}") for n in range(3)])
        room = eng._room("expansion")
        eng.expand(["actors", "footprints"])
        self.assertIn("P7 | Expected signs | sign 0 | Is trace 0 public?", eng.model.shown(engine.SELECT)[0])
        self.assertLessEqual(eng._count(), room)

    def test_objectives_are_marked_as_not_stated(self):
        eng = self.start(intent=dict(objective="keep the shop"))
        self.expect(eng)
        self.assertIn("Often matters to people in this position, not stated by the owner: sleep; the staff", eng.intent_text())
        eng.frame.pop("intent")
        self.assertEqual(eng.intent_text(), "")

    def test_a_resumed_run_does_not_ask_twice(self):
        eng = self.start()
        self.expect(eng)
        again = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        again.run(None, run_id=eng.run_id, minutes=30)
        self.assertEqual(again.model.shown(engine.BEFOREHAND), [])
        self.assertEqual(again.expected(), self.PLAIN)


class InsightTests(DeskCase):
    GOOD = dict(known=False, carrier="clause 7 of the lease", changes="the date of leaving", swap_true=False)

    def gate(self, rows, count=5, expected=True):
        eng = self.start(is_forecast=False)
        if expected:
            eng.b("analysis", run_id=eng.run_id, kind="beforehand", title="Beforehand", body=BeforehandTests.PLAIN)
        eng.model = Recorder(INSIGHT=dict(findings=[dict(row, n=row.get("n", n)) for n, row in enumerate(rows, 1)]))
        self.given = dict(agreement="a", non_obvious=[dict(finding=f"f{n}", so_what="s") for n in range(1, count + 1)])
        return eng.insight_gate(self.given)

    def test_a_finding_is_new_only_when_all_four_hold(self):
        good = self.GOOD
        rows = [good, dict(good, known=True), dict(good, carrier="none"), dict(good, changes="None."), dict(good, swap_true=True)]
        done = self.gate(rows)
        self.assertEqual([(f["finding"], f["new"]) for f in done["non_obvious"]],
                         [("f1", True), ("f2", False), ("f3", False), ("f4", False), ("f5", False)])
        self.assertFalse(done["usual_view_stands"])
        self.assertIn("SEALED-2", self.eng.model.shown(engine.INSIGHT)[0])

    def test_a_new_finding_comes_first(self):
        done = self.gate([dict(self.GOOD, known=True), self.GOOD], 2)
        self.assertEqual([f["finding"] for f in done["non_obvious"]], ["f2", "f1"])

    def test_no_new_finding_is_a_valid_result(self):
        done = self.gate([dict(self.GOOD, known=True)] * 5)
        self.assertEqual(([f["finding"] for f in done["non_obvious"]], done["usual_view_stands"]), (["f1", "f2", "f3", "f4", "f5"], True))
        self.eng.write_answer(None, done, None)
        self.assertIn("say that the usual view holds here", self.eng.model.shown(engine.ANSWER)[0])

    def test_a_judgement_of_an_unknown_finding_changes_nothing(self):
        done = self.gate([dict(self.GOOD, n=0), dict(self.GOOD, n=9), dict(self.GOOD, n=1), dict(self.GOOD, n=1, known=True)])
        self.assertEqual([f.get("new") for f in done["non_obvious"]], [True, None, None, None, None])
        self.assertFalse(done["usual_view_stands"])

    def test_an_older_run_is_revised_without_the_gate(self):
        self.assertIs(self.gate([self.GOOD], expected=False), self.given)
        self.assertEqual(self.eng.model.calls, 0)
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        eng.run(QUESTION, "quick", 20)
        again = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        self.assertIsNotNone(again.revise(eng.run_id))
        self.assertEqual((again.model.shown(engine.INSIGHT), again.model.shown(engine.BEFOREHAND)), ([], []))
        self.assertNotIn("marked new", again.model.shown(engine.ANSWER)[0])

    def test_a_revision_reads_the_judged_findings_back(self):
        eng = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        eng.run(QUESTION, "standard", 60)
        self.assertEqual(len(eng.model.shown(engine.INSIGHT)), 1)
        again = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        again.revise(eng.run_id)
        self.assertEqual(again.model.shown(engine.INSIGHT), [])
        self.assertIn('"new": true', again.model.shown(engine.ANSWER)[0])

    def test_the_required_items_reach_the_reader(self):
        self.gate([self.GOOD])
        self.eng.write_answer(None, None, None)
        self.assertIn("1. the notice period", self.eng.model.shown(engine.READER)[0])

    def test_one_empty_field_does_not_cost_the_gate(self):
        done = self.gate([dict(self.GOOD, carrier=None), self.GOOD], 2)
        self.assertEqual(engine.check(engine.INSIGHT, dict(findings=[dict(self.GOOD, n=1, carrier=None)])), [])
        self.assertEqual([(f["finding"], f["new"]) for f in done["non_obvious"]], [("f2", True), ("f1", False)])

    def test_an_outdated_judgement_does_not_outlive_a_new_integration(self):
        self.gate([self.GOOD], 1)
        self.eng.model = Recorder(INSIGHT=engine.EngineError("no reply"))
        newer = dict(agreement="b", non_obvious=[dict(finding="newer", so_what="s")])
        self.assertEqual(self.eng.judged(newer), newer)
        self.assertEqual(self.eng.bodies("integrator")["Insight gate"], newer)


class KindTests(DeskCase):
    def opened(self, **given):
        """A run whose first step answered with these fields."""
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), is_forecast=False, intent=dict(objective="keep the shop"), **given)
        self.eng = engine.Engine(Recorder(SHARPEN=reply), path=str(self.db), state_dir=self.tmp.name)
        self.eng.open("The rent is 45 million a month. Stay or leave?", "standard", 60)
        return self.eng

    def test_an_unknown_kind_adds_nothing(self):
        self.assertEqual(self.opened(kinds=["weather", "Diagnosis ", "timing", "how_to"]).frame["kinds"], ["diagnosis", "timing"])
        self.assertEqual(self.opened(kinds="How-to").frame["kinds"], ["how_to"])
        for kinds in ("diagnosis, timing", "diagnosis/timing", "diagnosis and timing", [{"kind": "diagnosis"}, {"kind": "timing"}]):
            self.assertEqual(engine._kinds(kinds), ["diagnosis", "timing"])
        for kinds in (["علت"], ["values"], None, 7, [None, {}]):
            with self.subTest(kinds=kinds):
                eng = self.opened(kinds=kinds)
                before = eng.model.calls
                self.assertEqual((eng.kind_checks(), eng.model.calls), ([], before))

    def test_a_kind_never_removes_a_step(self):
        asked = []
        for kinds in ([], ["fact_check"]):
            eng = self.opened(kinds=kinds)
            eng.expand(["actors", "time"])
            tasks = [task for schema, task, _ in eng.model.seen if schema is engine.NEEDS]
            asked.append({task.split("'")[1] for task in tasks})
        self.assertEqual(asked, [{"actors", "time"}, {"actors", "time", "fact_check"}])

    def test_a_kind_adds_proposals_and_no_places(self):
        counts = []
        for kinds in ([], ["diagnosis"]):
            eng = self.opened(kinds=kinds)
            eng.expand(["actors", "time"])
            listing = eng.model.shown(engine.SELECT)[0]
            self.assertEqual("| Kind of question | diagnosis need 0 |" in listing, bool(kinds))
            counts.append(re.search(r"at most (\d+) needs", listing)[1])
        self.assertEqual(counts[0], counts[1])

    def test_the_need_behind_the_question_stays_out_of_searches(self):
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), is_forecast=False, intent=dict(objective="keep the shop"), asked_need="SECRET NEED", kinds=["timing"])
        eng = engine.Engine(Recorder(SHARPEN=reply), path=str(self.db), state_dir=self.tmp.name)
        eng.run("The rent is 45 million a month. Stay or leave?", "standard", 60)
        self.assertIn("SECRET NEED", eng.intent_text())
        shown = {name: eng.model.shown(getattr(engine, name)) for name in ("NEEDS", "SELECT", "PLAN", "OPTIONS", "REDTEAM", "BEFOREHAND", "CHECKS", "SCOUT")}
        self.assertTrue(all(shown[name] for name in ("NEEDS", "SELECT", "PLAN", "OPTIONS", "REDTEAM", "BEFOREHAND")))
        for name, texts in shown.items():
            self.assertNotIn("SECRET NEED", "".join(texts), name)
        self.assertIn("SECRET NEED", eng.model.shown(engine.ANSWER)[0])


class ActorTests(unittest.TestCase):
    def test_an_actor_is_rebuilt_from_its_record(self):
        self.assertNotIn("first person", prompts.ACTOR)
        self.assertNotIn("Take the place", prompts.ACTOR)
        self.assertIn('begins with "guess:"', prompts.ACTOR)
        for key in engine.DESK:
            self.assertIn(f"- {key}:", prompts.ACTOR)


class OriginTests(DeskCase):
    def test_one_origin_in_several_spellings_counts_once(self):
        names = ("Reuters", "reuters ", "The Reuters", "Reuters (via MSN)", "World Bank")
        self.assertEqual(len({engine._origin_key(dict(origin=n, url="https://a.org/x")) for n in names}), 2)
        self.assertEqual(engine._origin_key(dict(origin="", url="https://www.a.org/x")), engine._origin_key(dict(origin=None, url="https://a.org/y")))
        self.assertEqual(engine._origin_key(dict(origin="a.org", url="")), engine._origin_key(dict(origin=None, url="https://a.org/y")))
        self.assertNotEqual(engine._origin_key(dict(origin="بانک مرکزی")), engine._origin_key(dict(origin="مرکز آمار")))
        self.assertEqual(engine._origin_key(dict(origin=None, url=None)), "")

    def test_the_board_shows_rows_and_origins(self):
        eng = self.start()
        needs = [self.need("rent of the street"), self.need(f"{engine.OWNER} 1")]
        for need in needs:
            for n, origin in enumerate(("Reuters", "reuters (via MSN)", "World Bank")):
                eng.b("evidence", run_id=eng.run_id, need_id=need["id"], claim=f"Rent is {n}", url=f"https://a{n}.example.org/x", origin=origin,
                      reliability="B", credibility="2", rung=2, opened=True, by="analyst-a")
        self.assertEqual(eng.board_text().count("3 rows from 2 origins"), 2)
        self.assertEqual(eng.board_text(public=True).count("3 rows from 2 origins"), 1)       # the owner's file is still left out


ROWS = [dict(claim="The rent is 45 million a month", url="https://data.example.org/report")]
REQUEST = dict(possible=True, outcome="gain of leaving", unit="million", formula="offer - rent * months", threshold=0.0, decides="Above zero leaving pays.", inputs=[
    dict(name="offer", value=300.0, low=0.0, high=600.0, meaning="what the landlord pays", **{"from": "assumption"}),
    dict(name="rent", value=45.0, meaning="rent of the shop for a month", **{"from": "row 1"}),
    dict(name="months", value=6.0, low=3.0, high=9.0, meaning="months until the new shop earns", **{"from": "assumption"})])


def changed(**inputs):
    return dict(REQUEST, inputs=[dict(i, **inputs.get(i["name"], {})) for i in REQUEST["inputs"]])


class PairTests(DeskCase):
    def test_the_second_assumption_moves_the_turning_point_of_the_first(self):
        pair = calc.study(REQUEST, ROWS, "")["pair"]
        self.assertEqual((pair["first"], pair["second"], pair["second_at"], pair["already"]), ("offer", "months", 9.0, True))
        self.assertAlmostEqual(pair["flips_at"], 405.0, places=3)

    def test_a_second_assumption_that_does_not_turn_it_alone_is_shown_with_the_first(self):
        pair = calc.study(changed(offer=dict(value=500.0)), ROWS, "")["pair"]
        self.assertEqual((pair["already"], round(pair["flips_at"])), (False, 405))

    def test_a_sourced_figure_close_to_the_turn_is_named(self):
        found = calc.fragile(REQUEST, ROWS, "")
        self.assertEqual([f["name"] for f in found], ["rent"])
        self.assertAlmostEqual(found[0]["flips_at"], 50.0, places=3)
        self.assertAlmostEqual(found[0]["change"], 1 / 9, places=3)

    def test_no_threshold_or_one_assumption_gives_no_pair(self):
        bare = {k: v for k, v in REQUEST.items() if k != "threshold"}
        self.assertIsNone(calc.study(bare, ROWS, "")["pair"])
        self.assertEqual(calc.fragile(bare, ROWS, ""), [])
        single = changed(months={"from": "row 1"})
        rows = [dict(claim="45 million for 6 months")]
        self.assertIsNone(calc.study(single, rows, "")["pair"])
        self.assertEqual(calc.fragile(changed(offer=dict(value=270.0)), ROWS, ""), [])                      # the result stands on the threshold
        self.assertEqual(calc.fragile(changed(rent=dict(value=0.0)), [dict(claim="0 rent")], ""), [])       # nothing to change by a half

    def test_a_formula_that_breaks_between_the_ends_costs_only_the_line(self):
        with mock.patch.object(calc, "_pair", side_effect=ValueError("no value there")):
            self.assertEqual((calc.study(REQUEST, ROWS, "")["pair"], calc.study(REQUEST, ROWS, "")["value"]), (None, 30.0))

    def model(self, request):
        eng = self.start(is_forecast=False)
        need = self.need()
        eng.b("evidence", run_id=eng.run_id, need_id=need["id"], claim=ROWS[0]["claim"], url=ROWS[0]["url"], origin="Exchange",
              reliability="A", credibility="1", rung=1, opened=True, by="analyst-a")
        eng.model = Recorder(CASE=request)
        return eng, eng.case_model()

    def test_the_case_model_says_it_in_one_line(self):
        _, text = self.model(REQUEST)
        self.assertIn("- When months is at 9 as well, the answer already changes; offer would have to pass 405 to turn it back.", text)
        _, text = self.model(changed(offer=dict(value=500.0)))
        self.assertIn("- When months is at 9 as well, the answer changes when offer passes 405.", text)


class SecondReadingTests(DeskCase):
    URL = ROWS[0]["url"]
    OTHER = dict(found=True, value=54, unit="million", whom="shops of the street", period="2026", quote="The rent of the shop is 54 million a month")

    def case(self, reading, page="The rent of the shop is 54 million a month in 2026.", request=REQUEST, claim=ROWS[0]["claim"], url=URL):
        """A run whose case model rests on one sourced figure; its page was already read and its need is closed."""
        self.eng = eng = self.start(is_forecast=False)
        need = self.need()
        with mock.patch.object(web_mcp, "fetch", return_value=(self.URL, 200, "<p>first visit, long enough to count as a page.</p>" * 20)):
            eng.fetch(need, self.URL, 3)
        eng.b("evidence", run_id=eng.run_id, need_id=need["id"], claim=claim, url=url, origin="Exchange",
              reliability="A", credibility="1", rung=1, opened=True, by="analyst-a")
        db = board.connect(str(self.db))
        db.execute("UPDATE needs SET status='answered'")
        db.commit()
        db.close()
        eng.model = Recorder(CASE=request, REREAD=reading)
        eng.case_model()
        body = f"<p>{page}</p>" + "<p>Other words that make this a page of a normal length.</p>" * 20
        with mock.patch.object(web_mcp, "fetch", return_value=(self.URL, 200, body)) as self.visits:
            return eng.second_reading()

    def test_the_second_reader_is_not_shown_the_first_value(self):
        self.case(self.OTHER, request=changed(rent=dict(meaning="rent of 45 million for a month in 2026")))
        shown = self.eng.model.shown(engine.REREAD)[0]
        self.assertIn("What is sought: rent of … million for a month in 2026", shown)
        self.assertIn("54 million", shown)
        self.assertNotIn("45", shown)
        self.assertNotIn(ROWS[0]["claim"], shown)

    def test_a_different_figure_is_shown_and_not_applied(self):
        text = self.case(self.OTHER)
        self.assertIn("rent stands at 45 in the case model", text)
        self.assertIn(f"read as 54 million for shops of the street, 2026 ({self.URL})", text)
        self.assertEqual(self.eng.bodies("case_model")["Case model"]["request"]["inputs"][1]["value"], 45.0)
        self.assertEqual(self.eng.second_reading(), text)                         # a resumed run reads it back
        self.assertEqual(len(self.eng.model.shown(engine.REREAD)), 1)

    def test_the_same_figure_in_another_unit_is_no_conflict(self):
        plain = dict(self.OTHER, value=45000000, quote="The rent of the shop is 45,000,000 a month")
        self.assertEqual(self.case(plain, page=plain["quote"]), "")
        self.assertEqual(len(self.eng.bodies("second_reading")["Second reading"]["readings"]), 1)
        share = changed(rent=dict(value=0.12), offer=dict(value=1.0, low=0.0, high=2.0))
        percent = dict(self.OTHER, value=12, unit="%", quote="The rent is 12% of the sales")
        self.assertEqual(self.case(percent, page=percent["quote"], request=share, claim="Rent takes 0.12 of sales"), "")
        self.assertEqual(len(self.eng.bodies("second_reading")["Second reading"]["readings"]), 1)

    def compare(self, first, claim, value, unit, quote, meaning="the figure"):
        """Whether the two readings count as one figure, and what the second reader was shown."""
        eng = self.start(is_forecast=False)
        eng.model = Recorder(REREAD=dict(found=True, value=value, unit=unit, whom=None, period=None, quote=quote))
        with mock.patch.object(eng, "_page", return_value=dict(outcome="success", text=f"Page: {quote}.")):
            read = eng._reread(dict(name="x", url=self.URL, first=first, claim=claim, meaning=meaning))
        return read and read["same"], eng.model.shown(engine.REREAD)[0].split("PAGE (")[0]

    def test_units_and_rounding_are_told_from_a_real_difference(self):
        for same, *given in ((True, 4.2e9, "worth 4.2 billion", 4.2, "billion dollars", "it is worth $4.2bn today"),
                             (True, 4.2e6, "worth 4.2 million", 4.2, "million dollars", "it is worth $4.2m today"),
                             (True, 4.2e6, "worth 4,200,000", 4200, "thousand dollars", "(in thousands) total 4,200"),
                             (True, 12, "a share of 12 percent", 0.12, "share", "a share of 0.12 of sales"),
                             (True, 4.2, "about 4.2 million", 4.23, "million", "it came to 4.23 million"),
                             (True, 45, "45 metres long", 45, "m", "the hall is 45 m long"),
                             (True, 45, "۴۵ هزار میلیارد", 45, "هزار میلیارد", "بودجه ۴۵ هزار میلیارد تومان است"),
                             (False, 45, "45 million", 54, "million", "rose from 45 million to 54 million"),
                             (False, 45, "45 million", 45, "billion", "the total is 45 billion a year"),
                             (None, 45, "45 million", 77, "million", "the total is 45 million a year")):
            with self.subTest(given=given):
                self.assertIs(self.compare(*given)[0], same)

    def test_the_first_figure_is_hidden_at_every_scale(self):
        for first, meaning, shown in ((1950, "monthly rent of 1,950 euro in 2026", "rent of … euro in 2026"), (4.2, "cost of 4,200,000 toman", "cost of … toman"),
                                      (0.06, "rate of a 30-year loan, 6%", "a 30-year loan, …%")):
            self.assertIn(shown, self.compare(first, "c", 1, "x", "the page says 1 thing", meaning)[1])

    def test_an_unproved_reading_is_ignored(self):
        for reading in (dict(self.OTHER, quote="The rent of the shop is 54 billion a month"), dict(self.OTHER, found=False), dict(self.OTHER, value="none"),
                        dict(self.OTHER, value=77), engine.EngineError("no reply")):
            with self.subTest(reading=reading):
                self.assertEqual(self.case(reading), "")
        self.case(self.OTHER)
        with mock.patch.object(web_mcp, "fetch", side_effect=web_mcp.FetchFailure("HTTP 503", "transient")):
            self.assertIsNone(self.eng._reread(dict(url=self.URL, name="rent", first=45.0, claim="c", meaning="rent")))

    def test_an_owner_file_and_a_revision_are_not_reread(self):
        self.assertEqual(self.case(self.OTHER, url="owner://file-1"), "")
        self.assertEqual((self.eng.model.shown(engine.REREAD), self.visits.call_count), ([], 0))
        with mock.patch.object(engine.Engine, "_reread", side_effect=AssertionError("read again")):
            eng = self.start(is_forecast=False)
            eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(
                request=REQUEST, text="t", sources=dict(rent=dict(need="n", url=self.URL, claim="c")), fragile=[dict(name="rent", value=45.0)]))
            eng.progress["revision"] = True
            self.assertEqual(eng.second_reading(), "")

    def test_a_revision_keeps_a_difference_only_while_the_figure_stands(self):
        text = self.case(self.OTHER)
        self.eng.progress["revision"] = True
        self.assertEqual(self.eng.second_reading(), text)
        stored = self.eng.bodies("case_model")["Case model"]
        self.eng.b("analysis", run_id=self.eng.run_id, kind="case_model", title="Case model", body=dict(stored, request=changed(rent=dict(value=54.0))))
        self.assertEqual(self.eng.second_reading(), "")


class FrozenTests(DeskCase):
    def frozen(self, run_id):
        db = board.connect(str(self.db))
        try:
            return [json.loads(r[0]) for r in db.execute("SELECT body FROM analyses WHERE run=? AND kind='frozen' ORDER BY id", (run_id,))]
        finally:
            db.close()

    def test_the_advice_is_frozen_without_a_model_call(self):
        eng = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        eng.run(QUESTION, "standard", 60)
        first = self.frozen(eng.run_id)
        self.assertEqual(len(first), 1)
        decision = eng.bodies("decision")["Decision of the meeting"]
        self.assertTrue(first[0]["signs"])
        self.assertEqual((first[0]["signs"], first[0]["decision"], first[0]["size"]), (decision["reverses"], decision["decision"], decision["size"]))
        self.assertRegex(first[0]["code"], "^[0-9a-f]{12}$")
        before = eng.model.calls
        eng.freeze(None, None, None)                    # a run without a meeting and without a forecast
        self.assertEqual((eng.model.calls, self.frozen(eng.run_id)[1]["signs"]), (before, []))
        again = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        again.revise(eng.run_id)
        self.assertEqual((len(self.frozen(eng.run_id)), self.frozen(eng.run_id)[0]), (3, first[0]))

    def test_only_signs_with_a_past_date_are_due(self):
        day = lambda n: (date.today() + timedelta(days=n)).isoformat()
        sign = lambda name, by: dict(sign=name, threshold="t", by=by, then="sell half")
        eng = self.start()
        eng.freeze(dict(reverses=[sign("replaced", day(-1))]), None, None)
        eng.freeze(dict(reverses=[sign("yesterday", f"by {day(-1)}"), sign("today", day(0)), sign("tomorrow", day(1)), sign("vague", "soon"),
                                  sign("impossible", "2026-02-31"), sign("old", day(-90))]), None, None)
        self.assertEqual(board_mcp.engine_jobs({})["signs_due"],
                         [dict(run_id=eng.run_id, sign="yesterday", by=day(-1), then="sell half")])
        newer = self.start()
        newer.freeze(dict(reverses=[sign(f"n{i}", day(-2)) for i in range(6)]), None, None)
        self.assertEqual([s["sign"] for s in board_mcp.engine_jobs({})["signs_due"]], ["n0", "n1", "n2", "n3", "n4"])


class LateStepTests(EngineCase):
    def test_a_stored_difference_does_not_stand_without_a_case_model(self):
        eng = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        eng.run(QUESTION, "quick", 20)
        again = engine.Engine(Recorder(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(again, "case_model", return_value=""), mock.patch.object(again, "second_reading", return_value="SECOND READING") as read:
            again.revise(eng.run_id)
        self.assertEqual(read.call_count, 0)
        self.assertNotIn("SECOND READING", again.model.shown(engine.ANSWER)[0])
