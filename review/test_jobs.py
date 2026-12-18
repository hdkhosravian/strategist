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

    def dispatch(self, **args):
        job = self.enqueue(**args)
        auth = dict(job_id=job, worker="a", lease=self.claim(job)["lease"])
        self.job("dispatch", payload=args.get("payload", bid()), **auth)
        return auth

    def test_ack_and_receipt_are_not_answers(self):
        from unittest.mock import patch
        from council import roles
        auth = self.dispatch()
        job = auth["job_id"]
        self.assertNotIn("result", self.job("ack", **auth))
        self.assertEqual(self.job("reconcile", job_id=job)["state"], "acknowledged")
        with patch.object(roles, "calculate", wraps=roles.calculate) as calculation:
            for _ in range(2):
                delivery = self.job("deliver", payload=bid(), **auth)
                self.assertNotIn("result", delivery)
                self.assertTrue(delivery["receipt"])
            self.now += timedelta(seconds=61)
            self.assertEqual(self.claim(job)["state"], "unknown")
            result = self.job("reconcile", job_id=job)
            self.assertEqual(result["state"], "completed")
            self.assertEqual(result["result"], dict(unit="تومان", choice="test", advantage="35",
                contract=2, immediate="abstain", loss_limit=False, blocked=None,
                signals={"positive": "act", "negative": "abstain"}))
            self.assertEqual(result, self.job("reconcile", job_id=job))
            self.assertEqual(calculation.call_count, 1)
        self.assertEqual([e["state"] for e in result["events"]],
                         ["queued", "leased", "dispatching", "acknowledged", "unknown", "completed"])

    def test_ambiguous_dispatch_reserves_capacity_until_fenced(self):
        auth = self.dispatch()
        self.now += timedelta(seconds=60)
        job = auth["job_id"]
        self.assertEqual(self.claim(job)["state"], "unknown")
        with self.assertRaises(ValueError):
            self.enqueue(replaces=job)
        for task in ("b", "c"):
            self.assertIn("lease", self.claim(self.enqueue(task=task)))
        fourth = self.enqueue(task="d")
        self.assertEqual(self.claim(fourth)["state"], "queued")
        self.assertEqual(self.job("reconcile", job_id=job)["state"], "queued")
        self.assertIn("lease", self.claim(fourth))
        self.job("cancel", job_id=fourth)
        new = self.claim(job)
        self.assertEqual(new["attempt"], 2)
        self.job("dispatch", payload=bid(), **dict(auth, lease=new["lease"]))
        with self.assertRaises(ValueError):
            self.job("deliver", payload=bid(), **auth)

    def test_reject_injected_result_wrong_role_input_or_identity(self):
        auth = self.dispatch()
        for change in (dict(payload=dict(bid(), prior="0.1")), dict(worker="b"),
                       dict(lease="old"), dict(result="approve"), dict(route="remote"),
                       dict(role="treasurer"), dict(spawn=True)):
            with self.assertRaises(ValueError):
                self.job("deliver", **{**auth, "payload": bid(), **change})
        self.assertFalse(self.job("status", job_id=auth["job_id"])["receipt"])

    def test_cancel_after_dispatch_fences_late_worker(self):
        auth = self.dispatch()
        job = auth["job_id"]
        self.assertEqual(self.job("cancel", job_id=job)["state"], "unknown")
        with self.assertRaises(ValueError):
            self.job("deliver", payload=bid(), **auth)
        self.assertEqual(self.job("reconcile", job_id=job)["state"], "cancelled")

    def test_quarantine_cancelled_expired_and_obsolete_receipts(self):
        for reason in ("cancelled", "expired", "stale"):
            auth = self.dispatch(task=reason)
            job = auth["job_id"]
            self.job("deliver", **auth, payload=bid())
            if reason == "cancelled":
                self.job("cancel", job_id=job)
            elif reason == "expired":
                self.now += timedelta(minutes=20)
            else:
                self.edit()
            result = self.job("reconcile", job_id=job)
            self.assertEqual((result["state"], result["reason"]), ("quarantined", reason))
            self.assertNotIn("result", result)

    def test_old_accepted_result_and_forget(self):
        auth = self.dispatch()
        self.job("deliver", **auth, payload=bid())
        self.job("reconcile", job_id=auth["job_id"])
        self.edit()
        old = self.job("status", job_id=auth["job_id"])
        self.assertNotIn("result", old)
        self.assertEqual(old["state"], "quarantined")
        self.call(op="forget", case_id=self.case, if_version=2, confirm="delete-case")
        with ledger(self.home) as store:
            for table in ("jobs", "job_receipts", "job_events"):
                self.assertEqual(store.db.execute("SELECT count(*) FROM "+table).fetchone()[0], 0)

    def test_idle_status_does_not_repeat_recovery(self):
        job = self.enqueue()
        self.claim(job)
        self.now += timedelta(seconds=60)
        first = self.job("status", job_id=job)
        self.assertEqual(first["state"], "queued")
        self.assertEqual(first, self.job("status", job_id=job))

    def test_cash_and_invalid_input(self):
        cash = dict(op="cash", unit="toman", rials_per_toman=10, opening=9, floor=10,
                    opening_at="2026-01-01T00:00Z", as_of="2026-01-01T00:00Z", obligations=[])
        auth = self.dispatch(role="treasurer", payload=cash)
        self.job("deliver", **auth, payload=cash)
        answer = self.job("reconcile", job_id=auth["job_id"])["result"]
        self.assertEqual(answer, dict(unit="rial", floor_status="breach", shortfall=10, closing=90))
        invalid = dict(bid(), prior="1.1")
        auth = self.dispatch(task="bad", payload=invalid)
        failed = self.job("deliver", payload=invalid, **auth)
        self.assertEqual(failed["state"], "failed")
        self.assertFalse(failed["receipt"])
        self.assertNotIn("result", failed)

    def test_malformed_and_misrouted_receipts_are_quarantined(self):
        for field in ("route", "attempt", "role", "worker", "lease", "digest", "response"):
            auth = self.dispatch(task=field)
            self.job("deliver", payload=bid(), **auth)
            with ledger(self.home) as store:
                store.db.execute("UPDATE job_receipts SET "+field+"=? WHERE job_id=?",
                                 ("{}", auth["job_id"]))
            result = self.job("reconcile", job_id=auth["job_id"])
            self.assertEqual(result["state"], "quarantined")
            self.assertNotIn("result", result)

    def test_contradictory_and_ambiguous_receipts_never_guide_a_decision(self):
        bad = [
            '{"unit":"تومان","choice":"now","choice":"test","advantage":"35"}',
            '{"unit":"تومان","choice":"now","advantage":"35"}',
            '{"unit":"تومان","choice":"tie","advantage":"-0.01"}',
            '{"unit":"تومان","choice":"test","advantage":"0.00"}',
        ]
        for n, response in enumerate(bad):
            with self.subTest(response=response):
                auth = self.dispatch(task=f"lot-{n}")
                self.job("deliver", **auth, payload=bid())
                with ledger(self.home) as store:
                    store.db.execute("UPDATE job_receipts SET response=? WHERE job_id=?",
                                     (response, auth["job_id"]))
                result = self.job("reconcile", job_id=auth["job_id"])
                self.assertEqual(result["state"], "quarantined")
                self.assertNotIn("result", result)

    def test_floor_status_agrees_with_shortfall(self):
        from council.roles import validate
        for status, amount in (("covered", 1), ("breach", 0), ("incomplete", 0),
                               ("incomplete", 1), ("covered", 0), ("breach", 2)):
            result = dict(unit="rial", floor_status=status, shortfall=amount, closing=8)
            if (status, amount) in (("covered", 1), ("breach", 0)):
                with self.assertRaises(ValueError):
                    validate("treasurer", result)
            else:
                self.assertEqual(validate("treasurer", result), result)

    def test_negative_closing_balance_sets_a_minimum_shortfall(self):
        from council.roles import validate
        for status in ("breach", "incomplete", "covered"):
            result = dict(unit="rial", floor_status=status, closing=-8,
                          shortfall=0 if status == "covered" else 7)
            with self.subTest(status=status), self.assertRaises(ValueError):
                validate("treasurer", result)
            if status != "covered":
                for shortfall in (8, 9):
                    valid = dict(result, shortfall=shortfall)
                    self.assertEqual(validate("treasurer", valid), valid)

    def test_refused_late_worker_cannot_revive_after_clock_rollback(self):
        auth = self.dispatch()
        self.now += timedelta(seconds=60)
        with self.assertRaises(ValueError):
            self.job("deliver", **auth, payload=bid())
        self.now -= timedelta(seconds=10)
        with self.assertRaises(ValueError):
            self.job("deliver", **auth, payload=bid())
        self.assertEqual(self.job("status", job_id=auth["job_id"])["state"], "unknown")

    def test_active_reader_survives_job_upgrade(self):
        permit = self.call(op="reader", action="request", case_id=self.case, if_version=1,
                           url="https://notice.example.ir/public/42", save_local=True)
        self.enqueue()
        reader = self.call(op="reader", action="status", case_id=self.case,
                           reader_id=permit["reader_id"])
        self.assertEqual(reader["state"], "active")
        self.assertEqual(reader["expires_at"], permit["expires_at"])
