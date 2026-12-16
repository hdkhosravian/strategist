import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from council.store import ledger


def bid():
    return dict(op="information", unit="تومان", prior="0.5", positive_if_strong=1,
                positive_if_weak=0, strong_payoff=80, weak_payoff=-100, test_cost=5, delay_cost=0)


class Jobs(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = home.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.create()

    def call(self, **args):
        # Reopen the private journal for every operation, as the CLI does.
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="demo", purpose="bid",
                         question="آیا بررسی کنیم؟", save_local=True)["case_id"]

    def job(self, action, **args):
        args.setdefault("case_id", self.case)
        return self.call(op="job", action=action, **args)

    def enqueue(self, **args):
        defaults = dict(if_version=1, save_local=True, role="decision", payload=bid(), task="lot")
        return self.job("enqueue", **{**defaults, **args})["job_id"]

    def claim(self, job_id):
        return self.job("claim", job_id=job_id, worker="a")

    def edit(self):
        self.call(op="record", case_id=self.case, if_version=1, save_local=True,
                  kind="constraint", mechanism="risk", body="New limit", source="owner")

    def test_explicit_migration_and_scope(self):
        for args in (dict(save_local=1), dict(if_version=True), dict(role="child"),
                     dict(route="remote"), dict(payload=dict(op="advise"))):
            with self.assertRaises(ValueError):
                self.enqueue(**args)
        self.assertEqual(self.job("list")["jobs"], [])
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        job = self.enqueue()
        with self.assertRaises(ValueError):
            self.job("status", case_id=self.create(), job_id=job)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 4)
            self.assertNotIn("strong_payoff", "".join(store.db.iterdump()))

    def test_idempotent_enqueue_and_explicit_replacement(self):
        job = self.enqueue()
        self.assertEqual(job, self.enqueue(payload=dict(reversed(list(bid().items())))))
        edited = dict(bid(), test_cost=10)
        with self.assertRaises(ValueError):
            self.enqueue(payload=edited)
        other = self.enqueue(task="other")
        with self.assertRaises(ValueError):
            self.enqueue(payload=edited, replaces=other)
        new = self.enqueue(payload=edited, replaces=job)
        self.assertEqual(new, self.enqueue(payload=edited, replaces=job))
        self.assertEqual(self.job("status", job_id=job)["state"], "superseded")
        self.assertEqual(self.job("status", job_id=other)["state"], "queued")
        self.assertNotEqual(job, self.enqueue(replaces=new))

    def test_concurrent_claims_across_cases(self):
        items = [(case, self.enqueue(task=str(i), case_id=case))
                 for i, case in enumerate([self.case, self.create()] * 4)]
        def reserve(item):
            return self.job("claim", case_id=item[0], job_id=item[1], worker="a")
        with ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(pool.map(reserve, items))
        self.assertEqual(sum("lease" in r for r in responses), 3)
        self.assertEqual(sum(r["state"] == "queued" for r in responses), 5)

    def test_expiry_cancel_and_revision(self):
        job = self.enqueue()
        token = self.claim(job)["lease"]
        self.assertNotIn("lease", self.claim(job))
        self.assertNotIn(token, str(self.job("list")))
        self.now += timedelta(seconds=60)
        self.assertNotEqual(self.claim(job)["lease"], token)
        self.assertEqual(self.job("cancel", job_id=job)["state"], "cancelled")
        self.assertNotIn("lease", self.claim(job))
        old = self.enqueue(task="old")
        self.edit()
        self.assertEqual(self.job("status", job_id=old)["state"], "stale")
        with self.assertRaises(ValueError):
            self.enqueue()
        last = self.enqueue(if_version=2)
        self.now += timedelta(minutes=20)
        self.assertEqual(self.claim(last)["state"], "expired")
