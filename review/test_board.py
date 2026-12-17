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

    def reveal(self):
        self.start()
        self.submit(0)
        self.submit(1)
        return self.submit(2)

    def test_scoped_minority_and_author_response(self):
        for buyer, winner, gap in (("A", "signed", 10), ("B", "memo", 0)):
            self.sources[2]["buyer"] = buyer
            view = self.reveal()
            self.assertEqual(view["decision"]["state"], "needs_exchange")
            self.assertEqual(view["decision"]["families"], ["legal", "sales"])
            claim = view["claims"][0]["id"]
            raised = self.board("object", token=self.tokens[2], target=claim, source="signed")
            self.assertEqual(raised["decision"]["state"], "awaiting_reply")
            objection = raised["exchange"][0]["id"]
            responded = self.board("reply", token=self.tokens[0], target=objection, source=winner)
            self.assertEqual(responded["decision"]["gap_days"], gap)
            self.assertEqual(responded["decision"]["state"], "hold" if gap else "within_runway")
            self.assertEqual(responded["exchange"][0]["source"], "signed")
            self.assertEqual(responded, self.board("status"))

    def test_target_binding_and_unsupported_rejection(self):
        self.start()
        with self.assertRaises(ValueError):
            self.board("object", token=self.tokens[2], source="signed", target="guess")
        foreign = self.ref
        for n in range(3):
            old = self.submit(n)
        view = self.reveal()
        self.assertNotEqual(foreign, self.ref)
        claim = view["claims"][0]["id"]
        for token, target, source in ((0, claim, "signed"), (1, claim, "copy"),
                                      (2, old["claims"][0]["id"], "signed"), (2, claim, "fake")):
            with self.assertRaises(ValueError):
                self.board("object", token=self.tokens[token], target=target, source=source)
        raised = self.board("object", token=self.tokens[2], target=claim, source="signed")
        ref = raised["exchange"][0]["id"]
        for token, target in ((1, ref), (2, ref), (0, claim)):
            with self.assertRaises(ValueError):
                self.board("reply", token=self.tokens[token], target=target, source="signed")
        view = self.board("reply", token=self.tokens[0], target=ref, source="memo")
        self.assertEqual(view["decision"]["state"], "disputed")
        with self.assertRaises(ValueError):
            self.board("reply", token=self.tokens[0], target=ref, source="signed")

    def test_unknown_scope_conflict_and_unnoticed_original(self):
        self.sources[2]["buyer"] = None
        self.assertEqual(self.reveal()["decision"]["state"], "scope_unknown")
        self.sources[2]["buyer"] = "A"
        self.sources.append(dict(self.sources[2], id="other", days=70))
        self.assertEqual(self.reveal()["decision"]["state"], "conflicting_terms")
        self.sources.pop()
        self.start()
        for i in range(3):
            view = self.board("submit", token=self.tokens[i], source="memo")
        self.assertEqual(view["decision"]["state"], "needs_exchange")
        self.assertNotIn("gap_days", view["decision"])

    def test_no_forced_dissent_and_separate_origins(self):
        self.sources[2]["days"] = 60
        self.start()
        for _token in self.tokens:
            result = self.board("submit", source="memo", token=_token)
        self.assertEqual(result["decision"]["state"], "within_runway")
        self.assertEqual(result["decision"]["basis"], ["signed"])
        self.assertEqual(result["exchange"], [])
        self.sources[2]["days"] = 90
        self.sources[1]["family"] = "accounts"
        view = self.reveal()
        for i in range(2):
            raised = self.board("object", token=self.tokens[2], target=view["claims"][i]["id"],
                                source="signed")
            view = self.board("reply", token=self.tokens[i], target=raised["exchange"][-1]["id"],
                              source="signed")
            self.assertEqual(view["decision"]["state"], "hold" if i else "needs_exchange")

    def test_equal_days_do_not_hide_wrong_buyer(self):
        self.sources[2].update(days=60, buyer="B")
        self.assertEqual(self.reveal()["decision"]["state"], "needs_exchange")

    def test_lost_objection_on_restore_cannot_reopen_a_board(self):
        import shutil
        self.start()
        for i in range(3):
            opened = self.submit(i)
        path = self.home / "private/council.sqlite3"
        backup = shutil.copyfile(path, self.home / "backup")
        self.board("object", token=self.tokens[2], source="signed", target=opened["claims"][0]["id"])
        shutil.copyfile(backup, path)
        self.assertEqual(self.board("status")["state"], "stale")
        with self.assertRaises(ValueError):
            self.board("object", token=self.tokens[2], source="signed", target=opened["claims"][0]["id"])

    def test_clock_rollback_cannot_predate_a_sealed_submission(self):
        self.start()
        self.now += timedelta(minutes=3)
        self.submit(0)
        self.now -= timedelta(minutes=1)
        with self.assertRaises(ValueError):
            self.submit(1)
        self.now += timedelta(minutes=2)
        self.assertEqual(self.board("status")["state"], "stale")
