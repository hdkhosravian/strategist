from datetime import datetime, timedelta, timezone
import tempfile
import unittest
from unittest.mock import patch

from council import wave
from council.store import ledger
from review.test_jobs import bid


class Waves(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.ref = self.call(op="create", language="en", scope="demo", purpose="sale",
                             question="PRIVATE", save_local=True)["case_id"]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def job(self, action, **args):
        return self.call(op="job", action=action, case_id=self.ref, **args)

    def prepare(self, task, payload=None, role="decision"):
        payload = payload or bid()
        job = self.job("enqueue", task=task, payload=payload, role=role, if_version=1, save_local=True)
        return dict(job_id=job["job_id"], payload=payload)

    def run_wave(self, *items):
        return self.call(op="wave", case_id=self.ref, if_version=1,
                         save_local=True, assignments=list(items))

    def test_receipt_identity_reentry_and_deletion(self):
        items = [self.prepare(f"lot-{i}") for i in range(3)]
        first = self.run_wave(*items)
        self.assertEqual(len({j["process"]["pid"] for j in first["jobs"]}), 3)
        for job in first["jobs"]:
            self.assertEqual(job["process"]["wave"], first["wave"])
            self.assertEqual(job["result"]["advantage"], "35")
            self.assertNotIn("lease", job)
        with patch.object(wave, "_start", side_effect=AssertionError):
            self.assertEqual(self.run_wave(*items)["jobs"], first["jobs"])
        with ledger(self.home) as store:
            store.db.execute("UPDATE process_receipts SET output_sha256='wrong'")
        with self.assertRaises(ValueError):
            self.job("status", job_id=items[0]["job_id"])
        self.call(op="forget", case_id=self.ref, if_version=1, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertFalse(store.db.execute("SELECT * FROM process_receipts").fetchall())

    def test_route_failure_mixed_results_and_no_leakage(self):
        items = [self.prepare(name) for name in ("sales", "direct", "resale")]
        original = wave._start
        calls = []
        def start(folder):
            calls.append(folder)
            if len(calls) == 2:
                raise OSError()
            return original(folder)
        with patch.object(wave, "_start", side_effect=start):
            result = self.run_wave(*items)
        self.assertEqual([r["state"] for r in result["jobs"]], ["completed", "failed", "completed"])
        self.assertNotIn("result", result["jobs"][1])
        self.assertNotIn("PRIVATE", str(result))
        self.assertFalse(result["independent_review"])

    def test_cancellation_between_start_and_reply(self):
        item = self.prepare("one")
        original = wave._exchange
        def cancel(child, request):
            self.job("cancel", job_id=item["job_id"])
            return original(child, request)
        with patch.object(wave, "_exchange", side_effect=cancel):
            job = self.run_wave(item)["jobs"][0]
        self.assertFalse(job["receipt"])
        self.assertEqual(self.job("reconcile", job_id=item["job_id"])["state"], "cancelled")

    def test_capacity_stale_and_atomic_invalid_assignment(self):
        items = [self.prepare(f"t{i}") for i in range(4)]
        with self.assertRaises(ValueError):
            self.run_wave(*items)
        with self.assertRaises(ValueError):
            self.run_wave(items[0], dict(items[1], payload=dict(bid(), test_cost=100)))
        self.assertEqual(self.job("status", job_id=items[0]["job_id"])["attempt"], 0)
        self.call(op="provider_sim", action="start", run_id="run", seconds=1200, call_limit=1,
                  credit_limit=30, confirm="simulate-only", save_local=True)
        self.call(op="provider_sim", action="reserve", run_id="run", case_id=self.ref, if_version=1,
                  task="x", digest="b"*64, route="sim-single", save_local=True)
        self.assertEqual(self.run_wave(*items[:3])["jobs"][2]["state"], "queued")
        self.call(op="mandate", action="change", case_id=self.ref, if_version=1,
                  objective="cost", confirm="set-objective", save_local=True)
        self.assertEqual(self.job("status", job_id=items[0]["job_id"])["state"], "quarantined")
        with self.assertRaises(ValueError):
            self.run_wave(items[-1])

    def test_incomplete_and_incorrect_results_are_withheld(self):
        cash = dict(op="cash", unit="rial", rials_per_toman=10, opening=9, floor=8,
                    opening_at="2026-01-01T00:00Z", as_of="2026-01-01T00:00Z",
                    obligations=[dict(id="rent", unit="rial", total=-3, events=[])])
        result = self.run_wave(self.prepare("rent", cash, "treasurer"))["jobs"][0]
        self.assertEqual(result["state"], "quarantined")
        self.assertNotIn("result", result)
        original = wave._exchange
        def tamper(child, request):
            return dict(original(child, request), route="fake")
        with patch.object(wave, "_exchange", side_effect=tamper):
            job = self.run_wave(self.prepare("fake"))["jobs"][0]
        self.assertFalse(job["receipt"])
        self.assertEqual(job["state"], "failed")

    def test_restored_queue_cannot_repeat_cancelled_or_completed_work(self):
        from pathlib import Path
        import shutil
        first, second = self.prepare("one"), self.prepare("two")
        self.call(op="provider_sim", action="start", run_id="run", seconds=1200, call_limit=1,
                  credit_limit=30, confirm="simulate-only", save_local=True)
        args = dict(op="provider_sim", run_id="run", case_id=self.ref)
        route = dict(digest="a"*64, route="sim-single")
        task = self.call(**args, action="reserve", if_version=1, task="x",
                         **route, save_local=True)["task"]["id"]
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.run_wave(first)
        self.job("cancel", job_id=second["job_id"])
        self.call(**args, action="dispatch", **route, task_id=task,
                  confirm="simulate-dispatch", scenario="delivered")
        shutil.copyfile(backup, path)
        self.assertEqual(self.call(**args, action="status", task_id=task)["budget"]["state"], "stopped")
        self.assertEqual([j["state"] for j in self.job("list")["jobs"]], ["quarantined"]*2)

    def test_receipt_must_match_process_lifetime_and_dispatch(self):
        item = self.prepare("one")
        self.run_wave(item)
        with ledger(self.home) as store:
            store.db.execute("UPDATE process_receipts SET finished='1990-01-01'")
        with self.assertRaises(ValueError):
            self.job("status", job_id=item["job_id"])

    def test_no_dispatch_before_enqueue_or_unscoped_first_pass(self):
        item = self.prepare("one")
        self.now -= timedelta(seconds=1)
        with self.assertRaises(ValueError):
            self.run_wave(item)
        self.now += timedelta(seconds=1)
        record = dict(id="x", family="sales", kind="channel", units=3, margin=4, fixed=5)
        for panel, constraints in [("markets", dict(unit="rial", transcript="PRIVATE")),
                                   ("service", dict(unit="months")), ("unknown", {})]:
            with self.assertRaises(ValueError):
                self.prepare("extra", dict(op="assessment", stage="first", source=record,
                                          panel=panel, constraints=constraints), "examiner")
