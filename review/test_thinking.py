"""The sharper steps of docs/superpowers/plans/2026-12-24-council-thinking.md. No model is called."""
import os
import sys
from pathlib import Path
from unittest import mock

from council import asking, board, engine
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
        self.assertIn("sign 1 (price at 90)", asked[1])

    def test_a_second_draft_that_loses_an_act_is_dropped(self):
        good = dict(sign="s", threshold="t", by="2027-01-07", then="sell half")
        point = dict(id=12, kind="world", text="the offer holds", answer=None, flips_at=None, unit=None, status="assumed", rung="same_advice")
        with mock.patch.object(asking, "register_text", return_value=""):
            made, asked = self.decide([good], [dict(good, covers=[12], then="")], register=[point])
        self.assertEqual((made["reverses"], made["unsigned"], len(asked)), ([good], [12], 2))
