from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

from council.store import ledger


class BoardTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.create()
        self.sources = [
            dict(id="memo", family="sales", kind="summary", buyer="A", days=60),
            dict(id="copy", family="sales", kind="summary", buyer="A", days=60),
            dict(id="signed", family="legal", kind="amendment", buyer="A", days=90)]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="demo", purpose="sale",
                         question="آیا نقدینگی کافی است؟", save_local=True)["case_id"]

    def board(self, action, **args):
        args.setdefault("case_id", self.case)
        if action != "open":
            args.setdefault("board_id", self.ref)
        return self.call(op="board", action=action, **args)

    def start(self, **args):
        defaults = dict(if_version=1, save_local=True, buyer="A", runway=80, sources=self.sources)
        response = self.board("open", **{**defaults, **args})
        self.ref = response["board_id"]
        self.tokens = response["tokens"]

    def submit(self, n):
        return self.board("submit", token=self.tokens[n], source=self.sources[n]["id"])

    def test_seal_scope_and_replay(self):
        self.start()
        self.assertEqual(len(set(self.tokens)), 3)
        self.submit(2)
        for args in (dict(token=self.tokens[2]), dict(token="bad"),
                     dict(token=self.tokens[0], sender="a"),
                     dict(token=self.tokens[0], case_id=self.create())):
            with self.assertRaises(ValueError):
                self.board("submit", source="memo", **args)
        self.submit(1)
        status = self.board("status")
        self.assertEqual(status["state"], "sealed")
        self.assertNotIn("claims", status)
        self.assertNotIn("signed", str(status))
        self.submit(0)
        opened = self.board("status")
        self.assertEqual(len(opened["claims"]), 3)
        self.assertEqual(len({c["id"] for c in opened["claims"]}), 3)
        self.assertFalse(opened["independent_review"])
        with ledger(self.home) as store:
            dump = "".join(store.db.iterdump())
            for token in self.tokens:
                self.assertNotIn(token, dump + str(opened))

    def test_reject_invalid_board_and_stale_version(self):
        for args in (dict(save_local=1), dict(if_version=True), dict(runway=False),
                     dict(sources=self.sources*2), dict(sources=[dict(self.sources[0], days=-1)])):
            with self.assertRaises(ValueError):
                self.start(**args)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        self.start()
        self.call(op="record", case_id=self.case, if_version=1, save_local=True,
                  kind="constraint", mechanism="risk", body="New cap", source="owner")
        with self.assertRaises(ValueError):
            self.submit(0)
        self.assertEqual(self.board("status")["state"], "stale")

    def test_observed_timeout_and_forget(self):
        self.start()
        self.now += timedelta(minutes=20)
        with self.assertRaises(ValueError):
            self.submit(0)
        self.now -= timedelta(minutes=1)
        self.assertEqual(self.board("status")["state"], "expired")
        self.call(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertNotIn(self.ref, "".join(store.db.iterdump()))
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())
