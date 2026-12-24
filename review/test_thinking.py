"""The sharper steps of docs/superpowers/plans/2026-12-24-council-thinking.md. No model is called."""
import os
import sys
from pathlib import Path

from council import board, engine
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

    def test_a_dropped_integration_is_made_again(self):
        for drop, asked in ((("decision",), 0), (("decision", "integrator"), 1)):
            model = Recorder()
            replay_close.replay(self.first.run_id, self.out / str(asked), drop, True, model)
            self.assertEqual(len(model.shown(engine.INTEGRATE)), asked)

    def test_an_out_folder_beside_the_real_board_is_refused(self):
        for out in (self.db.parent, self.db.parent / "copy", Path(self.tmp.name), Path(self.tmp.name).parent):
            with self.assertRaises(ValueError):
                replay_close.replay(self.first.run_id, out, live=True, model=FakeModel())
