"""The question desk: what may reach the owner, and what the council settles or assumes itself. No model is called."""
import unittest
from datetime import timedelta
from unittest import mock

from council import asking, board, engine
from test_engine import PAGE, EngineCase, FakeModel

TWO = [dict(label="keep (assumed)", leads_to="stay"), dict(label="exit", leads_to="leave")]
SAME = [dict(label="yes (assumed)", leads_to="stay"), dict(label="no", leads_to="Stay ")]


class DeskCase(EngineCase):
    def start(self, context="", **frame):
        self.eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        self.eng.open("The rent is 45 million a month. Stay or leave?", "standard", 60, context)
        self.eng.frame.update(frame)
        return self.eng

    def need(self, title="cost"):
        need_id = board.handle("add_need", dict(run_id=self.eng.run_id, title=title, question="What does leaving cost?", serves="s", changes_if="c",
                                                decisive=True, value=0.9, uncertainty=0.9))["need_id"]
        return next(n for n in self.eng.open_needs() if n["id"] == need_id)


class DoorTests(DeskCase):
    def test_a_point_is_raised_once_however_it_is_worded(self):
        eng = self.start()
        first = asking.raise_point(eng, "What does clause 7 of the lease say?", needs=("n1",), source="open")
        again = asking.raise_point(eng, "  what does clause 7 of the LEASE say  ", needs=("n2",), source="select")
        persian = asking.raise_point(eng, "اجاره‌نامه بند ۷ چه می‌گوید؟")
        self.assertEqual((again, asking.raise_point(eng, "اجاره نامه بند ۷ چه می گوید؟")), (first, persian))
        self.assertIsNone(asking.raise_point(eng, "   "))
        self.assertEqual([(p["id"], p["needs"], p["source"]) for p in asking.points(eng)], [(first, ["n1", "n2"], "open"), (persian, [], "")])

    def test_what_the_owner_said_is_kept_and_the_facts_asked_at_the_start_are_points(self):
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), owner_facts=["What does clause 7 of the lease say?", "How much cash is in reserve?"])
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(eng.model, "ask", return_value=reply):
            eng.open("Stay or leave?", "standard", 60, "I want to keep the shop. Reserve: six months.")
        self.assertEqual(eng.frame["owner_said"], "I want to keep the shop. Reserve: six months.")
        self.assertEqual([(p["text"], p["source"], p["status"]) for p in asking.points(eng)],
                         [("What does clause 7 of the lease say?", "open", "raised"), ("How much cash is in reserve?", "open", "raised")])
        self.assertEqual(asking.summary(eng), dict(raised=2, settled=0, assumed=0, listed=0, for_owner=0, answered=0))
        self.assertNotIn("keep the shop", eng.board_text(public=True) + eng.digest(public=True) + eng.measured_text())

    def test_a_question_that_selection_passes_on_is_a_point_and_keeps_its_note(self):
        eng = self.start()
        eng.ask_owner(["What does clause 7 of the lease say?", " "])
        eng.ask_owner(["What does clause 7 of the lease say?"])
        self.assertEqual([p["source"] for p in asking.points(eng)], ["select"])
        self.assertEqual(eng.frame["owner_facts"], ["What does clause 7 of the lease say?"])

    def test_a_gap_becomes_one_line_for_documents_and_no_note_on_the_board(self):
        eng = self.start()
        need = self.need()
        with mock.patch.object(eng, "_log_quiet") as log:
            eng.estimate(need)
            eng.estimate(need)
        self.assertEqual([(p["kind"], p["text"], p["needs"]) for p in asking.points(eng, "listed")], [("supply", "What does leaving cost?", [need["id"]])])
        self.assertIn(mock.call(need, 7, "method:owner", "partial", "listed as an owner request"), log.call_args_list)
        db = board.connect()
        notes = db.execute("SELECT COUNT(*) FROM analyses WHERE run=? AND kind='owner_request'", (eng.run_id,)).fetchone()[0]
        db.close()
        self.assertEqual(notes, 0)

    def test_the_forty_first_point_is_refused_and_counted(self):
        eng = self.start()
        ids = [asking.raise_point(eng, f"Fact number {i} about the lease") for i in range(41)]
        self.assertEqual((ids[-1], len(asking.points(eng))), (None, 40))
        self.assertIn("at most 40 points", eng.errors[-1])
        self.assertEqual(asking.raise_point(eng, "Fact number 0 about the lease"), ids[0])


CASE = dict(
    request=dict(unit="toman", threshold=0.0, inputs=[
        dict(name="offer", value=300e6, low=0.0, high=600e6, meaning="what the landlord pays", **{"from": "assumption"}),
        dict(name="months", value=6.0, low=3.0, high=6.0, meaning="months until the lease ends", **{"from": "assumption"}),
        dict(name="rent", value=45e6, meaning="present rent", **{"from": "question"})]),
    result=dict(threshold=0.0, swings=[
        dict(name="offer", low=0.0, high=600e6, at_low=210e6, at_high=-390e6, flips_at=210e6),
        dict(name="months", low=3.0, high=6.0, at_low=-195e6, at_high=-90e6, flips_at=None)]),
    text="CASE MODEL, computed by the council's code: net cost of leaving early = -90,000,000 toman.\n")


class GateTests(DeskCase):
    def judge(self, eng, said):
        """A reply of the gate's model: `said` maps a point's text to the fields that differ from the plain case."""
        ids = {p["text"]: p["id"] for p in asking.points(eng)}
        plain = dict(kind="fact", researchable=False, undoable=False, options=TWO)
        return dict(points=[dict(plain, id=ids[text], **{k: ids[v] if k == "same_as" else v for k, v in fields.items()}) for text, fields in said.items()])

    def test_a_card_is_one_question_with_answers_that_differ(self):
        card = dict(text="Does the owner want to keep the shop at all?", options=TWO)
        self.assertEqual(asking.check_card(card), [])
        self.assertEqual(asking.check_card(dict(card, text="Keep the shop? And until when?")), ["one question per card"])
        self.assertEqual(asking.check_card(dict(card, text="مغازه را نگه می‌دارید؟ تا کی؟")), ["one question per card"])
        self.assertEqual(asking.check_card(dict(card, options=TWO[:1])), ["a card has two to four answers", "the answers lead to the same advice"])
        self.assertEqual(asking.check_card(dict(card, options=SAME)), ["the answers lead to the same advice"])
        self.assertEqual(asking.check_card(dict(card, options=TWO + [dict(label="later", leads_to="")])), ["every answer says what it leads to"])
        self.assertEqual(asking.numeric_options(300e6, 210e6, "toman"),
                         [dict(label="above 210,000,000 toman (assumed: 300,000,000)", leads_to="the advice as written"),
                          dict(label="below 210,000,000 toman", leads_to="the advice changes")])
        self.assertEqual(asking.numeric_options(0.04, 0.07, "a year")[0]["label"], "below 0.07 a year (assumed: 0.04)")

    def test_each_point_stops_at_the_first_test_that_settles_it(self):
        eng = self.start("The landlord offered nothing in writing. I can pay the rent from savings for six months.")
        need = self.need("cost")
        db = board.connect()
        db.execute("UPDATE needs SET status='answered' WHERE id=?", (need["id"],))
        db.commit()
        db.close()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model draft", body=CASE)
        for text, kind in (("How long can the rent be paid from savings?", "fact"), ("What does leaving cost in fees?", "fact"),
                           ("What is the usual notice period in such leases?", "fact"), ("Would a small sign on the door be a problem?", "fact"),
                           ("Which bank holds the deposit?", "fact"), ("Will the central bank raise rates this quarter?", "fact"),
                           ("Does the owner want to keep the shop at all?", "goal"), ("Is the owner allowed to sublet?", "authority"),
                           ("What will the landlord pay for leaving?", "fact")):
            asking.raise_point(eng, text, kind, source="open")
        said = {"How long can the rent be paid from savings?": dict(said="i can pay the rent  from savings for six months"),
                "What does leaving cost in fees?": dict(found="Cost"),
                "What is the usual notice period in such leases?": dict(researchable=True),
                "Would a small sign on the door be a problem?": dict(options=SAME),
                "Which bank holds the deposit?": dict(undoable=True, sign="the first statement names the bank"),
                "Will the central bank raise rates this quarter?": dict(kind="world"),
                "Does the owner want to keep the shop at all?": dict(kind="goal"),
                "Is the owner allowed to sublet?": dict(kind="authority"),
                "What will the landlord pay for leaving?": dict(same_as="offer: what the landlord pays"),
                "offer: what the landlord pays": dict(input="offer"),
                "months: months until the lease ends": dict(input="months")}
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, said)) as ask:
            done = asking.gate(eng)
        self.assertEqual({p["text"]: (p["status"], p["rung"]) for p in asking.points(eng)}, {
            "How long can the rent be paid from savings?": ("settled", "said"),
            "What does leaving cost in fees?": ("settled", "found"),
            "What is the usual notice period in such leases?": ("settled", "research"),
            "Would a small sign on the door be a problem?": ("assumed", "same_advice"),
            "Which bank holds the deposit?": ("assumed", "undoable"),
            "Will the central bank raise rates this quarter?": ("assumed", "not_owner"),
            "Does the owner want to keep the shop at all?": ("asked", "owner"),
            "Is the owner allowed to sublet?": ("assumed", "over_budget"),
            "What will the landlord pay for leaving?": ("withdrawn", "merged"),
            "offer: what the landlord pays": ("asked", "owner"),
            "months: months until the lease ends": ("assumed", "same_advice")})
        self.assertEqual(ask.call_count, 1)
        self.assertIn("The landlord offered nothing in writing", ask.call_args.args[3])
        offer = next(p for p in asking.points(eng) if p["input"] == "offer")
        goal = next(p for p in asking.points(eng) if p["kind"] == "goal")
        self.assertEqual((offer["flips_at"], offer["unit"], offer["options"]), (210e6, "toman", asking.numeric_options(300e6, 210e6, "toman")))
        self.assertEqual(done["asked"], [offer["id"], goal["id"]])
        self.assertEqual([(operator, item["title"], item["value"]) for operator, item in eng.backlog],
                         [("assumptions", "What is the usual notice period in such leases?", 0.6)])
        self.assertEqual([card["id"] for card in eng.progress["cards"]], done["asked"])

    def test_a_reply_about_unknown_or_repeated_points_changes_nothing_else(self):
        eng = self.start()
        with mock.patch.object(eng.model, "ask") as ask:
            self.assertEqual(asking.gate(eng), dict(asked=[], assumed=[], settled=[]))
        ask.assert_not_called()                                               # nothing waits: no call
        first = asking.raise_point(eng, "Does the owner want to keep the shop at all?", "goal")
        reply = dict(points=[dict(id=999, kind="fact", researchable=True, undoable=False, options=[]),
                             dict(id=first, kind="goal", researchable=False, undoable=False, same_as=first, options=TWO),
                             dict(id=first, kind="goal", researchable=False, undoable=True, options=TWO)])
        with mock.patch.object(eng.model, "ask", return_value=reply):
            done = asking.gate(eng)
        self.assertEqual((done["asked"], eng.backlog, asking.points(eng)[0]["flips_at"]), ([first], [], None))

    def test_the_limit_follows_the_owner_and_the_clock(self):
        texts = ["Does the owner want to keep the shop at all?", "Is the owner allowed to sublet?", "May a partner sign the lease?"]
        for frame, late, asked, rungs in ((dict(), False, 2, {"over_budget"}), (dict(questions="more"), False, 3, set()),
                                          (dict(questions="never"), False, 0, {"over_budget"}), (dict(), True, 0, {"late"})):
            eng = self.start(**frame)
            for text in texts:
                asking.raise_point(eng, text, "goal")
            with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {t: dict(kind="goal") for t in texts})), \
                    mock.patch.object(asking, "half_passed", return_value=late):
                done = asking.gate(eng)
            self.assertEqual((len(done["asked"]), {p["rung"] for p in asking.points(eng, "assumed")}), (asked, rungs), frame)
            eng.release()

    def test_half_of_the_time_is_read_from_the_board(self):
        eng = self.start()
        self.assertFalse(asking.half_passed(eng))
        db = board.connect()
        db.execute("UPDATE runs SET created=?, deadline=? WHERE id=?", (board._iso(board._now() - timedelta(minutes=50)),
                                                                     board._iso(board._now() + timedelta(minutes=10)), eng.run_id))
        db.commit()
        db.close()
        self.assertTrue(asking.half_passed(eng))

    def test_a_run_that_holds_a_file_of_the_owner_offers_nothing_to_research(self):
        eng = self.start()
        (eng.inbox() / "lease.txt").write_text(PAGE, encoding="utf-8")
        eng.read_inbox()
        text = "What is the usual notice period in such leases?"
        asking.raise_point(eng, text)
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {text: dict(researchable=True)})):
            asking.gate(eng)
        self.assertEqual((eng.backlog, [p["rung"] for p in asking.points(eng)]), ([], ["owner"]))

if __name__ == "__main__":
    unittest.main()
