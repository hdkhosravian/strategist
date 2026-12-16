"""Owner-supervised, offline fixtures. No assertion of live access."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest

from council.store import ledger


class ReaderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.now = datetime(2026, 4, 1, 8, tzinfo=timezone.utc)
        self.case = self.execute(op="create", language="fa", scope="demo", purpose="pricing",
                                 question="شرایط چیست؟", save_local=True)["case_id"]
        self.fields = dict(url="https://notice.example.ir/public/42", if_version=1, save_local=True)
        self.permit = self.reader("request", **self.fields)
        self.ref = self.permit["reader_id"]

    def execute(self, **fields):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(fields)

    def reader(self, action, **fields):
        args = dict(op="reader", action=action, case_id=self.case)
        if action != "request":
            args["reader_id"] = self.ref
        return self.execute(**dict(args, **fields))

    def test_request_is_scoped_and_expires_across_processes(self):
        self.assertEqual(self.permit["destination"], "local-only")
        self.assertEqual(self.permit["url"], self.fields["url"])
        self.assertEqual(self.reader("status")["state"], "active")
        self.now += timedelta(minutes=10)
        self.assertEqual(self.reader("status")["state"], "expired")
        with self.assertRaises(ValueError):
            self.reader("pause")

    def test_upgrade_v1_preserves_prior_cases_and_is_repeatable(self):
        path = self.home / "private/council.sqlite3"
        db = sqlite3.connect(path)
        try:
            with db:
                db.execute("DROP TABLE reader_requests")
                db.execute("PRAGMA user_version=1")
        finally:
            db.close()
        for _ in range(2):
            self.assertEqual(self.execute(op="view", case_id=self.case)["question"], "شرایط چیست؟")
            with ledger(self.home) as store:
                self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(self.reader("request", **self.fields)["state"], "active")

    def test_s083_no_search_results_or_credentials(self):
        for url in ("http://example.org/a", "https://a@example.org/", "https://example.org/?token=a",
                    "https://example.org/#key", "https://example.org/../x", "https://google.com/search",
                    "https://www.google.de/search", "https://EXAMPLE.org/", "https://example.org/a%2Fb"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.reader("request", **dict(self.fields, url=url))
        for change in (dict(save_local=False), dict(if_version=True), dict(if_version=2)):
            with self.assertRaises(ValueError):
                self.reader("request", **dict(self.fields, **change))

    def test_s084_pause_resume_and_expired_session(self):
        self.assertEqual(self.reader("pause")["state"], "paused")
        with self.assertRaises(ValueError):
            self.reader("resume", password="do-not-collect")
        with self.assertRaises(ValueError):
            self.reader("resume")
        resumed = self.reader("resume", confirm="owner-returned")
        self.assertEqual(resumed["state"], "active")
        self.assertEqual(resumed["expires_at"], self.permit["expires_at"])
        self.assertEqual(self.reader("session_expired")["state"], "partial")
        with self.assertRaises(ValueError):
            self.reader("resume", confirm="owner-returned")

    def test_revoke_case_changes_and_deletion(self):
        self.assertEqual(self.reader("revoke")["state"], "revoked")
        self.ref = self.reader("request", **self.fields)["reader_id"]
        self.execute(op="record", case_id=self.case, if_version=1, save_local=True,
                     kind="observation", body="Updated", mechanism="price", source="fixture")
        self.assertEqual(self.reader("status")["state"], "stale")
        self.execute(op="forget", case_id=self.case, if_version=2, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM reader_requests").fetchone()[0], 0)

    def test_wrong_case_and_page_action_cannot_expand_permission(self):
        other = self.execute(op="create", language="en", scope="demo", purpose="pricing",
                             question="Other?", save_local=True)["case_id"]
        with self.assertRaises(ValueError):
            self.reader("status", case_id=other)
        with self.assertRaises(ValueError):
            self.reader("upload")
        self.assertEqual(self.reader("blocked_action")["blocked_actions"], 1)
        self.assertEqual(self.reader("denied")["state"], "inaccessible")
