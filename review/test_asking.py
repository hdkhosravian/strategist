"""The question desk: what may reach the owner, and what the council settles or assumes itself. No model is called."""
import json
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from council import asking, board, board_mcp, engine, web_mcp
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
                "What will the landlord pay for leaving?": dict(same_as="What the landlord pays"),
                "What the landlord pays": dict(input="offer"),
                "Months until the lease ends": dict(input="months")}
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
            "What the landlord pays": ("asked", "owner"),
            "Months until the lease ends": ("assumed", "same_advice")})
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
                    mock.patch.object(eng, "deadline_passed", return_value=late):
                done = asking.gate(eng)
            self.assertEqual((len(done["asked"]), {p["rung"] for p in asking.points(eng, "assumed")}), (asked, rungs), frame)
            eng.release()

    def test_a_card_is_asked_until_the_deadline_and_not_after_it(self):
        text = "Does the owner want to keep the shop at all?"
        for minutes_left, asked in ((10, 1), (-1, 0)):              # 50 minutes gone in both: past the half, then past the end
            eng = self.start()
            db = board.connect()
            db.execute("UPDATE runs SET created=?, deadline=? WHERE id=?", (board._iso(board._now() - timedelta(minutes=50)),
                                                                         board._iso(board._now() + timedelta(minutes=minutes_left)), eng.run_id))
            db.commit()
            db.close()
            asking.raise_point(eng, text, "goal")
            with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {text: dict(kind="goal")})):
                self.assertEqual(len(asking.gate(eng)["asked"]), asked, minutes_left)
            eng.release()

    def test_a_run_that_holds_a_file_of_the_owner_offers_nothing_to_research(self):
        eng = self.start()
        (eng.inbox() / "lease.txt").write_text(PAGE, encoding="utf-8")
        eng.read_inbox()
        text = "What is the usual notice period in such leases?"
        asking.raise_point(eng, text)
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, {text: dict(researchable=True)})):
            asking.gate(eng)
        self.assertEqual((eng.backlog, [p["rung"] for p in asking.points(eng)]), ([], ["owner"]))
    def decide(self, eng, plain):
        """Run the gate with one reply for every point: `plain` maps a point's text to the fields that differ."""
        with mock.patch.object(eng.model, "ask", side_effect=lambda *a, **k: self.judge(eng, plain)):
            return asking.gate(eng)

    def test_the_gate_s_research_goes_ahead_of_a_full_backlog(self):
        eng = self.start()
        waiting = [("leads", dict(title=f"older {i}")) for i in range(40)]
        eng.backlog = list(waiting)
        texts = ["What is the usual notice period in such leases?", "Which law covers a commercial tenant here?"]
        for text in texts:
            asking.raise_point(eng, text)
        self.decide(eng, {text: dict(researchable=True) for text in texts})
        self.assertEqual([item["question"] for _, item in eng.backlog[:2]], texts)      # deepen offers the first thirty only
        self.assertEqual(eng.backlog[2:], waiting)

    def test_a_point_that_repeats_the_owner_s_details_is_not_searched(self):
        eng = self.start("My landlord Karimi Holdings wants ۱٬۲۰۰ a month. I run a flower shop. The rent is 45 million a month.")
        held = ["Is Karimi Holdings known for disputes?", "Is 1200 a month usual here?", "What licence does a flower shop need?"]
        free = ["What is the usual notice period in such leases?", "Is 45 million a month a usual rent?"]     # the question says it too
        for text in held + free:
            asking.raise_point(eng, text)
        self.decide(eng, {text: dict(researchable=True) for text in held + free})
        rungs = {p["text"]: p["rung"] for p in asking.points(eng)}
        self.assertEqual([rungs[text] == "research" for text in held + free], [False] * 3 + [True] * 2, rungs)
        self.assertEqual([item["question"] for _, item in eng.backlog], free)

    def test_an_input_that_a_point_already_asks_about_gives_that_point_its_number(self):
        eng = self.start()
        first = asking.raise_point(eng, "Months until the lease ends?", source="open")
        self.assertEqual(asking.raise_point(eng, "Months until the lease ends", source="case_model", input="months"), first)
        self.assertEqual([p["input"] for p in asking.points(eng)], ["months"])

    def test_an_input_without_a_meaning_is_shown_by_its_value(self):
        eng = self.start()
        inputs = [dict(CASE["request"]["inputs"][0], meaning=" "), *CASE["request"]["inputs"][1:]]
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(CASE, request=dict(CASE["request"], inputs=inputs)))
        self.assertEqual([p["text"] for p in asking.register(eng)], ["A figure that the calculation takes as 300,000,000"])

    def test_a_corrected_assumption_is_not_a_question_that_was_asked(self):
        eng = self.start()
        for text in ("Which bank holds the deposit?", "Is subletting allowed?"):
            point = board.handle("point", dict(run_id=eng.run_id, kind="fact", text=text, needs=[], source="open", status="assumed",
                                               rung="undoable", options=TWO))["point_id"]
            asking.answer(eng.run_id, [dict(point_id=point, choice=2)])
        self.assertIn("Asked 0; answered 2; answers that differed from the assumption 2.", asking.ledger(eng))
        texts = ["Does the owner want to keep the shop at all?", "How much cash is in reserve?"]
        for text in texts:
            asking.raise_point(eng, text)
        self.assertEqual(len(self.decide(eng, {text: {} for text in texts})["asked"]), 2)       # the two cards of the run are still free

    def test_a_point_that_goes_to_research_keeps_the_input_it_stands_for(self):
        eng = self.start()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model draft", body=CASE)
        text = "Which sum do owners pay tenants for an early exit?"
        asking.raise_point(eng, text)
        self.decide(eng, {text: dict(researchable=True, input="offer")})
        point = next(p for p in asking.points(eng) if p["text"] == text)
        self.assertEqual((point["rung"], point["input"]), ("research", "offer"))

    def test_a_fact_is_open_until_it_is_answered_or_was_said(self):
        eng = self.start("The deposit is held by the city bank.")
        facts = ["Which bank holds the deposit?", "How much cash is in reserve?", "What is kept for bad months?", "Is subletting allowed?"]
        eng.frame["owner_facts"] = facts
        for fact in facts[:3]:                                                  # the last one never became a point
            asking.raise_point(eng, fact)
        self.assertEqual(asking.open_facts(eng), facts)
        self.decide(eng, {facts[0]: dict(said="held by the city bank"), facts[1]: {}, facts[2]: dict(same_as=facts[1])})
        self.assertEqual(asking.open_facts(eng), facts[1:])
        card = next(p["id"] for p in asking.points(eng) if p["text"] == facts[1])
        asking.answer(eng.run_id, [dict(point_id=card, text="Six months of costs.")])
        self.assertEqual(asking.open_facts(eng), facts[3:])                     # the merged one was answered with it

    def test_a_draft_without_a_unit_does_not_stop_the_gate(self):
        eng = self.start()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model draft",
              body=dict(CASE, request=dict(CASE["request"], unit="")))
        done = self.decide(eng, {"What the landlord pays": dict(input="offer"), "Months until the lease ends": dict(input="months")})
        offer = next(p for p in asking.points(eng) if p["input"] == "offer")
        self.assertEqual((done["asked"], offer["unit"]), ([offer["id"]], None))
        self.assertEqual([o["label"] for o in offer["options"]], ["above 210,000,000 (assumed: 300,000,000)", "below 210,000,000"])

    def test_the_owner_s_words_count_only_as_two_whole_words(self):
        eng = self.start("I will leave now if I can.")
        short, part, whole = "Would a move be welcome?", "Is leaving possible at all?", "Is the owner ready to leave?"
        for text in (short, part, whole):
            asking.raise_point(eng, text, "goal")
        self.decide(eng, {short: dict(said="leave"), part: dict(said="leave no"), whole: dict(said="leave now")})
        rungs = {p["text"]: p["rung"] for p in asking.points(eng)}
        self.assertEqual([rungs[t] == "said" for t in (short, part, whole)], [False, False, True], rungs)

    def test_no_word_that_only_the_owner_used_is_searched(self):
        english = "Karimi owns the building, Al Noor manages it under file QXB-CD. I run a flower shop."
        persian = "صاحب ملک آقای رضایی است."
        for text, said in (("Is Karimi known for disputes?", english),                         # one surname
                           ("Is Al Noor a known agent?", english),                             # a two-letter word and a name
                           ("What does the code qxb-cd stand for?", english),                  # an alphanumeric code
                           ("Which licence covers a shop that sells each flower?", english),   # the words in another order
                           ("آیا رضایی خوش\u200cنام است؟", persian)):                        # a Persian name
            self.assertTrue(asking._tells(text, said, "Stay or leave?"), text)
        for text, said in (("What is the usual notice period in such leases?", english), ("دوره\u200cی معمول اطلاع قبلی چقدر است؟", persian)):
            self.assertFalse(asking._tells(text, said, "Stay or leave?"), text)

    def test_a_text_in_another_script_than_any_sentence_of_the_owner_is_not_searched(self):
        english, persian = "What is the usual notice period in such leases?", "دوره\u200cی معمول اطلاع قبلی چقدر است؟"
        debt = "به برادرم بدهکارم"
        long = "I want to keep a small flower shop open for five more years without any loan. "
        for text, said, refused in ((english, debt, True), (persian, "I owe my brother money.", True),
                                    (english, long + debt, True),                 # an English intent does not hide a Persian sentence
                                    ("What is owed to the brother?", "به برادرم (Ali Reza Mohammadi Bank Mellat) بدهکارم", True),   # nor a long Latin name
                                    (english, f"{long}\n{debt}\n{long}", True),
                                    (persian, debt + " و با Excel حساب کرده\u200cام", False),     # a foreign word is no sentence
                                    (english, "", False), (english, "۴۰۰", False)):               # no letters, no script
            self.assertEqual(asking._tells(text, said, "Stay or leave?"), refused, (text, said))

    def test_a_figure_or_name_is_found_in_joined_and_split_form(self):
        for joined, split in (("45m", "45 million"), ("۴۵میلیون", "45 میلیون"), ("40k", "40 k"), ("رضاییها", "رضایی\u200cها")):
            for text, said in ((joined, split), (split, joined)):
                self.assertTrue(asking._tells(f"Is {text} usual?", f"It is {said} here.", "Stay or leave?"), (text, said))
        for text, said in (("What is the usual notice period in such leases?", "I pay 45m, 40k in fees."),
                           ("دوره\u200cی معمول اطلاع قبلی چقدر است؟", "ماهی 45m به آقای رضاییها می\u200cدهم.")):
            self.assertFalse(asking._tells(text, said, "Stay or leave?"), text)

    def test_a_run_of_the_question_s_word_exempts_nothing(self):
        question, said = "Should we lease the A380?", "It costs 380 million."
        self.assertTrue(asking._tells("Is 380 usual?", said, question))
        self.assertFalse(asking._tells("Is the A380 usual?", "The A380 is old.", question))
        self.assertFalse(asking._tells("Is 45 million usual?", "I pay 45 million.", "Is 45 million a month fair?"))

    def test_a_half_space_is_part_of_a_word(self):
        self.assertFalse(asking._quoted("می\u200cروم", ["من می\u200cروم"]))                  # one word
        self.assertFalse(asking._quoted("این کتاب", ["این کتاب\u200cها را خواندم"]))         # the word goes on
        self.assertTrue(asking._quoted("من می\u200cروم", ["فردا من می\u200cروم، اگر بشود"]))

    def test_the_cards_of_a_resumed_round_keep_the_earlier_ones(self):
        eng = self.start()
        first, second = "Does the owner want to keep the shop at all?", "Is the owner allowed to sublet?"
        asking.raise_point(eng, first, "goal")
        one = self.decide(eng, {first: dict(kind="goal")})["asked"]
        eng.progress.pop("cards")                                             # a new process knows only the board
        self.assertEqual(asking.gate(eng)["asked"], [])
        self.assertEqual([card["id"] for card in eng.progress["cards"]], one)
        asking.raise_point(eng, second, "goal")
        two = self.decide(eng, {second: dict(kind="goal")})["asked"]
        self.assertEqual([card["id"] for card in eng.progress["cards"]], one + two)

    def test_a_failing_call_leaves_the_points_waiting(self):
        eng = self.start()
        asking.raise_point(eng, "Is the owner allowed to sublet?", "authority")
        with mock.patch.object(eng.model, "ask", side_effect=engine.EngineError("no reply")):
            self.assertEqual(asking.gate(eng), dict(asked=[], assumed=[], settled=[]))
        self.assertEqual([p["status"] for p in asking.points(eng)], ["raised"])
        self.assertIn("gate: EngineError: no reply", eng.errors)


class CloseTests(DeskCase):
    def make(self, eng, text, status, rung, **more):
        return board.handle("point", dict(run_id=eng.run_id, kind="fact", text=text, needs=[], source="open", status=status, rung=rung, **more))["point_id"]

    def test_the_closing_list_holds_what_can_change_the_answer_and_nothing_else(self):
        eng = self.start()
        self.make(eng, "Does the owner want to keep the shop at all?", "asked", "owner", options=TWO)
        self.make(eng, "What the landlord pays", "assumed", "same_advice", input="offer")
        self.make(eng, "Months until the lease ends", "assumed", "same_advice", input="months")
        self.make(eng, "Which bank holds the deposit?", "assumed", "undoable", options=TWO)
        self.make(eng, "Is the owner allowed to sublet?", "assumed", "over_budget", options=TWO)
        self.make(eng, "How much cash is in reserve?", "raised", None)
        self.make(eng, "Will the central bank raise rates?", "assumed", "not_owner", options=TWO)
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        self.assertEqual(asking.close(eng).splitlines(), [
            "OWNER POINTS, for the closing list of the details, in this order:",
            "- Does the owner want to keep the shop at all? Assumed: keep (assumed). Otherwise: leave.",
            "- What the landlord pays. Assumed: above 210,000,000 toman (assumed: 300,000,000). It changes the answer past 210,000,000 toman.",
            "- Is the owner allowed to sublet? Assumed: keep (assumed). Otherwise: leave.",
            "- How much cash is in reserve? Not confirmed by you.",
            "- Which bank holds the deposit? Assumed: keep (assumed). Otherwise: leave."])
        states = {p["text"]: (p["status"], p["rung"]) for p in asking.points(eng)}
        self.assertEqual(states["What the landlord pays"], ("expired", "late"))
        self.assertEqual(states["Months until the lease ends"], ("assumed", "same_advice"))
        self.assertEqual(states["How much cash is in reserve?"], ("assumed", "late"))
        self.assertEqual(asking.lessons(eng), [f"WEAKNESS general {eng.frame['field']} assumed_point_decided"])
        self.assertIn("Assumed points that the final case model showed to decide the answer: 1.", asking.ledger(eng))
        self.assertEqual(eng.progress["cards"], [])

    def test_closing_again_keeps_an_answer_and_a_blank_unit_leaves_no_space(self):
        eng = self.start()
        card = self.make(eng, "What the landlord pays", "asked", "owner", input="offer", options=TWO)
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(CASE, request=dict(CASE["request"], unit="")))
        first = asking.close(eng)
        self.assertIn("It changes the answer past 210,000,000.", first)
        self.assertEqual(asking.close(eng), first)
        eng.b("point_update", run_id=eng.run_id, point_id=card, status="answered", answer="below 210,000,000")
        self.assertEqual((asking.close(eng), asking.points(eng)[0]["status"]), ("", "answered"))
        self.assertIn("Asked 1; answered 1; answers that differed from the assumption 1.", asking.ledger(eng))

    def test_one_line_is_for_the_most_valuable_document_of_a_decisive_gap(self):
        eng = self.start()
        need = self.need()
        asking.supply(eng, need)
        self.assertEqual(asking.close(eng), "")                              # the need is not a gap yet
        db = board.connect()
        db.execute("UPDATE needs SET status='gap' WHERE id=?", (need["id"],))
        db.commit()
        db.close()
        self.assertEqual(asking.close(eng).splitlines()[1:], ["- A document would settle: What does leaving cost?"])
        self.assertIn("Documents that would settle a gap:\n- What does leaving cost?", asking.ledger(eng))

    def case(self, eng, offer=210e6):
        swings = [dict(CASE["result"]["swings"][0], flips_at=offer), CASE["result"]["swings"][1]]
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(CASE, result=dict(CASE["result"], swings=swings)))

    def states(self, eng):
        return [(p["status"], p["rung"], p["flips_at"], bool(p["options"])) for p in asking.points(eng)]

    def test_a_run_from_before_the_desk_keeps_its_own_list(self):
        eng = self.start()
        need = self.need()
        asking.supply(eng, need)
        self.make(eng, "How much cash is in reserve?", "raised", None)
        db = board.connect()
        db.execute("UPDATE needs SET status='gap' WHERE id=?", (need["id"],))
        db.commit()
        db.close()
        del eng.frame["owner_said"]
        self.assertEqual((asking.close(eng), asking.ledger(eng), asking.lessons(eng)), ("", "", []))
        self.assertEqual([p["status"] for p in asking.points(eng)], ["listed", "raised"])

    def test_points_with_nothing_to_show_bring_no_list_of_facts_back(self):
        eng = self.start()
        eng.frame["owner_facts"] = ["What does the landlord offer for leaving?"]

        def prompt():
            with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
                eng.write_answer(None, None, None)
            return ask.call_args_list[0].args[1]
        self.assertIn(engine.prompts.ANSWER_FACTS, prompt())                  # no point: as before
        self.make(eng, "Which bank holds the deposit?", "assumed", "same_advice")
        text = prompt()
        self.assertNotIn(engine.prompts.ANSWER_FACTS, text)
        self.assertNotIn(engine.prompts.ANSWER_POINTS, text)

    def test_a_point_the_gate_never_judged_is_moved_up_when_it_decides(self):
        eng = self.start()
        self.make(eng, "What the landlord pays", "raised", None, input="offer")
        self.case(eng)
        self.assertIn("It changes the answer past 210,000,000 toman.", asking.close(eng))
        self.assertEqual(self.states(eng), [("expired", "late", 210e6, True)])
        self.assertEqual(len(asking.lessons(eng)), 1)
        self.assertIn("showed to decide the answer: 1.", asking.ledger(eng))

    def test_a_settled_input_that_is_still_assumed_and_decides_is_told(self):
        for rung, source, state in (("research", "assumption", ("expired", "late")), ("found", "assumption", ("expired", "late")),
                                    ("said", "assumption", ("settled", "said")), ("research", "row 1", ("settled", "research"))):
            with self.subTest(rung=rung, source=source):
                eng = self.start()
                self.make(eng, "What the landlord pays", "settled", rung, input="offer")
                inputs = [dict(CASE["request"]["inputs"][0], **{"from": source}), *CASE["request"]["inputs"][1:]]
                swings = CASE["result"]["swings"][source != "assumption":]             # the calculator moves only what is assumed
                eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model",
                      body=dict(CASE, request=dict(CASE["request"], inputs=inputs), result=dict(CASE["result"], swings=swings)))
                told = asking.close(eng)
                self.assertEqual([(p["status"], p["rung"]) for p in asking.points(eng)], [state])
                self.assertEqual("210,000,000" in told, state[0] == "expired")
                self.assertEqual([p["input"] for p in asking.register(eng)], ["offer"] * (state[0] == "expired"))

    def test_a_shown_card_keeps_the_line_of_its_input(self):
        eng = self.start()
        need = self.need()
        first = self.make(eng, "How much would the landlord pay us?", "settled", "research", input="offer")
        board.handle("point_update", dict(run_id=eng.run_id, point_id=first, needs=[need["id"]]))
        card = self.make(eng, "What the landlord pays", "asked", "owner", input="offer", options=TWO)
        world = self.make(eng, "The offer of the landlord", "assumed", "not_owner", input="offer")
        self.case(eng)
        self.assertEqual(len(asking.close(eng).splitlines()), 2)
        points = {p["id"]: p for p in asking.points(eng)}
        self.assertEqual((points[card]["status"], points[card]["rung"], points[card]["needs"]), ("expired", "owner", [need["id"]]))
        for point in (first, world):
            self.assertEqual((points[point]["status"], points[point]["rung"], points[point]["sign"]), ("withdrawn", "merged", str(card)))
        self.assertEqual([p["id"] for p in asking.register(eng)], [card])

    def test_a_threshold_that_the_final_model_drops_is_cleared(self):
        eng = self.start()
        old = dict(input="offer", flips_at=210e6, options=TWO)
        self.make(eng, "Is the offer written?", "assumed", "over_budget", **old)
        self.make(eng, "Is the offer in cash?", "expired", "late", **old)
        self.make(eng, "Is the offer final?", "asked", "owner", **old)
        card = self.make(eng, "Is the offer per year?", "asked", "owner", **dict(old, input="months"))      # an answer on the offer would end the others
        eng.b("point_update", run_id=eng.run_id, point_id=card, status="answered", answer="exit")
        self.case(eng, None)
        self.assertEqual(asking.close(eng).splitlines()[1:], ["- Is the offer final? Not confirmed by you."])
        self.assertEqual(self.states(eng), [("assumed", "same_advice", None, False)] * 2
                         + [("expired", "owner", None, False), ("answered", "owner", 210e6, True)])
        self.assertEqual(asking.lessons(eng), [])

    def test_the_writer_gets_the_block_and_an_old_run_keeps_its_list(self):
        eng = self.start()
        eng.frame["owner_facts"] = ["What does the landlord offer for leaving?"]
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, points="OWNER POINTS, for the closing list of the details, in this order:\n- x\n")
        self.assertIn("built from OWNER POINTS and in their order", ask.call_args_list[0].args[1])
        self.assertIn("OWNER POINTS, for the closing list", ask.call_args_list[0].args[3])
        eng.frame["questions"] = "never"                                      # the owner wants no question: the points are assumptions
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, points="OWNER POINTS, for the closing list of the details, in this order:\n- x\n")
        self.assertIn(engine.prompts.ANSWER_SILENT, ask.call_args_list[0].args[1])
        self.assertNotIn("headed as a request", ask.call_args_list[0].args[1])
        eng.frame["questions"] = "vital"
        eng.frame["owner_said"] = "At most 40 euros. End with one line to copy."     # limits and a form of the owner's own, in any field
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None)
        for call in ask.call_args_list:                                      # the writer and the editor
            self.assertIn("WHAT THE PERSON SAID", call.args[3])
            self.assertIn("End with one line to copy.", call.args[3])
        del eng.frame["owner_said"]                                          # a run that was opened before the desk existed
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None)
        self.assertIn("the facts that only the reader has and that would change the answer", ask.call_args_list[0].args[1])
        self.assertEqual((asking.close(eng), asking.ledger(eng), asking.lessons(eng)), ("", "", []))
        with mock.patch.object(eng.model, "ask") as ask:
            asking.gate(eng)
        ask.assert_not_called()


class RegisterTests(DeskCase):
    HEAD = "ASSUMPTIONS THE DECISION RESTS ON, each needs a sign in reverses that covers its number:"

    def test_every_assumption_the_decision_rests_on_needs_a_sign(self):
        eng = self.start()
        world = asking.raise_point(eng, "posture stays", "world", source="red_team")
        asking.raise_point(eng, "How much cash is in reserve?")                # waits for the owner: not in the register
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        register = asking.register(eng)
        offer = next(p["id"] for p in asking.points(eng) if p["input"] == "offer")
        self.assertEqual([p["id"] for p in register], [world, offer])
        self.assertEqual([p["id"] for p in asking.register(eng)], [world, offer])     # asked again, nothing is raised twice
        text = asking.register_text(register)
        self.assertEqual(text.splitlines()[0], self.HEAD)
        self.assertIn(f"[{offer}] What the landlord pays (the answer changes past 210,000,000 toman)", text)
        decision = FakeModel().reply(engine.committee.DECISION, "", 1)
        self.assertEqual(engine.committee.uncovered(decision, [world, offer]), [world, offer])
        covered = dict(decision, reverses=[dict(sign="a written offer arrives", threshold="any sum", by="2027-01-10", covers=[offer, 999], then="sign the offer")])
        room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
        with mock.patch.object(eng.model, "ask", side_effect=[decision, covered]) as ask:
            made = engine.committee.decide(eng, room, None, None, None, register=register)
        self.assertEqual(ask.call_count, 2)
        self.assertIn("ASSUMPTIONS THE DECISION RESTS ON", ask.call_args_list[0].args[3])
        self.assertIn(f"no sign covers the assumptions {world}, {offer}", ask.call_args_list[1].args[1])
        self.assertEqual(made["unsigned"], [world])
        with mock.patch.object(eng.model, "ask", side_effect=[covered]) as ask:
            self.assertNotIn("unsigned", engine.committee.decide(eng, room, None, None, None, register=[p for p in register if p["id"] == offer]))
        meeting = engine.committee.as_text(room, made, register)
        self.assertIn(f"[{world}] posture stays", meeting)                 # the writer is told which, not only a number
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, engine.committee.as_text(room, made))
        self.assertIn("no early sign of its failure was found", ask.call_args_list[0].args[1])

    def test_a_weak_second_draft_does_not_replace_the_first(self):
        eng = self.start()
        first = asking.raise_point(eng, "posture stays", "world", source="red_team")
        second = asking.raise_point(eng, "the lease is renewed", "world", source="red_team")
        register = asking.register(eng)
        room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
        sign = lambda *ids: [dict(sign="s", threshold="t", by="2027-01-10", covers=list(ids), then="give notice")]
        draft = dict(FakeModel().reply(engine.committee.DECISION, "", 1), reverses=sign(first), unsigned=["made up"])
        for again in (engine.EngineError("down"), dict(draft, decision=" "), dict(draft, reverses=sign(999)),
                      dict(draft, reverses=[dict(sign="s", threshold="t", by="2027-01-10", then="give notice")])):
            with self.subTest(again=again), mock.patch.object(eng.model, "ask", side_effect=[draft, again]) as ask:
                made = engine.committee.decide(eng, room, None, None, None, register=register)
                self.assertEqual((ask.call_count, made["decision"], made["reverses"], made["unsigned"]), (2, "wait", sign(first), [second]))
        with mock.patch.object(eng.model, "ask", return_value=draft) as ask:
            self.assertNotIn("unsigned", engine.committee.decide(eng, room, None, None, None))   # nothing registered: one call
        self.assertEqual(ask.call_count, 1)

    def test_a_point_of_the_register_is_never_asked_listed_or_researched(self):
        eng = self.start()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        offer = asking.register(eng)[0]["id"]
        flat = dict(CASE, result=dict(CASE["result"], swings=[dict(CASE["result"]["swings"][0], flips_at=None)]))
        for body in (flat, CASE):                 # a later model loses the flip value and finds it again
            eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=body)
            self.assertEqual(asking.close(eng), "")
            point = next(p for p in asking.points(eng) if p["id"] == offer)
            self.assertEqual((point["status"], point["rung"]), ("assumed", "not_owner"))
        self.assertEqual((asking.points(eng, "asked"), eng.backlog), ([], []))
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=flat)
        asking.close(eng)
        self.assertEqual(asking.register(eng), [])              # the current model no longer turns on it

    def test_a_full_run_of_points_and_alike_inputs_break_nothing(self):
        eng = self.start()
        alike = [dict(CASE["request"]["inputs"][0], name=name, meaning="what the landlord pays to the shop in year " + name) for name in ("one", "two")]
        swings = [dict(CASE["result"]["swings"][0], name=name) for name in ("one", "two")]
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model",
              body=dict(CASE, request=dict(CASE["request"], inputs=alike), result=dict(CASE["result"], swings=swings)))
        self.assertEqual([p["input"] for p in asking.register(eng)], ["one", "two"])
        for i in range(38):
            asking.raise_point(eng, f"Fact number {i} about the lease")
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        self.assertEqual(asking.register(eng), [])
        self.assertEqual(len(asking.points(eng)), 40)

    def test_a_merged_input_stays_in_the_register(self):
        eng = self.start()
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model draft", body=CASE)
        kept = asking.raise_point(eng, "What will the landlord pay?", source="open")
        eng.frame["questions"] = "never"

        def gate(tier, prompt, schema, context):
            ids = {p["input"]: p["id"] for p in asking.points(eng) if p["input"]}
            plain = dict(kind="fact", researchable=False, undoable=False, options=TWO)
            return dict(points=[dict(plain, id=ids["offer"], same_as=kept), dict(plain, id=kept)])
        with mock.patch.object(eng.model, "ask", side_effect=gate):
            asking.gate(eng)
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=CASE)
        asking.close(eng)
        self.assertEqual([p["id"] for p in asking.register(eng)], [kept])

    def judged(self, eng, rung):
        """A world point as the gate leaves it: it has answers, and the number of the case model it stands for."""
        point = board.handle("point", dict(run_id=eng.run_id, kind="world", text="What the landlord pays", needs=[], source="case_model",
                                           input="offer", status="assumed", rung=rung, options=TWO))["point_id"]
        if rung != "same_advice":                           # the gate keeps the draft's flip value on these
            board.handle("point_update", dict(run_id=eng.run_id, point_id=point, flips_at=210e6, unit="toman"))
        return point

    def model(self, eng, flips_at):
        swings = [dict(CASE["result"]["swings"][0], flips_at=flips_at), CASE["result"]["swings"][1]]
        eng.b("analysis", run_id=eng.run_id, kind="case_model", title="Case model", body=dict(CASE, result=dict(CASE["result"], swings=swings)))

    def test_a_world_point_that_the_gate_found_harmless_is_listed_when_it_decides_after_all(self):
        for rung in ("same_advice", "not_owner"):           # the second loses its flip value first and gets it back
            with self.subTest(rung=rung):
                eng = self.start()
                point = self.judged(eng, rung)
                if rung == "not_owner":
                    self.model(eng, None)
                    asking.close(eng)
                    self.assertEqual([(p["status"], p["rung"]) for p in asking.points(eng)], [("assumed", "same_advice")])
                self.model(eng, 210e6)
                self.assertIn("What the landlord pays", asking.close(eng))
                self.assertEqual([(p["id"], p["status"], p["rung"]) for p in asking.points(eng)], [(point, "expired", "late")])
                self.assertIn("showed to decide the answer: 1.", asking.ledger(eng))
                self.assertEqual(len(asking.lessons(eng)), 1)
                eng.release()

    def test_a_world_point_that_the_gate_assumed_as_undoable_loses_its_flip_value_like_any_other(self):
        eng = self.start()
        self.judged(eng, "undoable")
        self.model(eng, None)
        asking.close(eng)
        self.assertEqual([(p["status"], p["rung"]) for p in asking.points(eng)], [("assumed", "same_advice")])

    def attack(self, eng, text="posture stays"):
        eng.b("analysis", run_id=eng.run_id, kind="red_team", title="Red team", body=dict(attack=dict(weakest_assumption=text)))

    def held(self, eng):
        return [(p["id"], p["text"], p["flips_at"]) for p in asking.register(eng)]

    def test_the_weakest_assumption_stays_when_it_merged_into_a_point_that_is_not_registered(self):
        eng = self.start()
        point = asking.raise_point(eng, "posture stays")
        board.handle("point_update", dict(run_id=eng.run_id, point_id=point, status="settled", rung="found"))
        self.assertEqual(asking.raise_point(eng, "posture stays", "world", source="red_team"), point)
        self.attack(eng)
        self.assertEqual(self.held(eng), [(0, "posture stays", None)])
        self.assertEqual([p["id"] for p in asking.points(eng)], [point])                       # the entry is not stored
        self.assertIn("[0] posture stays", asking.register_text(asking.register(eng)))
        decision = FakeModel().reply(engine.committee.DECISION, "", 1)
        self.assertEqual(engine.committee.uncovered(decision, [0]), [0])
        self.assertEqual(engine.committee.uncovered(dict(decision, reverses=[dict(covers=[0])]), [0]), [])
        board.handle("point_update", dict(run_id=eng.run_id, point_id=point, status="answered", rung="owner", answer="it holds"))
        self.assertEqual(self.held(eng), [])                                                  # the owner has answered it

    def test_the_weakest_assumption_stays_when_the_desk_is_full(self):
        eng = self.start()
        for i in range(40):
            asking.raise_point(eng, f"Fact number {i} about the lease")
        self.assertIsNone(asking.raise_point(eng, "posture stays", "world", source="red_team"))
        self.attack(eng)
        self.assertEqual(self.held(eng), [(0, "posture stays", None)])

    def test_covers_is_read_from_whatever_form_the_chair_gives_it(self):
        decision = FakeModel().reply(engine.committee.DECISION, "", 1)
        def left(covers):
            made = dict(decision, reverses=[dict(sign="s", threshold="t", by="2027-01-10", covers=covers)])
            self.assertEqual(engine.check(engine.committee.DECISION, made), [])
            return engine.committee.uncovered(made, [12])
        for covers in (12, "12", "[12]", [12], ["12"], ["[12]"]):
            with self.subTest(covers=covers):
                self.assertEqual(left(covers), [])
        for covers in ("the 12th", "none", 12.5, True, {"id": 12}, [None, "a12"], "", " " * 50000 + "x"):
            with self.subTest(covers=covers):
                self.assertEqual(left(covers), [12])

    def test_a_flip_value_that_the_current_model_lacks_is_not_printed(self):
        eng = self.start()
        point = asking.raise_point(eng, "the offer holds", "world", source="red_team", input="offer")
        board.handle("point_update", dict(run_id=eng.run_id, point_id=point, flips_at=210e6, unit="toman"))
        self.model(eng, None)
        self.assertNotIn("changes past", asking.register_text(asking.register(eng)))
        self.model(eng, 300e6)
        self.assertIn("changes past 300,000,000 toman", asking.register_text(asking.register(eng)))


class SavingModel(FakeModel):
    """A case that hangs on one assumed input: the saving is taken as 50 and the answer changes at 45."""
    CASE = dict(possible=True, outcome="monthly gain of leaving", unit="million", formula="saving - rent", threshold=0.0,
                decides="Above zero leaving pays, below zero staying does.", inputs=[
                    dict(name="saving", value=50.0, low=40.0, high=60.0, meaning="monthly saving of leaving", why="usual", **{"from": "assumption"}),
                    dict(name="rent", value=45.0, meaning="present rent", **{"from": "question"})])
    FACT = "What amount is still owed to the brother under the family loan?"

    def __init__(self, facts=(FACT,), **judged):
        super().__init__()
        self.facts, self.judged = list(facts), dict(dict(kind="fact", researchable=True, undoable=False, options=TWO), **judged)
        self.seen, self.hooks = [], {}                  # hooks: what happens when a step of this schema is asked

    def ask(self, tier, task, schema, context=""):
        self.seen.append((schema, f"{task}\n{context}"))
        self.hooks.get(id(schema), lambda text: None)(context)
        if schema is asking.GATE:
            waiting = context.split("POINTS:\n")[1].split("\nANSWERED NEEDS:")[0].splitlines()
            return dict(points=[dict(self.judged, id=int(line.split(" | ")[0])) for line in waiting])
        if schema is engine.CASE:
            saving = dict(self.CASE["inputs"][0], value=52.0 if "The owner answered" in context else 50.0)
            return dict(self.CASE, inputs=[saving, self.CASE["inputs"][1]])
        return super().ask(tier, task, schema, context)

    def points(self):
        """The writer's closing list, one line a point."""
        block = self.told(engine.ANSWER)[-1].split("in this order:\n")
        return [line for line in block[1].splitlines()[:asking.CLOSING_LINES] if line.startswith("- ")] if len(block) > 1 else []

    def reply(self, schema, task, n):
        reply = super().reply(schema, task, n)
        return dict(reply, is_forecast=False, owner_facts=self.facts) if schema is engine.SHARPEN else reply

    def told(self, *schemas):
        return [text for schema, text in self.seen if any(schema is s for s in schemas)]


class BetweenTests(EngineCase):
    """What gets lost between the desk, the case model, a stopped run and the chair's tools: whole runs only."""
    QUESTION = "I pay 45 million a month. Stay or leave?"

    def engine(self, model, job="job-between1"):
        return engine.Engine(model, path=str(self.db), state_dir=self.db.parent / "runs", job_id=job)

    def ran(self, model=None, job="job-between1", **more):
        eng = self.engine(model or SavingModel(), job)
        self.assertTrue(eng.run(self.QUESTION, tier="standard", minutes=60, **more))
        return eng

    def test_a_detail_of_the_owner_reaches_no_search_in_another_language(self):
        for context, rung in (("۴۰۰ میلیون به برادرم بدهکارم.", False), ("My lease ends in March.", True)):
            with self.subTest(context=context):
                model = SavingModel()
                eng = self.ran(model, context=context)
                point = next(p for p in asking.points(eng) if p["text"] == model.FACT)
                self.assertEqual(point["rung"] == "research", rung)
                planned = [text for text in model.told(engine.PLAN, engine.NEEDS, engine.SELECT) if "family loan" in text]
                self.assertEqual(bool(planned), rung)
                draft, final = model.told(engine.CASE)
                self.assertNotIn("family loan", draft)                 # its inputs become points that may be researched
                self.assertIn("family loan", final)

    def test_the_draft_case_model_reads_no_row_of_the_owner(self):
        eng = self.engine(SavingModel())
        eng.open(self.QUESTION, "standard", 60)
        point = asking.points(eng)[0]["id"]
        eng.b("point_update", run_id=eng.run_id, point_id=point, status="asked")
        asking.answer(eng.run_id, [dict(point_id=point, text="It is 777 million.")])
        eng.read_inbox()
        eng.model.seen.clear()
        eng.case_model(draft=True, fresh=True)
        eng.case_model(fresh=True)
        self.assertEqual(["777" in text for text in eng.model.told(engine.CASE)], [False, True])

    def test_an_assumption_that_research_did_not_settle_is_told_and_counted(self):
        model = SavingModel()
        eng = self.ran(model)
        saving = next(p for p in asking.points(eng) if p["input"] == "saving")
        self.assertEqual((saving["status"], saving["rung"], saving["flips_at"]), ("expired", "late", 45.0))
        self.assertIn("It changes the answer past 45 million.", model.told(engine.ANSWER)[0])
        self.assertIn(f"[{saving['id']}]", model.told(engine.committee.DECISION)[0])
        db = board.connect()
        lessons = [r[0] for r in db.execute("SELECT text FROM lessons")]
        db.close()
        self.assertTrue([text for text in lessons if "assumed_point_decided" in text], lessons)

    def test_an_answer_of_the_closing_phase_is_named_until_it_is_used(self):
        model = SavingModel(researchable=False)
        eng = self.engine(model)
        model.hooks[id(engine.ANSWER)] = lambda text: asking.answer(eng.run_id, [dict(
            point_id=next(p["id"] for p in asking.points(eng) if p["input"] == "saving"), text="It is 55 million.")])
        self.assertTrue(eng.run(self.QUESTION, tier="standard", minutes=60))
        waited = board_mcp.engine_wait({"job_id": "job-between1", "seconds": 1})
        self.assertIn(f'engine_answer(run_id="{eng.run_id}", answers=[])', waited["next"])
        self.assertTrue(waited["answer"])
        model.hooks.clear()
        self.assertTrue(self.engine(model, "job-between2").revise(eng.run_id))
        for job in ("job-between1", "job-between2"):
            self.assertNotIn("answers=[]", board_mcp.engine_wait({"job_id": job, "seconds": 1})["next"])

    def test_a_resumed_run_computes_the_case_again_only_for_a_new_answer(self):
        def stop(text):
            raise engine.EngineStopped("refused", "no more")

        def resume(run_id, **hooks):
            model = SavingModel(researchable=False)
            model.hooks = {id(getattr(engine, name, None) or getattr(engine.committee, name)): hook for name, hook in hooks.items()}
            eng = self.engine(model, "job-between2")
            return eng, model, eng.run(self.QUESTION, tier="standard", minutes=60, run_id=run_id)
        eng, _, answer = resume(None, DECISION=stop)
        self.assertIsNone(answer)
        old = eng.bodies("case_model")["Case model"]["text"]
        _, model, _ = resume(eng.run_id, DECISION=stop)
        self.assertEqual((model.told(engine.CASE), model.told(engine.RANK)), ([], []))      # nothing new was said: nothing is paid again
        point = next(p for p in asking.points(eng) if p["source"] == "open")
        self.assertEqual(asking.answer(eng.run_id, [dict(point_id=point["id"], text="It is 777 million.")])["answered"], [point["id"]])
        _, model, _ = resume(eng.run_id, CASE=stop)                                          # cut again before the new model is stored
        self.assertEqual(len(model.told(engine.CASE)), 1)
        eng, model, answer = resume(eng.run_id)
        self.assertTrue(answer)
        new = eng.bodies("case_model")["Case model"]["text"]
        self.assertNotEqual(new, old)
        self.assertEqual((len(model.told(engine.CASE)), len(model.told(engine.RANK))), (1, 3))
        self.assertEqual(eng.bodies("options")["Ranking"]["case"], new)
        self.assertIn(new, model.told(engine.committee.DECISION)[0])
        self.assertFalse(json.loads((self.db.parent / "runs" / f"memory-{eng.run_id}.json").read_text())["case_stale"])

    def test_the_owner_can_answer_what_the_closing_list_shows(self):
        model = SavingModel()
        eng = self.engine(model)

        def gap(text):                                   # a decisive need that ends as a gap, just before the list is built
            if not asking.points(eng, "listed"):
                need = board.handle("add_need", dict(run_id=eng.run_id, title="Clause 7", question="What does clause 7 of the lease say?", serves="s",
                                                     changes_if="c", decisive=True, value=0.9, uncertainty=0.9))["need_id"]
                db = board.connect()
                db.execute("UPDATE needs SET status='gap' WHERE id=?", (need,))
                db.commit()
                db.close()
                asking.supply(eng, dict(id=need, question="What does clause 7 of the lease say?"))
        model.hooks[id(engine.INTEGRATE)] = gap
        self.assertTrue(eng.run(self.QUESTION, tier="standard", minutes=60))
        told = model.told(engine.ANSWER)[0].split("OWNER POINTS")[-1].splitlines()[1:]
        shown = [line for line in told[:asking.CLOSING_LINES] if line.startswith("- ")]
        waited = board_mcp.engine_wait({"job_id": "job-between1", "seconds": 1})
        self.assertEqual(waited["cards"], [])
        listed = waited["open_points"]
        self.assertLessEqual(len(listed), 10)
        for line, point in zip(shown, listed):
            self.assertIn(point["text"], line)
        saving = next(p for p in listed if p["answers"])
        self.assertEqual([a[:3] for a in saving["answers"]], ["1. ", "2. "])
        clause = next(p for p in listed if "clause 7" in p["text"])
        self.assertLess(listed.index(clause), len(shown))
        self.assertIn("posture stays", [p["text"] for p in listed][len(shown):])           # an assumed point that the list did not show
        with mock.patch("subprocess.Popen") as popen:
            popen.return_value.pid = 0
            done = board_mcp.engine_answer({"run_id": eng.run_id, "answers": [dict(point_id=clause["id"], choice=1), dict(point_id=saving["id"], choice=2)]})
            self.assertEqual((done["answered"], len(done["refused"])), ([saving["id"]], 1))
            self.assertIn("own words", done["refused"][0])
            done = board_mcp.engine_answer({"run_id": eng.run_id, "answers": [dict(point_id=clause["id"], text="Either side may leave.")]})
        self.assertEqual((done["answered"], done["refused"]), ([clause["id"]], []))
        for tool in ("engine_wait", "engine_answer"):
            self.assertIn("open_points", board_mcp.TOOLS[tool][1])

    def test_an_answered_fact_is_no_longer_called_missing(self):
        reserve, clause = "How much cash is in reserve?", "What does clause 7 of the lease say?"
        eng = self.ran(SavingModel([reserve, clause], researchable=False))
        points = {p["text"]: p["id"] for p in asking.points(eng)}
        asking.answer(eng.run_id, [dict(point_id=points[reserve], text="Six months of costs.")])
        model = SavingModel()
        self.assertTrue(self.engine(model, "job-between2").revise(eng.run_id))
        case, written = model.told(engine.CASE)[0], model.told(engine.ANSWER)[0]
        record = (self.db.parent / "runs" / f"{eng.run_id}.record.md").read_text(encoding="utf-8")
        for text, mark in ((case, "Facts only the person has, not given:"), (written, "OWNER FACTS, not given:"),
                           (record, "Facts that only the owner has, not given:")):
            line = next(line for line in text.splitlines() if mark in line)
            self.assertEqual((reserve in line, clause in line), (False, True), line)


    def test_a_card_on_a_number_speaks_of_the_thing_and_of_what_follows(self):
        model = SavingModel(researchable=False)
        eng = self.engine(model)
        cards = []
        real = eng.save_state
        with mock.patch.object(eng, "save_state", side_effect=lambda **more: cards.extend(more.get("cards", [])) or real(**more)):
            eng.run(self.QUESTION, tier="standard", minutes=60)
        card = next(c for c in cards if "saving" in c["text"])
        self.assertEqual(card["text"], "Monthly saving of leaving")
        self.assertEqual(card["options"], [
            dict(label="above 45 million (assumed: 50)", leads_to="the advice as written"),
            dict(label="below 45 million", leads_to="the advice changes: Above zero leaving pays, below zero staying does.")])
        shown = board_mcp.engine_wait({"job_id": "job-between1", "seconds": 1})
        self.assertIn("2. below 45 million: the advice changes: Above zero leaving pays, below zero staying does.", str(shown["open_points"]))
        self.assertIn("- Monthly saving of leaving. Assumed: above 45 million", model.told(engine.ANSWER)[0])
        for text in (str(shown["open_points"]), asking.ledger(eng), model.told(engine.ANSWER)[0].split("OWNER POINTS")[-1].split("CASE MODEL")[0]):
            self.assertNotIn("saving: ", text)

    ASKED = "How much would we save each month by leaving?"

    def about_saving(self, eng):
        return [p for p in asking.open_points(eng.run_id) if "sav" in p["text"]]

    def test_one_figure_takes_one_line_and_none_after_its_answer(self):
        def stop(text):
            raise engine.EngineStopped("refused", "no more")
        for researchable, cut in ((True, False), (False, True)):    # both researched, answered after the finish; one a card, answered before a resume
            with self.subTest(researchable=researchable, cut=cut):
                model = SavingModel([self.ASKED], researchable=researchable, input="saving")
                eng = self.engine(model)
                if cut:
                    model.hooks[id(engine.committee.DECISION)] = stop
                eng.run(self.QUESTION, tier="standard", minutes=60)
                self.assertEqual([p["text"] for p in self.about_saving(eng)], [self.ASKED])
                if not cut:
                    self.assertEqual(len([line for line in model.points() if "45 million" in line]), 1, model.points())
                self.assertLessEqual(sum(p["rung"] == "owner" for p in asking.points(eng)), 1)          # one card at most
                asking.answer(eng.run_id, [dict(point_id=self.about_saving(eng)[0]["id"], text="52 million")])
                model = SavingModel(input="saving")
                again = self.engine(model, "job-between2")
                self.assertTrue(again.run(self.QUESTION, tier="standard", minutes=60, run_id=eng.run_id) if cut else again.revise(eng.run_id))
                self.assertEqual((model.points(), self.about_saving(again)), ([], []))
                self.assertEqual({p["status"] for p in asking.points(again) if p["input"] == "saving"}, {"answered", "withdrawn"})

    def test_an_older_case_model_is_not_used_once_the_new_one_is_impossible(self):
        def stop(text):
            raise engine.EngineStopped("refused", "no more")
        model = SavingModel(researchable=False)
        model.hooks[id(engine.committee.DECISION)] = stop
        eng = self.engine(model)
        self.assertIsNone(eng.run(self.QUESTION, tier="standard", minutes=60))
        fact = next(p for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=fact["id"], text="It is 777 million.")])
        model = SavingModel()
        model.CASE = dict(SavingModel.CASE, possible=False)
        model.hooks[id(engine.committee.DECISION)] = stop
        self.assertIsNone(self.engine(model).run(self.QUESTION, tier="standard", minutes=60, run_id=eng.run_id))
        self.assertGreaterEqual(len(model.told(engine.CASE)), 1)
        self.assertNotIn("45 million)", model.told(engine.committee.DECISION)[0])
        model = SavingModel()
        self.assertTrue(self.engine(model).run(self.QUESTION, tier="standard", minutes=60, run_id=eng.run_id))
        self.assertEqual(model.told(engine.CASE), [])                      # tried once for this answer, not on every resume
        self.assertEqual(model.points(), ["- Monthly saving of leaving. Not confirmed by you."])

    def test_a_model_that_the_calculator_refuses_replaces_an_older_one_and_only_then(self):
        eng = self.engine(SavingModel())
        eng.open(self.QUESTION, "standard", 60)
        eng.model.CASE = dict(SavingModel.CASE, formula="saving - rent - 77")
        self.assertEqual((eng.case_model(), eng.bodies("case_model")), ("", {}))
        eng.model.CASE = SavingModel.CASE
        self.assertIn("CASE MODEL", eng.case_model())
        eng.model.CASE = dict(SavingModel.CASE, formula="saving - rent - 77")
        eng.progress["case_stale"] = True
        self.assertEqual((eng.case_model(), eng.progress["case_stale"], asking._case(eng, "Case model")[1]), ("", False, {}))
        eng.model.seen.clear()
        self.assertEqual((eng.case_model(), eng.model.seen), ("", []))

    def test_a_case_model_whose_renewal_failed_is_not_used(self):
        eng = self.ran(SavingModel(researchable=False))
        fact = next(p for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=fact["id"], text="It is 777 million.")])
        model = SavingModel()

        def fail(text):
            raise engine.EngineError("bad reply")
        model.hooks[id(engine.CASE)] = fail
        self.assertTrue(self.engine(model, "job-between2").revise(eng.run_id))
        self.assertEqual(model.points(), ["- Monthly saving of leaving. Not confirmed by you."])

    def test_a_revision_that_could_not_be_written_is_not_started_again_at_once(self):
        def fail(text):
            raise engine.EngineError("bad reply")
        eng = self.ran(SavingModel(researchable=False))
        fact = next(p for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=fact["id"], text="It is 777 million.")])
        model = SavingModel()
        model.hooks[id(engine.ANSWER)] = fail
        self.assertIsNone(self.engine(model, "job-between2").revise(eng.run_id))
        told = board_mcp.engine_wait({"job_id": "job-between2", "seconds": 1})["next"]
        self.assertIn("Tell the owner that the text could not be written", told)
        self.assertIn("later, when they ask for it", told)
        self.assertNotIn("starts it again", told)
        with mock.patch("subprocess.Popen") as popen:
            popen.return_value.pid = 0
            self.assertIn("job_id", board_mcp.engine_answer({"run_id": eng.run_id, "answers": []}))

    def test_an_answer_that_could_not_be_written_is_written_by_the_way_its_text_names(self):
        def fail(text):
            raise engine.EngineError("bad reply")
        model = SavingModel()
        model.hooks[id(engine.ANSWER)] = fail
        eng = self.ran(model)
        waited = board_mcp.engine_wait({"job_id": "job-between1", "seconds": 1})
        self.assertIn("this is not the written answer", waited["answer"])
        self.assertIn("engine_answer with answers=[]", waited["answer"])
        self.assertNotIn("resume the run", waited["answer"])
        self.assertIn(f'engine_answer(run_id="{eng.run_id}", answers=[])', waited["next"])
        with mock.patch("subprocess.Popen") as popen:
            popen.return_value.pid = 0
            self.assertIn("job_id", board_mcp.engine_answer({"run_id": eng.run_id, "answers": []}))
            self.assertIn("--revise", popen.call_args.args[0])
        eng.lock_path(eng.run_id).unlink()
        model.hooks.clear()
        self.assertTrue(self.engine(model, "job-between2").revise(eng.run_id))
        waited = board_mcp.engine_wait({"job_id": "job-between2", "seconds": 1})
        self.assertNotIn("not the written answer", waited["answer"])
        self.assertNotIn("answers=[]", waited["next"])

    def test_a_run_from_before_the_desk_pays_for_no_draft(self):
        def stop(text):
            raise engine.EngineStopped("refused", "no more")
        model = SavingModel()
        model.hooks[id(engine.NEEDS)] = stop
        eng = self.engine(model)
        self.assertIsNone(eng.run(self.QUESTION, tier="standard", minutes=60))
        db = board.connect()
        row = db.execute("SELECT id, body FROM analyses WHERE run=? AND kind='scout' ORDER BY id LIMIT 1", (eng.run_id,)).fetchone()
        frame = json.loads(row["body"])
        del frame["owner_said"]
        db.execute("UPDATE analyses SET body=? WHERE id=?", (json.dumps(frame), row["id"]))
        db.commit()
        db.close()
        model = SavingModel()
        again = self.engine(model, "job-between2")
        self.assertTrue(again.run(self.QUESTION, tier="standard", minutes=60, run_id=eng.run_id))
        self.assertEqual((len(model.told(engine.CASE)), list(again.bodies("case_model"))), (1, ["Case model"]))


class RunTests(EngineCase):
    def test_a_whole_run_asks_the_gate_once_and_goes_on(self):
        model = FakeModel()
        eng = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000002")
        real, seen = model.reply, []
        sharpen = dict(real(engine.SHARPEN, "", 0), owner_facts=["How much cash is in reserve?"])
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: seen.append(schema) or (sharpen if schema is engine.SHARPEN else real(schema, task, n))):
            answer = eng.run("Will there be a war between Iran and the US?", tier="deep", minutes=60)
        self.assertTrue(answer)
        self.assertEqual(seen.count(asking.GATE), 1)
        self.assertEqual([(p["status"], p["rung"]) for p in asking.points(eng) if p["source"] == "open"], [("assumed", "late")])
        record = (Path(self.tmp.name) / "runs" / f"{eng.run_id}.record.md").read_text(encoding="utf-8")
        self.assertIn("## What was asked, assumed and settled", record)
        self.assertEqual([(p["text"], p["status"], p["rung"]) for p in asking.points(eng) if p["source"] == "red_team"], [("posture stays", "assumed", "not_owner")])
        self.assertEqual(seen.count(engine.committee.DECISION), 2)          # the chair gave no sign, so it is asked once more
        self.assertIn("unsigned", eng.bodies("decision")["Decision of the meeting"])



class AnswerTests(DeskCase):
    def card(self, eng, needs=()):
        return board.handle("point", dict(run_id=eng.run_id, kind="goal", text="Does the owner want to keep the shop at all?", needs=list(needs),
                                          source="open", status="asked", rung="owner", options=TWO))["point_id"]

    def test_an_answer_is_written_to_the_inbox_and_a_wrong_one_is_refused(self):
        eng = self.start()
        card = self.card(eng)
        other = board.handle("start", dict(question="Another question?", resolution="r", tier="quick"))["run_id"]
        foreign = board.handle("point", dict(run_id=other, kind="goal", text="Sell or hold?", needs=[], source="open"))["point_id"]
        done = asking.answer(eng.run_id, [dict(point_id=card, choice=2), dict(point_id=foreign, text="hold"), dict(point_id=card, choice=3), dict(point_id=card)])
        self.assertEqual(done, dict(answered=[card], refused=[f"point {foreign}: not a point of this run", f"point {card}: choice must be 1 to 2",
                                                              f"point {card}: give choice or text"]))
        self.assertEqual([p.name for p in eng.inbox().iterdir()], [f"answer-{card}-1.md"])
        self.assertEqual((eng.inbox() / f"answer-{card}-1.md").read_text(encoding="utf-8"), "Does the owner want to keep the shop at all?\nThe owner's answer: exit\n")
        asking.answer(eng.run_id, [dict(point_id=card, text="Keep it, but only until March.")])
        point = asking.points(eng, "answered")[0]
        self.assertEqual((point["answer"], point["rung"]), ("Keep it, but only until March.", "owner"))
        self.assertIn(f"answer-{card}-2.md", [p.name for p in eng.inbox().iterdir()])

    def test_an_answer_reaches_only_the_needs_it_names_and_never_a_search(self):
        eng = self.start()
        eng.model = FakeModel()
        named, untouched = self.need("cost"), self.need("notice")
        asking.answer(eng.run_id, [dict(point_id=self.card(eng, [named["id"]]), choice=2)])
        searches = web_mcp.search_web.call_count + web_mcp.fetch.call_count
        eng.read_inbox()
        self.assertEqual((asking.apply(eng), asking.apply(eng)), ([named["id"]], []))           # an answer is applied once
        self.assertEqual(web_mcp.search_web.call_count + web_mcp.fetch.call_count, searches)
        db = board.connect()
        judged = {r[0] for r in db.execute("SELECT need FROM verdicts WHERE run=?", (eng.run_id,))}
        leads = db.execute("SELECT COUNT(*) FROM leads WHERE run=? AND need=? AND text NOT LIKE 'REWORK:%'", (eng.run_id, named["id"])).fetchone()[0]
        db.close()
        self.assertIn(named["id"], judged)
        self.assertNotIn(untouched["id"], judged)
        self.assertEqual(leads, 0)                                                              # a lead would be researched on the web
        self.assertNotIn("cost [", eng.digest(public=True))                                    # the verdict heard the owner
        self.assertNotIn("## cost [", eng.board_text(public=True))
        self.assertIn("## cost [", eng.board_text())
        eng.save_state()
        memory = json.loads((Path(eng.state_dir) / f"memory-{eng.run_id}.json").read_text(encoding="utf-8"))
        self.assertEqual(len(memory["answers_applied"]), 1)
        real = eng.b
        review = dict(findings=[dict(need_id=named["id"], verdict="request_changes", issues=["thin"])])
        with mock.patch.object(eng, "b", side_effect=lambda action, **r: review if action == "review" else real(action, **r)):
            self.assertEqual(eng.supervise(), 0)                             # public rows would replace the verdict that heard the owner

    def test_a_short_answer_is_stored_by_code_and_changes_the_verdict_without_extraction(self):
        eng = self.start()
        named = self.need("cost")
        card = self.card(eng, [named["id"]])
        asked, real = [], eng.model.reply

        def reply(schema, task, n):
            out = real(schema, task, n)
            return dict(out, verdict="heard") if schema is engine.VERDICT and "exit" in asked[-1][1] else out

        def ask(tier, task, schema, context=""):
            asked.append((schema, context))
            return FakeModel.ask(eng.model, tier, task, schema, context)
        with mock.patch.object(eng.model, "reply", side_effect=reply), mock.patch.object(eng.model, "ask", side_effect=ask):
            for words, number in (("exit", 1), ("stay", 2)):
                asking.answer(eng.run_id, [dict(point_id=card, text=words)])
                eng.read_inbox()
                eng.read_inbox()
                self.assertEqual(asking.apply(eng), [named["id"]])
                self.assertIn(f'The owner answered (answer {number}): "{words}"', asked[-1][1])
        self.assertNotIn(engine.EXTRACT, [schema for schema, _ in asked])
        self.assertEqual([schema for schema, _ in asked], [engine.VERDICT] * 2)       # nothing else was paid for
        db = board.connect()
        verdicts = [r[0] for r in db.execute("SELECT verdict FROM verdicts WHERE need=? ORDER BY id", (named["id"],))]
        rows = db.execute("SELECT need, claim, url, rung, reliability, credibility FROM evidence WHERE run=? ORDER BY rowid", (eng.run_id,)).fetchall()
        holder = db.execute("SELECT id, title, status FROM needs WHERE run=? AND title LIKE 'Owner material%' AND kind='need'", (eng.run_id,)).fetchall()
        db.close()
        self.assertEqual(verdicts[0], "heard")
        self.assertEqual([(r["need"], r["url"], r["rung"], r["reliability"], r["credibility"]) for r in rows],
                         [(holder[0]["id"], f"owner://answer-{card}-{n}.md", 4, "A", "2") for n in (1, 2)])
        self.assertEqual(rows[0]["claim"], 'Asked: "Does the owner want to keep the shop at all?". The owner answered (answer 1): "exit"')
        self.assertEqual((len(holder), holder[0]["status"]), (1, "answered"))
        for public in (eng.board_text(public=True), eng.digest(public=True)):
            self.assertNotIn("exit", public)
        self.assertIn('(answer 1): "exit"', eng.board_text())

    def test_a_long_answer_is_kept_whole(self):
        eng = self.start()
        words = "x" * 1990 + " the end"
        asking.answer(eng.run_id, [dict(point_id=self.card(eng), text=words)])
        eng.read_inbox()
        db = board.connect()
        claims = "".join(r[0] for r in db.execute("SELECT claim FROM evidence WHERE run=? ORDER BY rowid", (eng.run_id,)))
        db.close()
        self.assertIn(words, claims)
        self.assertIn(words[-20:], eng.board_text())                          # the writer's board does not cut the owner off

    def test_a_split_answer_that_stopped_half_way_is_completed_on_the_next_read(self):
        eng = self.start()
        named = self.need("cost")
        card = self.card(eng, [named["id"]])
        words = "x" * 1990 + " the end"
        asking.answer(eng.run_id, [dict(point_id=card, text=words)])
        real, stored = eng.b, []

        def once(action, **r):
            if action == "evidence":
                stored.append(1)
                if len(stored) == 2:
                    raise ValueError("disk")
            return real(action, **r)
        with mock.patch.object(eng, "b", side_effect=once):
            eng.read_inbox()
            self.assertEqual(asking.apply(eng), [])                          # half an answer is not judged
        eng.read_inbox()
        db = board.connect()
        claims = [r[0] for r in db.execute("SELECT claim FROM evidence WHERE run=? ORDER BY rowid", (eng.run_id,))]
        db.close()
        self.assertEqual(len(claims), 2)
        self.assertIn(words, "".join(claims))
        self.assertEqual(asking.apply(eng), [named["id"]])

    def test_only_the_needs_that_failed_are_retried_and_once(self):
        eng = self.start()
        good, bad = self.need("cost"), self.need("notice period")
        db = board.connect()
        db.execute("UPDATE needs SET question='What is the notice period?', status='answered', answer='old', reworks=1, expectation='e' WHERE id=?", (bad["id"],))
        db.commit()
        card = self.card(eng, [good["id"], bad["id"]])
        asking.answer(eng.run_id, [dict(point_id=card, choice=2)])
        eng.read_inbox()
        calls = []

        def ask(tier, task, schema, context=""):
            calls.append("notice" if "notice period?" in context else "cost")
            if calls[-1] == "notice":
                raise engine.EngineError("no reply")
            return FakeModel.ask(eng.model, tier, task, schema, context)
        with mock.patch.object(eng.model, "ask", side_effect=ask):
            for _ in range(4):
                asking.apply(eng)
        self.assertEqual((sorted(calls), eng.progress["answers_applied"]), (["cost", "notice", "notice"], []))
        self.assertEqual(eng._need_state(bad["id"])["answer"].count("[the review rework was not finished]"), 1)
        eng.save_state()                                                    # the next start tries the failed need only
        eng.release()
        again = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        again.resume(eng.run_id)
        self.assertEqual(asking.apply(again), [bad["id"]])
        self.assertEqual(again.progress["answers_applied"], [f"answer-{card}-1.md"])
        db.close()

    def test_an_answer_without_its_row_reopens_nothing_and_is_read_again(self):
        eng = self.start()
        named = self.need("cost")
        card = self.card(eng, [named["id"]])
        asking.answer(eng.run_id, [dict(point_id=card, choice=2)])
        real = eng.b

        def refuse(action, **r):
            if action == "evidence":
                raise ValueError("refused")
            return real(action, **r)
        with mock.patch.object(eng, "b", side_effect=refuse):
            eng._safe(eng.read_inbox)
        self.assertEqual(asking.apply(eng), [])
        self.assertEqual((eng.progress["answers_applied"], eng._need_state(named["id"])["reworks"]), ([], 0))
        self.assertIn(f"answer-{card}-1.md", eng.errors[-1])
        eng.read_inbox()
        self.assertEqual(asking.apply(eng), [named["id"]])

    def test_an_answer_reopens_a_need_that_the_review_already_reworked_and_so_does_a_second(self):
        eng = self.start()
        named = self.need("cost")
        db = board.connect()
        db.execute("UPDATE runs SET tier='quick' WHERE id=?", (eng.run_id,))              # one rework, and the review has used it
        db.execute("UPDATE needs SET status='answered', answer='a', reworks=1, expectation='e' WHERE id=?", (named["id"],))
        db.commit()
        board.handle("evidence", dict(run_id=eng.run_id, need_id=named["id"], claim="Clause 7 ends the lease early", url="https://x.example.org/l",
                                      origin="Lease", rung=1, reliability="A", credibility="1", opened=True))     # an answered need has its own
        eng.model = FakeModel()
        card = self.card(eng, [named["id"]])
        for choice, judged in ((1, 1), (2, 2)):
            asking.answer(eng.run_id, [dict(point_id=card, choice=choice)])
            eng.read_inbox()
            self.assertEqual(asking.apply(eng), [named["id"]])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM verdicts WHERE need=?", (named["id"],)).fetchone()[0], judged)
        self.assertEqual(eng._need_state(named["id"])["reworks"], 1)                      # the owner's answers are not counted
        db.close()

    def test_an_answer_whose_need_was_not_reopened_is_applied_by_a_later_call(self):
        eng = self.start()
        eng.model = FakeModel()
        named = self.need("cost")
        card = self.card(eng, [named["id"]])
        asking.answer(eng.run_id, [dict(point_id=card, choice=2)])
        eng.read_inbox()
        real, asked = eng.b, []
        refuse = lambda action, **r: asked.append(1) or dict(reopened=False, refused="not now") if action == "rework" else real(action, **r)
        with mock.patch.object(eng, "b", side_effect=refuse):
            self.assertEqual(asking.apply(eng), [])
        self.assertEqual((len(asked), eng.progress["answers_applied"]), (1, []))          # not marked, and not tried twice in one call
        self.assertEqual(asking.apply(eng), [named["id"]])
        self.assertEqual(eng.progress["answers_applied"], [f"answer-{card}-1.md"])

    def gap(self, decisive):
        """A need that ended as a gap with no evidence of its own, and an answer of the owner that names it, read but not applied."""
        eng = self.start()
        eng.model = FakeModel()
        named = self.need("cost")
        db = board.connect()
        db.execute("UPDATE needs SET decisive=? WHERE id=?", (decisive, named["id"]))
        db.commit()
        db.close()
        named["decisive"] = decisive
        eng.force_gap(named, "analyst-a", {}, dict(run_id=eng.run_id, need_id=named["id"], owner="analyst-a", answer="Not reached", verdict="not reached",
                                                   confidence="low", timeout=dict.fromkeys(board.TIMEOUT_FIELDS, "not reached")))
        if decisive:                                                        # its gap waited for a second opinion
            eng.b("settle", run_id=eng.run_id, need_id=named["id"])
        self.assertEqual(eng._need_state(named["id"])["status"], "gap")
        return eng, named["id"]

    def read_answer(self, eng, need_id):
        asking.answer(eng.run_id, [dict(point_id=self.card(eng, [need_id]), choice=2)])
        eng.read_inbox()

    def test_the_owners_answer_closes_a_gap_that_has_no_evidence_of_its_own(self):
        for decisive in (0, 1):
            eng, need_id = self.gap(decisive)
            self.read_answer(eng, need_id)
            refused = board.handle("close", dict(run_id=eng.run_id, need_id=need_id, status="answered", owner="analyst-a", answer="a",
                                                 confidence="low", timeout=dict.fromkeys(board.TIMEOUT_FIELDS, "x")))
            self.assertIn("No opened or computed evidence", refused["rejected"][0])          # without the flag, as before
            self.assertEqual(asking.apply(eng), [need_id])
            self.assertEqual(eng._need_state(need_id)["status"], "answered")

    def test_a_failed_or_rejected_verdict_keeps_the_old_one_and_the_answer_for_later(self):
        eng, need_id = self.gap(1)
        self.read_answer(eng, need_id)
        db = board.connect()                                         # too weak for a decisive need: the board refuses the new verdict
        db.execute("UPDATE evidence SET rung=6 WHERE run=? AND url LIKE 'owner://%'", (eng.run_id,))
        db.commit()
        db.close()
        old = eng._need_state(need_id)["answer"]
        real = eng.model.reply

        def down(schema, task, n):
            if schema is engine.VERDICT:
                raise engine.EngineError("no reply")
            return real(schema, task, n)
        for failure in (mock.patch.object(eng.model, "reply", side_effect=down), mock.patch.object(eng, "note_error", wraps=eng.note_error)):
            with failure:
                self.assertEqual(asking.apply(eng), [])
            state = eng._need_state(need_id)
            self.assertEqual((state["status"], eng.progress["answers_applied"]), ("gap", []))
            self.assertTrue(state["answer"].startswith(old))
        self.assertIn("decisive need needs", eng.errors[-1])
        db = board.connect()
        db.execute("UPDATE evidence SET rung=2 WHERE run=? AND url LIKE 'owner://%'", (eng.run_id,))
        db.commit()
        db.close()
        eng.answer_tries.clear()                                     # one retry in a process: a third try is the next start's
        self.assertEqual(asking.apply(eng), [need_id])
        self.assertEqual((eng._need_state(need_id)["status"], len(eng.progress["answers_applied"])), ("answered", 1))

    def test_a_revision_searches_for_no_dispute_whatever_the_guards_say(self):
        eng = self.start()
        eng.progress["revision"] = True
        against = dict(a=[dict(sender="b", searches=["what would settle it"], would_settle="a figure")])
        with mock.patch.object(eng, "probe") as probe:
            self.assertEqual(engine.committee.settle(eng, against, {}), {})
        probe.assert_not_called()


class BlindAnswerTests(DeskCase):
    BLIND = dict(answer="Leave before March.", stance=-2, probability=0.7, because="comparable shops cost less.", differs_if="the landlord drops the rent.")
    REASON = "an independent reading of the evidence came out on the other side"

    def test_a_blind_answer_that_differs_reaches_the_chair_and_limits_the_size(self):
        eng = self.start(field="geopolitics")
        room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
        with mock.patch.object(eng.model, "ask", return_value=self.BLIND) as ask:
            blind = eng.challenger("CASE MODEL, computed\n")
            self.assertEqual(eng.challenger(), blind)
        self.assertEqual(ask.call_count, 1)
        self.assertNotIn("PAPERS", ask.call_args.args[3])
        rival = engine.committee.rival(room, blind)
        self.assertTrue(rival.startswith("BLIND ANSWER, written from the whole evidence without the team's papers: Leave before March."))
        self.assertEqual(engine.committee.rival(room, dict(self.BLIND, stance=1, probability=0.3)), "")
        vote = dict(room["vote"], split=False, stops={}, rival=True)
        self.assertEqual(engine.committee.limit(dict(size="large", has_edge=True), vote)["size_limited_by"], [self.REASON])
        with mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            engine.committee.decide(eng, room, None, None, None, rival=rival)
        self.assertIn("BLIND ANSWER", ask.call_args.args[3])
        with mock.patch.object(eng, "probe", return_value=(None, [])), mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            eng.red_team("The shop should stay.", rival=True)
        self.assertIn(engine.RIVAL_NOTE, ask.call_args_list[0].args[3])
        self.assertNotIn("Leave before March", ask.call_args_list[0].args[3])

    def test_the_side_is_read_from_whatever_a_weak_model_gives(self):
        room = dict(vote=dict(stances={"a": 1, "b": 1, "c": -1}, median=0.3))
        differs = lambda **given: bool(engine.committee.rival(room, dict(self.BLIND, **given)))
        self.assertEqual([differs(stance=9, probability=None), differs(stance=9, probability=7.0), differs(stance=-9, probability=None),
                          differs(stance=0, probability=0.3), differs(stance=1, probability=0.9)], [False, False, True, True, True])
        short = {k: v for k, v in self.BLIND.items() if k != "probability"}
        self.assertTrue(engine.committee.rival(room, short))
        self.assertTrue(engine.committee.rival(dict(vote=dict(room["vote"], median=None)), dict(self.BLIND, stance=-1)))
        eng = self.start()
        with mock.patch.object(eng.model, "ask", return_value=dict(self.BLIND, answer="  ")):
            self.assertIsNone(eng.challenger())
        self.assertEqual(eng.bodies("challenger"), {})

    def test_a_gap_of_exactly_the_split_counts_whatever_the_rounding(self):
        room = dict(vote=dict(stances={"a": 1}, median=0.4))        # 0.7 - 0.4 is 0.29999999999999993
        self.assertTrue(engine.committee.rival(room, dict(self.BLIND, stance=1, probability=0.7)))
        vote = engine.committee.tally(dict(a=dict(stance=1, probability=0.7), b=dict(stance=1, probability=0.4)), {})
        self.assertTrue(vote["split"])

    def test_a_run_without_a_meeting_asks_for_no_blind_answer(self):
        with mock.patch.object(engine.committee, "meet", return_value=None):
            eng, answer, calls = self.run_it(self.marked())
        self.assertTrue(answer)
        self.assertEqual(self.told(calls, engine.CHALLENGER), [])

    def test_the_blind_answer_reads_no_ruling_on_a_need_of_the_meeting(self):
        eng = self.start()
        for title, word in (("Disputes inside the team: what would settle them", "quokka"), ("Red team: evidence against the leading conclusion", "wombat"),
                            ("Price of the lease", "zebra")):
            need = board.handle("add_need", dict(run_id=eng.run_id, title=title, question="q", serves="s", changes_if="c",
                                                 decisive=False, value=0.5, uncertainty=0.5))["need_id"]
            note = f"Independent analysts differ: {word} " + "long " * 60        # the ruling's title is the note, cut short
            db = board.connect(str(self.db))
            with db:
                db.execute("INSERT INTO links(run,source,target,relation,note) VALUES(?,?,?,'contradicts',?)", (eng.run_id, need, need, note))
            db.close()
            eng.b("analysis", run_id=eng.run_id, kind="cross_examination", title=note[:200], body=dict(resolution=f"{word} ruling"))
        blind = eng.board_text(blind=True)
        self.assertEqual([word in blind for word in ("quokka", "wombat", "zebra")], [False, False, True])
        self.assertIn("quokka", eng.board_text())

    def marked(self):
        """A model whose blind answer differs from the team; "quokka" marks what only the team has said."""
        blind = dict(self.BLIND, answer="Leave before March, zanzibar.")

        class Marked(FakeModel):
            def reply(self, schema, task, n):
                if schema is engine.CHALLENGER:
                    return blind
                reply = super().reply(schema, task, n)
                for of, key in ((engine.committee.PAPER, "position"), (engine.committee.OBJECTION, "would_settle"),
                                (engine.committee.DECISION, "decision"), (engine.REDTEAM, "weakest_assumption"), (engine.REDVERDICT, "verdict")):
                    if schema is of:
                        reply = dict(reply, **{key: "quokka " + reply[key]})
                return reply
        return Marked()

    def run_it(self, model, **more):
        eng = engine.Engine(model, path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(model, "ask", wraps=model.ask) as ask:
            answer = eng.run("Stay or leave?", tier="standard", minutes=60, **more)
        return eng, answer, ask.call_args_list

    def told(self, calls, schema):
        return [str(c.args[3]) for c in calls if c.args[2] is schema]

    def check_the_rival_arrived(self, eng, calls):
        chair, writer = self.told(calls, engine.committee.DECISION), self.told(calls, engine.ANSWER)
        line = ("BLIND ANSWER, written from the whole evidence without the team's papers: Leave before March, zanzibar. "
                "Because: comparable shops cost less. It would change if: the landlord drops the rent.\n")
        self.assertIn(line, chair[0])
        self.assertIn(line, writer[0])
        decision = eng.bodies("decision")["Decision of the meeting"]
        self.assertIn(self.REASON, decision["size_limited_by"])
        self.assertIs(decision["vote"]["rival"], True)

    def test_a_whole_run_puts_the_difference_to_the_chair_and_a_revision_reads_it_back(self):
        eng, _, calls = self.run_it(self.marked())
        self.check_the_rival_arrived(eng, calls)
        attack = self.told(calls, engine.REDTEAM)[0]
        self.assertIn(engine.RIVAL_NOTE, attack)
        self.assertEqual(len(self.told(calls, engine.CHALLENGER)), 1)
        # the blind answer was made with the owner's intent: its words stay with the steps that write no web query
        may = (engine.committee.DECISION, engine.ANSWER, engine.EDITS, engine.REVIEW)
        self.assertEqual([c.args[1][:80] for c in calls if c.args[2] not in may and "zanzibar" in str((c.args[1], *c.args[3:]))], [])
        self.assertNotIn("zanzibar", str(web_mcp.search_web.call_args_list) + eng.board_text(public=True) + eng.digest(public=True)
                         + eng.board_text(120000))

        model = self.marked()
        again = engine.Engine(model, path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(model, "ask", wraps=model.ask) as ask:
            self.assertTrue(again.revise(eng.run_id))
        self.assertEqual(self.told(ask.call_args_list, engine.CHALLENGER), [])
        self.check_the_rival_arrived(again, ask.call_args_list)

        # asked anew on a board that holds everything the team said, the blind answer still sees none of it
        db = board.connect(str(self.db))
        marked = db.execute("UPDATE needs SET answer='quokka answer' WHERE run=? AND (title LIKE 'Disputes inside%' OR title LIKE 'Red team:%')",
                            (eng.run_id,)).rowcount
        db.execute("DELETE FROM analyses WHERE run=? AND kind='challenger'", (eng.run_id,))
        db.commit()
        db.close()
        self.assertGreaterEqual(marked, 2)
        for kind in ("position", "objection", "decision", "red_team"):
            self.assertIn("quokka", str(again.bodies(kind)), kind)
        with mock.patch.object(again.model, "ask", return_value=self.BLIND) as ask:
            again.challenger()
        self.assertNotIn("quokka", ask.call_args.args[3])
        self.assertIn("Further evidence", ask.call_args.args[3])

    def test_a_resumed_run_reads_the_blind_answer_back(self):
        eng, answer, _ = self.run_it(self.stopping(engine.committee.DECISION, engine.EngineStopped("refused", "no more")))
        self.assertIsNone(answer)
        again, answer, calls = self.run_it(self.marked(), run_id=eng.run_id)
        self.assertTrue(answer)
        self.assertEqual(self.told(calls, engine.CHALLENGER), [])
        self.check_the_rival_arrived(again, calls)

    def stopping(self, schema, error):
        model = self.marked()
        real = model.reply

        def reply(of, task, n):
            if of is schema:
                raise error
            return real(of, task, n)
        model.reply = reply
        return model

    def test_a_failed_call_leaves_a_run_without_a_rival(self):
        eng, answer, calls = self.run_it(self.stopping(engine.CHALLENGER, engine.EngineError("bad reply")))
        self.assertTrue(answer)
        self.assertNotIn("BLIND ANSWER", " ".join(self.told(calls, engine.committee.DECISION) + self.told(calls, engine.ANSWER)))
        self.assertNotIn(engine.RIVAL_NOTE, self.told(calls, engine.REDTEAM)[0])
        self.assertNotIn(self.REASON, eng.bodies("decision")["Decision of the meeting"]["size_limited_by"])
        model = self.marked()
        again = engine.Engine(model, path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(model, "ask", wraps=model.ask) as ask:
            self.assertTrue(again.revise(eng.run_id))
        self.assertEqual(self.told(ask.call_args_list, engine.CHALLENGER), [])
        self.assertNotIn("BLIND ANSWER", " ".join(self.told(ask.call_args_list, engine.committee.DECISION)))


class RevisionTests(EngineCase):
    def test_an_answer_given_in_the_last_round_reaches_the_answer_of_the_same_run(self):
        runs = Path(self.tmp.name) / "runs"
        eng = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test000009")
        gate, seen = asking.gate, []

        def last_round(eng):
            done = gate(eng)
            card = board.handle("point", dict(run_id=eng.run_id, kind="goal", text="Does the owner want to keep the shop at all?", needs=[],
                                              source="open", status="asked", rung="owner", options=TWO))["point_id"]
            asking.answer(eng.run_id, [dict(point_id=card, text="Six months at most.")])
            eng.deadline_passed = lambda: True                       # no further round comes
            return done
        real = eng.model.ask
        with mock.patch.object(asking, "gate", side_effect=last_round), \
                mock.patch.object(eng.model, "ask", side_effect=lambda tier, task, schema, context="": seen.append((schema, context)) or real(tier, task, schema, context)):
            eng.run("Will there be a war between Iran and the US?", tier="standard", minutes=60)
        self.assertEqual(len(eng.progress["answers_applied"]), 1)
        self.assertIn("Six months at most.", next(context for schema, context in seen if schema is engine.ANSWER))
        self.assertFalse(board_mcp._answer_waits(runs, eng.run_id))         # nothing is left for a revision

    def test_a_late_answer_rewrites_the_answer_without_new_research(self):
        model = FakeModel()
        eng = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000003")
        real = model.reply
        sharpen = dict(real(engine.SHARPEN, "", 0), owner_facts=["How much cash is in reserve?"])
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: sharpen if schema is engine.SHARPEN else real(schema, task, n)):
            eng.run("Will there be a war between Iran and the US?", tier="deep", minutes=60)
        point = next(p["id"] for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=point, text="Six months of costs.")])
        seen, searches = [], web_mcp.search_web.call_count + web_mcp.fetch.call_count
        again = engine.Engine(model=model, state_dir=Path(self.tmp.name) / "runs", job_id="job-test000004")
        with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: seen.append(schema) or real(schema, task, n)):
            self.assertTrue(again.revise(eng.run_id))
        for schema in (engine.PLAN, engine.NEEDS, engine.FORECAST, engine.REDTEAM, engine.committee.PAPER):
            self.assertNotIn(schema, seen)
        for schema in (engine.CASE, engine.committee.DECISION, engine.ANSWER):
            self.assertIn(schema, seen)
        self.assertEqual(seen.count(engine.committee.DECISION), 2)          # the register reaches the chair in a revision too
        self.assertEqual(asking.points(again, "asked") + asking.points(again, "raised"), [])
        self.assertEqual(web_mcp.search_web.call_count + web_mcp.fetch.call_count, searches)
        db = board.connect()
        forecasts = db.execute("SELECT COUNT(*) FROM forecasts WHERE run=?", (eng.run_id,)).fetchone()[0]
        status = db.execute("SELECT status FROM runs WHERE id=?", (eng.run_id,)).fetchone()[0]
        db.close()
        self.assertEqual((forecasts, status), (1, "finished"))
        self.assertEqual(asking.points(again, "answered")[0]["answer"], "Six months of costs.")
        self.assertEqual(json.loads((Path(self.tmp.name) / "runs" / "job-test000004.engine.json").read_text())["phase"], "done")

    def test_a_revision_that_stops_at_the_writer_keeps_the_earlier_answer_and_frees_the_run(self):
        runs = Path(self.tmp.name) / "runs"
        eng = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test000005")
        eng.run("Will there be a war between Iran and the US?", tier="quick", minutes=20)
        written = (runs / f"{eng.run_id}.answer.md").read_text(encoding="utf-8")
        model = FakeModel()
        real = model.reply
        for n, failure in enumerate((engine.EngineStopped("refused", "no more"), engine.EngineError("bad reply"))):
            def reply(schema, task, count):
                if schema is engine.ANSWER:
                    raise failure
                return real(schema, task, count)
            again = engine.Engine(model, state_dir=runs, job_id=f"job-test00000{6 + n}")
            with mock.patch.object(model, "reply", side_effect=reply):
                self.assertIsNone(again.revise(eng.run_id))
            self.assertEqual((runs / f"{eng.run_id}.answer.md").read_text(encoding="utf-8"), written)
            self.assertFalse(again.lock_path(eng.run_id).exists())
            self.assertIsNone(engine.interrupted(runs))

    def test_a_late_answer_reaches_a_run_whose_map_is_full(self):
        runs, model = Path(self.tmp.name) / "runs", FakeModel()
        eng = engine.Engine(model, state_dir=runs, job_id="job-test000008")
        eng.run("Will there be a war between Iran and the US?", tier="quick", minutes=20)
        db = board.connect()
        named = db.execute("SELECT id FROM needs WHERE run=? AND kind='need' AND status='answered'", (eng.run_id,)).fetchone()[0]
        db.execute("UPDATE runs SET status='open' WHERE id=?", (eng.run_id,))
        db.commit()
        for i in range(board.TIERS["quick"]["needs"]):                       # fill the map to the tier's cap
            try:
                filler = board.handle("add_need", dict(run_id=eng.run_id, title=f"filler {i}", question="q", serves="s", changes_if="c",
                                                       decisive=False, value=0.1, uncertainty=0.1))["need_id"]
            except ValueError:
                break
            board.handle("drop", dict(run_id=eng.run_id, need_id=filler, reason="filler"))
        verdicts = lambda: db.execute("SELECT COUNT(*) FROM verdicts WHERE need=?", (named,)).fetchone()[0]
        before = verdicts()
        point = board.handle("point", dict(run_id=eng.run_id, kind="goal", text="Keep the shop?", needs=[named], source="open",
                                           status="assumed", options=TWO))["point_id"]
        asking.answer(eng.run_id, [dict(point_id=point, choice=2)])
        again = engine.Engine(model, state_dir=runs, job_id="job-test000009")
        self.assertTrue(again.revise(eng.run_id))
        rows = db.execute("SELECT COUNT(*) FROM evidence WHERE run=? AND url=?", (eng.run_id, f"owner://answer-{point}-1.md")).fetchone()[0]
        self.assertEqual((rows, verdicts()), (1, before + 1))
        db.close()

    def test_a_revision_that_crashes_is_saved_as_failed_and_frees_the_run(self):
        runs = Path(self.tmp.name) / "runs"
        eng = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test00000a")
        eng.run("Will there be a war between Iran and the US?", tier="quick", minutes=20)
        again = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test00000b")
        with mock.patch.object(asking, "apply", side_effect=KeyError("boom")), self.assertRaises(KeyError):
            again.revise(eng.run_id)
        state = json.loads((runs / "job-test00000b.engine.json").read_text(encoding="utf-8"))
        self.assertEqual((state["phase"], state["message"]), ("failed", "KeyError: 'boom'"))
        self.assertFalse(again.lock_path(eng.run_id).exists())

    def test_a_crash_before_the_memory_is_loaded_keeps_the_memory_file(self):
        runs = Path(self.tmp.name) / "runs"
        eng = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test00000c")
        eng.run("Will there be a war between Iran and the US?", tier="quick", minutes=20)
        memory = runs / f"memory-{eng.run_id}.json"
        before = memory.read_text(encoding="utf-8")
        again = engine.Engine(FakeModel(), state_dir=runs, job_id="job-test00000d")
        with mock.patch.object(again, "past_lessons", side_effect=KeyError("boom")), self.assertRaises(KeyError):
            again.revise(eng.run_id)
        self.assertEqual(memory.read_text(encoding="utf-8"), before)
        self.assertFalse(again.lock_path(eng.run_id).exists())

    def test_a_run_that_never_finished_is_not_revised(self):
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        eng.open("The rent is 45 million a month. Stay or leave?", "standard", 60)
        eng.release()
        deadline = board.handle("status", dict(run_id=eng.run_id))["deadline"]
        with self.assertRaisesRegex(engine.EngineError, "only a run that has finished can be revised"):
            engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name).revise(eng.run_id)
        self.assertEqual(board.handle("status", dict(run_id=eng.run_id))["deadline"], deadline)      # nothing was reopened or extended

    def test_an_interrupted_revision_is_not_resumed_as_research(self):
        runs = Path(self.tmp.name) / "runs"
        runs.mkdir()
        (runs / "job-rev0000001.engine.json").write_text(json.dumps(dict(phase="revising", revision=True, run_id="run-0000000001")))
        self.assertIsNone(engine.interrupted(runs))
        (runs / "job-res0000001.engine.json").write_text(json.dumps(dict(phase="researching", run_id="run-0000000002")))
        self.assertEqual(engine.interrupted(runs), ("job-res0000001", "run-0000000002"))

class OldRunTests(DeskCase):
    def test_a_run_opened_before_the_desk_is_not_gated(self):
        eng = self.start()
        del eng.frame["owner_said"]
        asking.raise_point(eng, "Does the owner want to keep the shop at all?", "goal")
        with mock.patch.object(eng.model, "ask") as ask:
            self.assertEqual(asking.gate(eng), dict(asked=[], assumed=[], settled=[]))
        ask.assert_not_called()


class IntentTests(DeskCase):
    INTENT = dict(objective="keep the shop for five more years", success="rent under 30% of sales", keep=["the location", "the staff"],
                  risk="no loan", default="the lease ends in March", irreversible="giving up the key money", assumed=["risk", "success", "colour"])

    def test_the_owners_intent_reaches_the_decision_and_never_a_search(self):
        reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), intent=self.INTENT)
        eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(eng.model, "ask", return_value=reply):
            eng.open("Stay or leave?", "standard", 60, "I want to keep the shop for five more years.")
        self.assertEqual([(p["kind"], p["text"], p["source"]) for p in asking.points(eng)],
                         [("risk", "How much risk you accept: no loan", "intent"), ("goal", "How you would measure success: rent under 30% of sales", "intent")])
        self.assertIn("objective: keep the shop for five more years", eng.intent_text())
        self.assertIn("Assumed, not stated by the owner: risk, success\n", eng.intent_text())
        with mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            room = engine.committee.meet(eng, engine.committee.staff([], "geopolitics"))
            engine.committee.decide(eng, room, None, None, None)
        for call in ask.call_args_list:
            context = (call.args[3:] or ("",))[0]
            self.assertEqual("OWNER'S INTENT" in context, call.args[2] is engine.committee.DECISION, call.args[2])
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None)
        self.assertIn("OWNER'S INTENT", ask.call_args_list[0].args[3])
        self.assertIn("how it serves the stated objective", ask.call_args_list[0].args[1])
        del eng.frame["intent"]                                               # a run from before this field
        self.assertEqual(eng.intent_text(), "")

    def test_no_planner_and_no_search_sees_the_intent(self):
        class Marked(FakeModel):
            def reply(self, schema, task, n):
                reply = super().reply(schema, task, n)
                return dict(reply, intent=dict(IntentTests.INTENT, objective="keep zanzibar", risk="no zanzibar loan")) if schema is engine.SHARPEN else reply
        eng = engine.Engine(Marked(), path=str(self.db), state_dir=self.tmp.name)
        with mock.patch.object(eng.model, "ask", wraps=eng.model.ask) as ask:
            eng.run("Stay or leave?", tier="standard", minutes=60)
        seen = {id(c.args[2]) for c in ask.call_args_list if "zanzibar" in " ".join(map(str, (c.args[1], *c.args[3:])))}
        writes_no_query = (asking.GATE, engine.CASE, engine.CHALLENGER, engine.committee.DECISION, engine.ANSWER, engine.REVIEW)
        self.assertEqual([c.args[1][:80] for c in ask.call_args_list if id(c.args[2]) in seen and c.args[2] not in writes_no_query], [])
        self.assertIn(id(engine.committee.DECISION), seen)                    # the marker did travel, where it may
        register = [c.args[2] for c in ask.call_args_list if "ASSUMPTIONS THE DECISION RESTS ON" in " ".join(map(str, c.args[3:]))]
        self.assertEqual({id(schema) for schema in register}, {id(engine.committee.DECISION)})   # it can hold the owner's figures
        self.assertNotIn("ASSUMPTIONS THE DECISION", str(web_mcp.search_web.call_args_list) + eng.board_text(public=True) + eng.digest(public=True))
        self.assertTrue(web_mcp.search_web.call_args_list)
        self.assertNotIn("zanzibar", str(web_mcp.search_web.call_args_list))

    def test_a_partly_empty_or_odd_intent_still_opens_the_run(self):
        some = dict(objective="keep the shop", success="", keep=["the staff", "", 3], risk=None, irreversible=["x"], assumed="risk")
        cases = [({}, None, ""), (None, None, ""), ("to stay", None, ""), (["a"], None, ""), (dict(objective="  "), None, ""),
                 (some, dict(objective="keep the shop", keep=["the staff"], assumed=[]), "objective: keep the shop\nmust keep: the staff\n"),
                 (dict(keep="the staff", assumed=["keep", "risk", ["x"]]), dict(keep=["the staff"], assumed=["keep"]),
                  "must keep: the staff\nAssumed, not stated by the owner: keep\n")]
        for given, kept, lines in cases:
            with self.subTest(given=given):
                reply = dict(FakeModel().reply(engine.SHARPEN, "", 1), intent=given)
                self.assertEqual(engine.check(engine.SHARPEN, reply), [])
                eng = engine.Engine(FakeModel(), path=str(self.db), state_dir=self.tmp.name)
                with mock.patch.object(eng.model, "ask", return_value=reply):
                    eng.open("Stay or leave?", "standard", 60)
                self.assertEqual(eng.frame.get("intent"), kept)
                self.assertEqual(eng.intent_text(), "OWNER'S INTENT:\n" + lines if lines else "")
                self.assertEqual(len(asking.points(eng)), len((kept or {}).get("assumed", [])))

    def test_the_gate_sends_neither_an_intent_point_nor_an_intent_word_to_research(self):
        eng = self.start(intent=self.INTENT)
        own = asking.raise_point(eng, "How much risk you accept: moderate", "risk", source="intent")
        word = asking.raise_point(eng, "What is the key money for a shop?", "fact")
        public = asking.raise_point(eng, "What is the average commercial rent?", "fact")
        reply = dict(points=[dict(id=i, kind="world", researchable=True, undoable=False, options=SAME) for i in (own, word, public)])
        with mock.patch.object(eng.model, "ask", return_value=reply) as ask:
            asking.gate(eng)
        self.assertIn("OWNER'S INTENT", ask.call_args.args[3])
        self.assertEqual([p["id"] for p in asking.points(eng) if p["rung"] == "research"], [public])

    def test_the_draft_case_model_does_not_see_the_intent(self):
        eng = self.start(intent=self.INTENT)
        with mock.patch.object(eng.model, "ask", return_value=dict(possible=False)) as ask:
            eng.case_model(draft=True)
            eng.case_model()
        self.assertEqual(["OWNER'S INTENT" in call.args[3] for call in ask.call_args_list], [False, True])


class OptionTests(DeskCase):
    OPTIONS = dict(options=[
        dict(name="Stay and renegotiate", what="ask for a three-year lease", family="the owner's idea", must_hold="the landlord accepts under 55 million",
             test="What did comparable shops on this street renew at this year?", pass_mark="at least two renewals under 55 million"),
        dict(name="Leave now", what="move before March", family="exit", must_hold="a comparable shop costs under 60 million",
             test="What do comparable shops nearby cost?", pass_mark="three listings under 60 million"),
        dict(name="Do nothing", what="let the lease run out", family="do nothing", must_hold="the rent cannot be raised before March",
             test="Can the rent be raised within the term?", pass_mark="the law bars it"),
        dict(name="Sublet half", what="share the space", family="not mentioned", must_hold="subletting is allowed",
             test="Is subletting allowed without consent?", pass_mark="the law allows it")])

    def test_options_come_first_and_their_tests_join_the_map_as_proposals(self):
        eng = self.start(is_forecast=False, intent=IntentTests.INTENT, owner_said="Reserve is six months.", owner_facts=["What does clause 7 say?"])
        with mock.patch.object(eng.model, "ask", return_value=self.OPTIONS) as ask:
            checks = eng.option_checks()
            self.assertEqual(eng.option_checks(), checks)                    # a resumed run does not ask again
        self.assertEqual(ask.call_count, 1)
        for private in ("OWNER'S INTENT", "keep the shop", "Reserve is six months", "clause 7"):
            self.assertNotIn(private, ask.call_args.args[3])
        operator, first = checks[0]
        self.assertEqual((len(checks), operator, first["lens"], first["title"]), (4, "strategy", "Options", "Test of the option: Stay and renegotiate"))
        self.assertIn("Pass mark, set before the search: at least two renewals under 55 million", first["question"])

    def test_a_forecast_and_a_quick_run_get_no_options(self):
        for frame, tier in ((dict(is_forecast=True), "standard"), (dict(is_forecast=False), "quick")):
            eng = self.start(**frame)
            eng.tier = tier
            with mock.patch.object(eng.model, "ask") as ask:
                self.assertEqual((eng.option_checks(), eng.rule_options()), ([], ""))
            ask.assert_not_called()
            eng.release()

    def test_the_ranking_is_pooled_by_code_and_a_failed_option_is_last(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=self.OPTIONS)
        rulings = dict(rulings=[dict(option="Stay and renegotiate", status="met", evidence="two renewals at 52"), dict(option="Leave now", status="failed", evidence="listings at 80"),
                                dict(option="Do nothing", status="unclear", evidence="-"), dict(option="No such option", status="met", evidence="-")])
        orders = [dict(order=["Leave now", "Stay and renegotiate", "Sublet half", "Do nothing"], why="w"),
                  dict(order=["Stay and renegotiate", "Sublet half", "Do nothing", "Leave now", "Invented"], why="w"),
                  dict(order=["Sublet half", "Stay and renegotiate", "Leave now"], why="w")]
        with mock.patch.object(eng.model, "ask", side_effect=[rulings, *orders]) as ask:
            text = eng.rule_options("")
        saved = eng.bodies("options")["Ranking"]
        self.assertEqual(saved["order"], ["Stay and renegotiate", "Sublet half", "Do nothing", "Leave now"])
        self.assertEqual(saved["points"], {"Stay and renegotiate": 10, "Sublet half": 9, "Leave now": 7, "Do nothing": 3})
        self.assertEqual(saved["rulings"], {"Stay and renegotiate": "met", "Leave now": "failed", "Do nothing": "open", "Sublet half": "open"})
        self.assertFalse(saved["agree"])
        self.assertTrue(text.startswith("OPTIONS, TESTED against marks set before the research:"))
        self.assertEqual(eng.rule_options("", stored=True), text)                    # a revision reads the ranking back and asks nobody
        shown = [call.args[3] for call in ask.call_args_list[1:]]
        self.assertEqual({s.index("Leave now") < s.index("Sublet half") for s in shown}, {True, False})     # each ranker sees another order
        with mock.patch.object(eng.model, "ask", side_effect=[dict(text="answer"), FakeModel().reply(engine.READER, "", 1), dict(edits=[])]) as ask:
            eng.write_answer(None, None, None, text)
        self.assertIn("built from OPTIONS, TESTED", ask.call_args_list[0].args[1])

    def test_the_ranking_stays_out_of_what_a_search_is_written_from(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Ranking", body=dict(order=["SECRET-RANK"]))
        for text in (eng.board_text(), eng.board_text(public=True), eng.digest(), eng.digest(public=True)):
            self.assertNotIn("SECRET-RANK", text)

    def test_a_weak_reply_and_failed_rankers_lose_no_ruling(self):
        eng = self.start(is_forecast=False)
        options = [dict(self.OPTIONS["options"][0], name=name) for name in ("Stay", "", " stay ", "Leave")]
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=dict(options=options))
        rulings = dict(rulings=[dict(option=" STAY", status="Failed ", evidence="e"), dict(option="stay", status="unsure", evidence="e")])
        with mock.patch.object(eng.model, "ask", side_effect=[rulings, *[engine.EngineError("down")] * 3]):
            text = eng.rule_options("")
        saved = eng.bodies("options")["Ranking"]
        self.assertEqual((saved["order"], saved["rulings"], saved["agree"]), (["Leave", "Stay"], {"Stay": "failed", "Leave": "open"}, False))
        self.assertIn("No ranking came back", text)
        with mock.patch.object(eng.model, "ask") as ask:
            self.assertEqual(eng.rule_options(""), text)                    # a resumed run with the same case model keeps it
        ask.assert_not_called()

    def test_a_whole_run_tests_the_options_and_a_revision_shows_the_same_table(self):
        model = FakeModel()
        real = model.reply
        sharpen = dict(real(engine.SHARPEN, "", 0), is_forecast=False, owner_facts=["How much cash is in reserve?"])
        state = Path(self.tmp.name) / "runs"

        def work(job, call):
            eng = engine.Engine(model=model, state_dir=state, job_id=job)
            seen = []
            with mock.patch.object(model, "reply", side_effect=lambda schema, task, n: seen.append(schema) or (sharpen if schema is engine.SHARPEN else real(schema, task, n))), \
                 mock.patch.object(model, "ask", wraps=model.ask) as ask, mock.patch.object(engine.committee, "decide", wraps=engine.committee.decide) as decide:
                self.assertTrue(call(eng))
            written = next(c.args[3] for c in ask.call_args_list if c.args[2] is engine.ANSWER)
            return eng, seen, decide.call_args.args[5], written

        eng, seen, case, written = work("job-test000011", lambda e: e.run("Stay or leave?", tier="deep", minutes=60))
        db = board.connect()
        lenses = [r[0] for r in db.execute("SELECT title FROM needs WHERE run=? AND kind='lens'", (eng.run_id,))]
        db.close()
        self.assertIn("Options (lens)", lenses)
        self.assertIn("Ranking", eng.bodies("options"))
        table = eng.rule_options("", stored=True)
        self.assertTrue(table.startswith("OPTIONS, TESTED"))
        self.assertIn(table, case)
        self.assertIn(table, written)
        self.assertNotIn("new answer", written)
        point = next(p["id"] for p in asking.points(eng) if p["source"] == "open")
        asking.answer(eng.run_id, [dict(point_id=point, text="Six months of costs.")])
        _, seen, case, written = work("job-test000012", lambda e: e.revise(eng.run_id))
        for schema in (engine.OPTIONS, engine.RULE, engine.RANK):
            self.assertNotIn(schema, seen)
        note = table + "The ranking was made before the owner's new answer."
        self.assertIn(note, case)
        self.assertIn(note, written)

    def test_a_failed_ruling_call_leaves_every_option_open_and_still_ranks(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=self.OPTIONS)
        order = dict(order=["Leave now", "Stay and renegotiate"], why="w")
        with mock.patch.object(eng.model, "ask", side_effect=[engine.EngineError("down"), order, order, order]):
            text = eng.rule_options("")
        saved = eng.bodies("options")["Ranking"]
        self.assertEqual((set(saved["rulings"].values()), saved["order"][0]), ({"open"}, "Leave now"))
        self.assertIn("All three rankings put the same option first.", text)

    def test_agreement_on_a_failed_option_is_not_called_agreement_on_the_first_place(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=self.OPTIONS)
        rulings = dict(rulings=[dict(option="Leave now", status="failed", evidence="listings at 80\n" + "x" * 500)])
        order = dict(order=["Leave now", "Stay and renegotiate"], why="w")
        with mock.patch.object(eng.model, "ask", side_effect=[rulings, order, order, order]):
            text = eng.rule_options("")
        saved = eng.bodies("options")["Ranking"]
        self.assertTrue(saved["agree"])
        self.assertNotIn("All three rankings put the same option first", text)
        self.assertIn("listed after the others", text)
        self.assertEqual(len(saved["evidence"]["Leave now"]), 300)
        self.assertIn(f"| failed: {saved['evidence']['Leave now']}\n", text)
        self.assertTrue(saved["evidence"]["Leave now"].startswith("listings at 80 x"))

    def test_one_usable_option_makes_no_table(self):
        eng = self.start(is_forecast=False)
        eng.b("analysis", run_id=eng.run_id, kind="options", title="Options", body=dict(options=self.OPTIONS["options"][:1] * 2))
        with mock.patch.object(eng.model, "ask") as ask:
            self.assertEqual(eng.rule_options(""), "")
        ask.assert_not_called()


class ReplayTests(DeskCase):
    def replay(self, *args):
        import importlib.util
        spec = importlib.util.spec_from_file_location("desk_replay", Path(__file__).resolve().parents[1] / "tools/eval/desk_replay.py")
        desk_replay = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(desk_replay)
        return desk_replay.replay(*args)

    def test_the_replay_counts_what_was_written_and_what_the_desk_would_show(self):
        eng = self.start()
        note = lambda title, body: eng.b("analysis", run_id=eng.run_id, kind="owner_request", title=title, body=body)
        note("Facts only the owner has", "- What is the lot size of the contract?\n- How much cash is in reserve?\nDrop files in /x.")
        note("Facts only the owner has", "- what is the LOT size of the contract\nDrop files in /x.")
        for i in range(9):
            note(f"need {i}", f"Anything you can supply on: What does source number {i} say about fees? (export, report, screenshot, contact's answer). Drop files in /x.")
        row = next(r for r in self.replay() if r["run"] == eng.run_id)
        self.assertEqual(row, dict(run=eng.run_id, written=11, from_gaps=9, distinct=11, shown=5))

    def test_no_board_and_a_board_without_the_tables_give_an_empty_list_and_are_left_alone(self):
        missing, bare = Path(self.tmp.name) / "none.sqlite3", Path(self.tmp.name) / "bare.sqlite3"
        bare.write_bytes(b"")
        self.assertEqual((self.replay(missing), self.replay(bare)), ([], []))
        self.assertEqual((missing.exists(), bare.read_bytes()), (False, b""))


if __name__ == "__main__":
    unittest.main()
