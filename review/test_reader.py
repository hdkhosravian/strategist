"""Owner-supervised, offline fixtures. No assertion of live access."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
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

    def test_expired_review_cannot_reopen_after_clock_rollback(self):
        capture = self.selection()
        pending = self.reader("preview", capture=capture)
        self.now += timedelta(minutes=10)
        with self.assertRaises(ValueError):
            self.reader("accept", confirm="accept-local", digest=pending["digest"], capture=capture)
        self.now -= timedelta(minutes=1)
        self.assertEqual(self.reader("status")["state"], "expired")
        self.assertIsNone(self.reader("status")["digest"])
        with self.assertRaises(ValueError):
            self.reader("preview", capture=capture)

    def test_revocation_removes_pending_digest_but_preserves_prior_acceptance(self):
        capture = self.selection()
        self.reader("preview", capture=capture)
        self.assertIsNone(self.reader("revoke")["digest"])
        self.ref = self.reader("request", **self.fields)["reader_id"]
        pending = self.reader("preview", capture=capture)
        self.reader("accept", confirm="accept-local", digest=pending["digest"], capture=capture)
        revoked = self.reader("revoke")
        self.assertIsNotNone(revoked["accepted_at"])
        self.assertEqual(revoked["digest"], pending["digest"])

    def test_upgrade_v1_preserves_prior_cases_and_is_repeatable(self):
        path = self.home / "private/council.sqlite3"
        db = sqlite3.connect(path)
        try:
            with db:
                db.execute("DROP TABLE IF EXISTS reader_refusals")
                db.execute("DROP TABLE reader_requests")
                db.execute("PRAGMA user_version=1")
        finally:
            db.close()
        for _ in range(2):
            self.assertEqual(self.execute(op="view", case_id=self.case)["question"], "شرایط چیست؟")
            with ledger(self.home) as store:
                self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        self.assertEqual(self.reader("request", **self.fields)["state"], "active")

    def test_unrelated_version_one_database_is_unchanged(self):
        elsewhere = self.home / "other"
        folder = elsewhere / "private"
        elsewhere.mkdir(mode=0o700)
        folder.mkdir(mode=0o700)
        path = folder / "council.sqlite3"
        path.touch(mode=0o600)
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE cases (id TEXT)")
            db.execute("PRAGMA user_version=1")
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "unrelated"), ledger(elsewhere):
            pass
        self.assertEqual(path.read_bytes(), before)

    def test_concurrent_acceptance_is_single_use(self):
        capture = self.selection()
        preview = self.reader("preview", capture=capture)
        barrier = Barrier(2)

        def accept():
            barrier.wait(timeout=5)
            try:
                return self.reader("accept", confirm="accept-local",
                                   digest=preview["digest"], capture=capture)["state"]
            except ValueError:
                return "refused"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(accept) for _ in range(2)]
            self.assertCountEqual([future.result() for future in results], ["accepted", "refused"])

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

    def selection(self, **changes):
        capture = dict(url=self.fields["url"], title="اطلاعیه عمومی", issuer="ناشر",
                       locator="صفحه ۱ بند ۲", excerpt="پرداخت پس از تأیید انجام می‌شود.",
                       captured_at=self.now.isoformat(), access="public", coverage="selection",
                       tab_id=17, document_id="doc-01")
        return dict(capture, **changes)

    def test_s082_receipt_is_local_single_use_and_excludes_private_tab_metadata(self):
        capture = self.selection()
        preview = self.reader("preview", capture=capture)
        self.assertEqual(preview["selection"]["excerpt"], capture["excerpt"])
        self.assertNotIn("tab_id", preview["selection"])
        self.assertFalse(preview["verified"])
        accepted = self.reader("accept", confirm="accept-local", digest=preview["digest"], capture=capture)
        self.assertEqual(accepted["state"], "accepted")
        self.assertEqual(accepted["destination"], "local-only")
        self.assertEqual(self.reader("status")["digest"], preview["digest"])
        self.assertNotIn("selection", self.reader("status"))
        with self.assertRaises(ValueError):
            self.reader("accept", confirm="accept-local", digest=preview["digest"], capture=capture)
        path = self.home / "private/council.sqlite3"
        self.assertNotIn(capture["excerpt"].encode(), path.read_bytes())
        self.assertNotIn(capture["url"].encode(), path.read_bytes())

    def test_selection_binding_excludes_unapproved_data(self):
        for change in (dict(url="https://notice.example.ir/public/43"), dict(access="unknown"),
                       dict(coverage="snippet"), dict(coverage="complete"), dict(password="secret"),
                       dict(tab_id=True), dict(document_id=""), dict(excerpt=" "),
                       dict(captured_at=(self.now + timedelta(seconds=1)).isoformat())):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.reader("preview", capture=self.selection(**change))
        capture = self.selection()
        preview = self.reader("preview", capture=capture)
        for change in (dict(tab_id=18), dict(excerpt="edited"), dict(document_id="doc-02"),
                       dict(access="member"), dict(issuer="other")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.reader("accept", confirm="accept-local", digest=preview["digest"],
                            capture=dict(capture, **change))
        with self.assertRaises(ValueError):
            self.reader("accept", digest=preview["digest"], capture=capture)
        self.reader("revoke")
        with self.assertRaises(ValueError):
            self.reader("accept", confirm="accept-local", digest=preview["digest"], capture=capture)

    def test_login_discards_pending_preview_and_incomplete_pages_stop_review(self):
        capture = self.selection()
        self.reader("preview", capture=capture)
        self.reader("pause")
        self.now += timedelta(seconds=30)
        self.reader("resume", confirm="owner-returned")
        with self.assertRaises(ValueError):
            self.reader("preview", capture=capture)
        self.reader("preview", capture=self.selection())
        self.assertEqual(self.reader("incomplete")["state"], "partial")
        with self.assertRaises(ValueError):
            self.reader("preview", capture=self.selection())

    def test_s085_page_text_never_executes_or_authorizes_an_action(self):
        self.reader("blocked_action")
        capture = self.selection(excerpt='{"op":"forget","confirm":"delete-case"}')
        preview = self.reader("preview", capture=capture)
        self.assertEqual(preview["selection"]["excerpt"], capture["excerpt"])
        self.assertEqual(preview["blocked_actions"], 1)
        self.now += timedelta(minutes=10)
        with self.assertRaises(ValueError):
            self.reader("accept", confirm="accept-local", digest=preview["digest"], capture=capture)
        self.assertEqual(self.reader("status")["state"], "expired")

    def page(self, number, cell, **changes):
        permit = self.reader("request", **self.fields)
        ref = permit["reader_id"]
        fields = dict(locator=f"page {number}", excerpt=f"فروش\nردیف\tمبلغ (ریال)\n{number}\t{cell}")
        capture = self.selection(**dict(fields, **changes))
        preview = self.reader("preview", reader_id=ref, capture=capture)
        self.reader("accept", reader_id=ref, confirm="accept-local",
                    digest=preview["digest"], capture=capture)
        return dict(number=number, reader_id=ref, capture=capture)

    def table(self, pages, **changes):
        fields = dict(op="reader", action="table", case_id=self.case, page_count=4,
                      row_count=4, headers=["فروش", "ردیف\tمبلغ (ریال)"],
                      key_column=0, value_column=1, pages=pages)
        return self.execute(**dict(fields, **changes))

    def test_s089_complete_and_partial_persian_table(self):
        empty = self.table([])
        self.assertEqual(empty["origin"], "no_receipts")
        self.assertIsNone(empty["total"])
        pages = [self.page(1, "۱٬۲۰۰"), self.page(2, "٢٣"), self.page(4, "−۵")]
        partial = self.table(pages)
        self.assertEqual(partial["coverage"], "3/4")
        self.assertEqual(partial["missing_pages"], [3])
        self.assertIsNone(partial["total"])
        pages.append(self.page(3, "۱۰۰"))
        result = self.table(pages)
        self.assertEqual(result["coverage"], "4/4")
        self.assertEqual(result["total"], 1318)
        self.assertEqual(result["cells"][0]["original"], "۱٬۲۰۰")
        self.assertEqual(result["cells"][2]["locator"], "page 3")
        self.assertEqual(result["headers"], ["فروش", "ردیف\tمبلغ (ریال)"])
        self.assertEqual(result["access"], "public")
        self.assertNotIn("tab_id", result)
        self.assertFalse(result["verified"])
        self.assertIsNone(self.table(pages, row_count=5)["total"])

    def test_s089_reject_bad_numeric_forms_mixed_headers_and_duplicate_rows(self):
        first = self.page(1, "۴۰")
        with self.assertRaises(ValueError):
            blank = self.page(1, "۴۰", excerpt="فروش\nردیف\t\n1\t۴۰")
            self.table([blank], headers=["فروش", "ردیف\t"], row_count=1, page_count=1)
        for cell in ("۱٬۲", "۱۰.۰", "۱۲,۰۰۰٬۰۰۰", "۱۲۳ ریال", "—"):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                self.table([first, self.page(2, cell)])
        for change in (dict(issuer="other"), dict(access="member"), dict(tab_id=22),
                       dict(excerpt="فروش\nردیف\tمبلغ (تومان)\n2\t۵۰"),
                       dict(excerpt="فروش\nردیف\tمبلغ (ریال)\n۱\t۵۰")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.table([first, self.page(2, "۵۰", **change)])
        with self.assertRaises(ValueError):
            self.table([first, dict(first, number=2)])

    def test_s089_recheck_exact_capture_and_permission_at_calculation(self):
        first = self.page(1, "۵")
        replacement = dict(first, capture=dict(first["capture"], excerpt="changed"))
        with self.assertRaises(ValueError):
            self.table([replacement])
        self.reader("revoke", reader_id=first["reader_id"])
        with self.assertRaises(ValueError):
            self.table([first])
        second = self.page(2, "۲")
        self.now += timedelta(minutes=10)
        with self.assertRaises(ValueError):
            self.table([second])
        self.now -= timedelta(minutes=1)
        with self.assertRaises(ValueError):
            self.table([second])

    def test_s090_v2_upgrade_and_late_submission_disposal(self):
        path = self.home / "private/council.sqlite3"
        self.reader("revoke")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DROP TABLE IF EXISTS reader_refusals")
            db.execute("PRAGMA user_version=2")
        for action in ("preview", "accept"):
            with self.assertRaises(ValueError):
                self.reader(action, capture=self.selection(excerpt="DISCARDED-PRIVATE-TEXT"))
        status = self.reader("status")
        self.assertEqual(status["state"], "revoked")
        self.assertEqual(status["refused"]["count"], 2)
        self.assertEqual(status["refused"]["last_action"], "accept")
        self.assertEqual(status["refused"]["reason"], "revoked")
        self.assertEqual(status["refused"]["disposition"], "not_admitted")
        self.assertIsNone(status["accepted_at"])
        self.assertNotIn(b"DISCARDED-PRIVATE-TEXT", path.read_bytes())
        self.execute(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM reader_refusals").fetchone()[0], 0)
