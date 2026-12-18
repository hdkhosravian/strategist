"""Cross-component audit regressions. Use synthetic journals and mocked delivery only."""
from datetime import timedelta
import hmac
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from review import test_jobs, test_outcomes, test_handoff, test_registry

START, END = test_registry.START, test_registry.END


class Repair(unittest.TestCase):
    def fresh(self, cls=test_registry.Registry):
        r = cls()
        r.setUp()
        self.addCleanup(r.doCleanups)
        return r

    def test_expired_recall_after_restore_and_backdated_correction(self):
        r = self.fresh(test_outcomes.Outcomes)
        other = r.create()
        fields = dict(case_id=r.case, save_local=True, kind="observation", source="demo",
                      mechanism="price", body="ten")
        note = r.call(op="record", if_version=1, share_until=r.at(1), **fields)
        def recall():
            return r.call(op="recall", case_id=other, mechanisms=["price"])["notes"]
        self.assertEqual(len(recall()), 1)
        db = Path(r.home) / "private/council.sqlite3"
        backup = shutil.copyfile(db, db.parent / "snapshot")
        r.now += timedelta(days=1)
        self.assertFalse(recall())
        shutil.copyfile(backup, db)
        r.now -= timedelta(hours=12)
        self.assertFalse(recall())
        with self.assertRaises(ValueError):
            r.call(op="revise", if_version=2, note_id=note["note_id"], **fields)
        r.call(op="forget", if_version=2, case_id=r.case, confirm="delete-case")

    def test_no_backdating_even_on_first_upgrade(self):
        r = self.fresh(test_outcomes.Outcomes)
        r.now += timedelta(days=1)
        fields = dict(case_id=r.case, save_local=True, kind="observation", source="demo",
                      mechanism="price", body="ten")
        n = r.call(op="record", if_version=1, **fields)
        r.now -= timedelta(hours=12)
        with self.assertRaises(ValueError):
            r.call(op="revise", if_version=2, note_id=n["note_id"], **fields)
        r.now += timedelta(days=1)
        r.call(op="revise", if_version=2, note_id=n["note_id"], valid_from=r.at(-1), **fields)

    def test_status_rollback_and_emergency_cancel(self):
        r = self.fresh()
        r.grant()
        r.now = "2026-01-05T00:00Z"
        r.send(action="status")
        r.now = "2026-01-02T00:00Z"
        with self.assertRaises(ValueError):
            r.send(action="check", available=True)
        self.assertEqual(r.send(action="cancel")["result"], "revoked")

    def test_job_clock_and_forged_prelease_receipt(self):
        r = self.fresh(test_jobs.Jobs)
        job = r.enqueue()
        r.now += timedelta(seconds=30)
        auth = dict(worker="a", job_id=job, lease=r.claim(job)["lease"])
        r.now -= timedelta(seconds=20)
        with self.assertRaises(ValueError):
            r.job("dispatch", payload=test_jobs.bid(), **auth)
        r.now += timedelta(seconds=21)
        r.job("dispatch", payload=test_jobs.bid(), **auth)
        r.job("deliver", payload=test_jobs.bid(), **auth)
        with sqlite3.connect(Path(r.home) / "private/council.sqlite3") as db:
            db.execute("UPDATE job_receipts SET at=(SELECT created FROM jobs)")
        self.assertEqual(r.job("reconcile", job_id=job)["state"], "quarantined")

    def test_deletion_before_acceptance(self):
        r = self.fresh(test_handoff.HandoffTests)
        check = hmac.compare_digest
        def interleave(left, right):
            r.invoke("case", dict(op="forget", case_id=r.case, if_version=2, confirm="delete-case"))
            return check(left, right)
        with patch("council.cli.hmac.compare_digest", side_effect=interleave), self.assertRaises(ValueError):
            r.invoke("advise", r.approved)
        r.process.assert_not_called()
        with self.assertRaises(ValueError):
            r.invoke("case", dict(op="view", case_id=r.case))

    def test_dispatch_wins_then_ack_lost(self):
        r = self.fresh(test_handoff.HandoffTests)
        def lost(*args, **kwargs):
            r.invoke("case", dict(op="forget", case_id=r.case, if_version=2, confirm="delete-case"))
            raise OSError("lost")
        r.process.side_effect = lost
        with self.assertRaises((OSError, ValueError)):
            r.invoke("advise", r.approved)
        with sqlite3.connect(r.home / "revocations.sqlite3") as db:
            events = db.execute("SELECT action FROM revocations WHERE action='handoff-uncertain'").fetchall()
            self.assertEqual(len(events), 1)
        with self.assertRaises(ValueError):
            r.invoke("advise", r.approved)
        r.process.assert_called_once()

    def test_one_acceptance_and_config_binding(self):
        r = self.fresh(test_handoff.HandoffTests)
        config = r.home / "config.yaml"
        prior = config.read_bytes()
        config.write_bytes(prior + b"\n# change")
        with self.assertRaises(ValueError):
            r.invoke("advise", r.approved)
        config.write_bytes(prior)
        r.invoke("advise", r.approved)
        with self.assertRaises(ValueError):
            r.invoke("advise", r.approved)
        r.process.assert_called_once()
