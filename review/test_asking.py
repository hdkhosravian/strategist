"""The question desk: what may reach the owner, and what the council settles or assumes itself. No model is called."""
import unittest
from unittest import mock

from council import asking, board, engine
from test_engine import EngineCase, FakeModel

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


if __name__ == "__main__":
    unittest.main()
