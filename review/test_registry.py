from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger

START = "2026-01-01T00:00Z"
END = "2026-02-01T00:00Z"


class Registry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.now = START
        self.db = self.home / "private/council.sqlite3"
        self.common = dict(save_local=True)
        ref = self.send(op="create", language="fa", scope="demo", purpose="sale", question="زمان؟")
        self.common.update(op="improvement", case_id=ref["case_id"], if_version=1, ref="trial")

    def send(self, **args):
        with ledger(self.home, clock=lambda: datetime.fromisoformat(self.now.replace("Z", "+00:00"))) as s:
            return s.execute(dict(self.common, **args))

    def grant(self, kind="deadline"):
        return self.send(action="authorize", kind=kind, source="port", due=START,
                         lock="2026-01-06T00:00Z", expires=END, attempts=20,
                         confirm="local-review")

    def test_outage_and_restore(self):
        self.grant()
        shutil.copyfile(self.db, self.home / "old")
        self.assertEqual(self.send(action="check", available=False)["result"], "unknown")
        self.now = "2026-01-04T00:00Z"
        self.assertEqual(self.send(action="check", available=True)["seconds_left"], 172800)
        self.assertEqual(self.send(action="check", available=True)["result"], "duplicate")
        shutil.copyfile(self.home / "old", self.db)
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_scope_and_expiry(self):
        self.grant("feed")
        with self.assertRaises(ValueError):
            self.send(action="check", available=True, source="other")
        self.now = END
        self.assertEqual(self.send(action="check", available=True)["result"], "expired")
        self.now = START
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_cancel_and_remedy(self):
        self.grant()
        self.now = "2026-01-06T00:00Z"
        self.assertEqual(self.send(action="check", available=True)["result"], "remedy")
        self.grant_again()

    def grant_again(self):
        self.common["ref"] = "other"
        self.grant()
        self.send(action="cancel")
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_revision_and_copies(self):
        self.grant("feed")
        item = dict(action="check", available=True, source="port", origin="notice",
                    stage="enforcement", published=START, known=START, occurred=START, value=1)
        self.assertEqual(self.send(**item)["result"], "notice")
        for _ in range(10):
            self.assertEqual(self.send(**item)["result"], "duplicate")
        self.assertEqual(self.send(**dict(item, value=2))["result"], "conflict")
        self.now = "2026-01-03T00:00Z"
        self.assertEqual(self.send(**dict(item, value=2, published=self.now, known=self.now))
                         ["result"], "revision")
        self.assertEqual(len(self.send(action="status")["receipts"]), 2)

    def test_changed_case_restore(self):
        self.grant()
        shutil.copyfile(self.db, self.home / "old")
        with ledger(self.home) as store, store.db:
            store._advance(self.common["case_id"], 1, START)
        shutil.copyfile(self.home / "old", self.db)
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)
