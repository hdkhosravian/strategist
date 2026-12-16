"""Private, synthetic journals only. No chat, provider or owner profile access."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import tempfile
import unittest

from council.store import ledger


class SimulationCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = directory.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.create()
        self.digest = sha256("بررسی فرضی".encode()).hexdigest()

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="demo", purpose="approval",
                         question="اختیار امضا با کیست؟", save_local=True)["case_id"]

    def sim(self, action, **args):
        args.setdefault("run_id", "pilot")
        return self.call(op="provider_sim", action=action, **args)

    def start(self, **args):
        options = dict(call_limit=3, credit_limit=70, seconds=100, save_local=True,
                       confirm="simulate-only")
        return self.sim("start", **{**options, **args})

    def reserve(self, task="review", **args):
        options = dict(case_id=self.case, if_version=1, save_local=True,
                       digest=self.digest, route="sim-single")
        return self.sim("reserve", task=task, **{**options, **args})["task"]

    def edit(self):
        self.call(op="record", case_id=self.case, if_version=1, kind="constraint",
                  body="No credit", source="owner", mechanism="limit", save_local=True)


class Reservations(SimulationCase):
    def test_explicit_migration_and_immutable_limits(self):
        for fields in (dict(call_limit=True), dict(call_limit=13), dict(credit_limit=0),
                       dict(credit_limit=0.1), dict(seconds=1201), dict(save_local=1),
                       dict(confirm="yes"), dict(provider="remote")):
            with self.assertRaises(ValueError):
                self.start(**fields)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        first = self.start()
        self.now += timedelta(seconds=1)
        self.assertEqual(first, self.start())
        for fields in (dict(seconds=101), dict(run_id="second"), dict(credit_limit=100)):
            with self.assertRaises(ValueError):
                self.start(**fields)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 5)

    def test_reject_hidden_usage_scope_changes_and_extra_fields(self):
        self.start()
        for fields in (dict(route="sim-hidden"), dict(route="auto"), dict(payload="secret"),
                       dict(digest="123"), dict(if_version=True), dict(save_local=False),
                       dict(max_credits=1), dict(spawn=True)):
            with self.assertRaises(ValueError):
                self.reserve(**fields)
        task = self.reserve()
        self.assertEqual(task, self.reserve())
        for fields in (dict(route="sim-retry"), dict(digest="0"*64)):
            with self.assertRaises(ValueError):
                self.reserve(**fields)
        with self.assertRaises(ValueError):
            self.sim("status", case_id=self.create(), task_id=task["id"])
        with ledger(self.home) as store:
            self.assertNotIn("بررسی فرضی", "".join(store.db.iterdump()))

    def test_reserve_worst_case_against_each_ceiling(self):
        for calls, cost in ((2, 100), (12, 69)):
            run = f"pilot-{calls}"
            self.start(run_id=run, call_limit=calls, credit_limit=cost)
            task = self.reserve(run_id=run, route="sim-retry")
            self.assertEqual((task["max_calls"], task["max_credits"]), (2, 40))
            other = self.create()
            first = self.reserve(case_id=other, run_id=run)
            self.assertEqual(first["reason"], "budget")
            self.sim("cancel", run_id=run, case_id=self.case, task_id=task["id"])
            second = self.reserve(case_id=other, run_id=run)
            self.assertEqual(second["id"], first["id"])
            self.assertEqual(second["state"], "reserved")
            stopped = self.sim("stop", run_id=run)["budget"]
            self.assertEqual(stopped["reserved_calls"], 0)
            self.assertEqual(stopped["state"], "stopped")

    def test_concurrent_cases_share_slots_and_budget(self):
        other = self.create()
        self.start(call_limit=12, credit_limit=90)
        def submit(i):
            return self.reserve(str(i), case_id=self.case if i % 2 else other)
        with ThreadPoolExecutor(max_workers=8) as pool:
            rows = list(pool.map(submit, range(8)))
        self.assertEqual(sum(r["state"] == "reserved" for r in rows), 3)
        self.assertEqual(self.sim("status")["budget"]["available_credits"], 0)

    def test_local_jobs_share_slots_in_both_directions_across_upgrade(self):
        def job(action, **args):
            return self.call(op="job", action=action, case_id=self.case, **args)
        def claim(name):
            item = job("enqueue", task=name, role="decision", payload={"op": "information"},
                       save_local=True, if_version=1)
            return job("claim", job_id=item["job_id"], worker="first")
        local = claim("a")
        self.start(call_limit=12, credit_limit=200)
        self.reserve("b")
        self.reserve("c")
        self.assertEqual(self.reserve("d")["reason"], "capacity")
        self.assertNotIn("lease", claim("e"))
        job("cancel", job_id=local["job_id"])
        self.assertEqual(self.reserve("d")["state"], "reserved")
        self.edit()
        self.assertEqual(self.sim("status")["budget"]["reserved_calls"], 0)

    def test_observed_run_expiry_survives_refusal_and_clock_rollback(self):
        self.start()
        self.reserve()
        self.now += timedelta(seconds=100)
        with self.assertRaises(ValueError):
            self.reserve("late")
        self.now -= timedelta(seconds=10)
        self.assertEqual(self.start()["budget"]["state"], "expired")
        with self.assertRaises(ValueError):
            self.reserve("late")
        self.assertEqual(self.start(run_id="new")["budget"]["state"], "open")
