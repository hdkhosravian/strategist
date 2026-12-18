"""Private, synthetic journals only. No chat, provider or owner profile access."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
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


class ProviderRecovery(SimulationCase):
    def setUp(self):
        super().setUp()
        self.start()
        self.task = self.reserve(route="sim-retry")["id"]
        self.route = dict(route="sim-retry", digest=self.digest, confirm="simulate-dispatch",
                          scenario="delivered")

    def step(self, action, **args):
        return self.sim(action, case_id=self.case, task_id=self.task, **args)

    def send(self, **args):
        result = self.step("dispatch", **{**self.route, **args})
        self.assertEqual(result["task"]["state"], "unknown")
        self.assertEqual(result["independent_review"], "missing")
        return result["attempt"]["id"]

    def test_duplicate_provider_publication_is_flagged_without_losing_usage(self):
        attempt = self.send()
        for action in ("ack", "publish"):
            for state in ("recorded", "duplicate"):
                self.assertEqual(self.step(action, attempt_id=attempt)["observation"], state)
        for _ in range(2):
            self.assertEqual(self.step("reconcile")["budget"]["spent_credits"], 20)

    def test_rollback_after_ack_retains_unknown_reservation(self):
        attempt = self.send()
        self.now += timedelta(seconds=10)
        self.step("ack", attempt_id=attempt)
        self.now -= timedelta(seconds=5)
        with self.assertRaises(ValueError):
            self.step("publish", attempt_id=attempt)
        self.assertEqual(self.step("status")["budget"]["reserved_credits"], 40)
        self.now += timedelta(seconds=6)
        self.step("publish", attempt_id=attempt)
        self.assertEqual(self.step("reconcile")["budget"]["spent_credits"], 20)

    def test_delayed_ack_cannot_backdate_settlement(self):
        attempt = self.send()
        self.now += timedelta(seconds=5)
        self.step("publish", attempt_id=attempt)
        self.now -= timedelta(seconds=1)
        with self.assertRaises(ValueError):
            self.step("ack", attempt_id=attempt)
        self.now += timedelta(seconds=4)
        self.step("ack", attempt_id=attempt)
        self.now -= timedelta(seconds=1)
        with self.assertRaises(ValueError):
            self.step("reconcile")
        self.now += timedelta(seconds=1)
        for _ in range(2):
            self.assertEqual(self.step("reconcile")["budget"]["spent_credits"], 20)

    def test_silence_and_ack_cannot_release_an_unknown_attempt(self):
        attempt = self.send(scenario="retried")
        self.step("ack", attempt_id=attempt)
        for action in ("reconcile", "status", "reconcile"):
            state = self.step(action)
            self.assertEqual(state["task"]["state"], "unknown")
            self.assertEqual(state["budget"]["reserved_credits"], 40)
            self.assertEqual(state["budget"]["available_calls"], 1)
            self.assertNotIn("result", state)
        with self.assertRaises(ValueError):
            self.send()
        for _ in range(2):
            self.step("publish", attempt_id=attempt)
        with ThreadPoolExecutor(max_workers=4) as pool:
            settled = list(pool.map(self.step, ["reconcile"]*4))
        for result in settled:
            self.assertEqual(result["task"]["state"], "simulated")
            self.assertEqual(result["independent_review"], "missing")
            budget = result["budget"]
            self.assertEqual((budget["spent_calls"], budget["spent_credits"]), (2, 40))
            self.assertEqual(budget["reserved_calls"], 0)
        self.assertEqual(self.reserve("last")["state"], "reserved")
        self.assertEqual(self.reserve("over")["reason"], "budget")

    def test_only_confirmed_missing_allows_new_attempt(self):
        attempt = self.send(scenario="missing")
        self.step("publish", attempt_id=attempt)
        state = self.step("reconcile")
        self.assertEqual(state["task"]["reason"], "confirmed_missing")
        self.assertEqual(state["budget"]["spent_calls"], 0)
        self.assertEqual(self.reserve(route="sim-retry")["id"], self.task)
        with self.assertRaises(ValueError):
            self.send()
        new = self.send(retry_of=attempt)
        self.assertNotEqual(new, attempt)
        with self.assertRaises(ValueError):
            self.step("publish", attempt_id=attempt)
        self.step("publish", attempt_id=new)
        state = self.step("reconcile")
        self.assertEqual(state["attempt"]["previous"], attempt)
        self.assertEqual(state["budget"]["spent_credits"], 20)
        self.assertEqual(state["budget"]["available_calls"], 2)

    def test_billed_without_reply_is_incomplete_and_cannot_retry(self):
        attempt = self.send(scenario="charged_no_reply")
        self.step("publish", attempt_id=attempt)
        state = self.step("reconcile")
        self.assertEqual(state["task"]["state"], "incomplete")
        self.assertEqual(state["budget"]["spent_calls"], 1)
        with self.assertRaises(ValueError):
            self.send(retry_of=attempt)

    def test_invalid_dispatch_does_not_upgrade_or_consume_reservation(self):
        for args in (dict(route="sim-single"), dict(digest="0"*64), dict(confirm=True),
                     dict(scenario="unbounded"), dict(retry_of="old"), dict(result="approve")):
            with self.assertRaises(ValueError):
                self.send(**args)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 5)
        self.edit()
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.step("status")["budget"]["reserved_calls"], 0)

    def test_revoke_or_expire_preserves_hold_until_billing_is_resolved(self):
        self.sim("stop")
        for reason in ("cancelled", "expired", "stale", "stopped"):
            with self.subTest(reason=reason):
                self.start(run_id=reason)
                case = self.create()
                task = self.reserve(task=reason, case_id=case, route="sim-retry", run_id=reason)
                self.assertEqual(task["state"], "reserved")
                def step(action, **args):
                    return self.sim(action, run_id=reason, case_id=case, task_id=task["id"], **args)
                attempt = step("dispatch", **self.route)["attempt"]["id"]
                if reason == "cancelled":
                    step("cancel")
                elif reason == "stale":
                    self.call(op="record", case_id=case, if_version=1, kind="constraint",
                              body="No credit", source="owner", mechanism="limit", save_local=True)
                elif reason == "stopped":
                    self.sim("stop", run_id=reason)
                else:
                    self.now += timedelta(seconds=100)
                self.assertEqual(step("reconcile")["budget"]["reserved_calls"], 2)
                with self.assertRaises(ValueError):
                    self.start(run_id="replacement")
                step("publish", attempt_id=attempt)
                state = step("reconcile")
                self.assertEqual(state["task"]["reason"], reason)
                self.assertEqual(state["task"]["state"], "quarantined")
                self.assertEqual(state["budget"]["spent_credits"], 20)
                self.sim("stop", run_id=reason)

    def test_mismatched_receipt_fails_closed(self):
        attempt = self.send()
        self.step("publish", attempt_id=attempt)
        with ledger(self.home) as store:
            store.db.execute("UPDATE simulation_receipts SET credits=0")
        with self.assertRaisesRegex(ValueError, "Unverified"):
            self.step("reconcile")
        self.assertEqual(self.step("status")["budget"]["reserved_credits"], 40)

    def test_board_upgrade_does_not_refund_in_flight_usage(self):
        attempt = self.send()
        self.call(op="board", action="open", case_id=self.case, if_version=1, save_local=True,
                  buyer="A", runway=80, sources=[
                      dict(id="memo", family="sales", kind="summary", buyer="A", days=60)])
        self.assertEqual(self.sim("status")["budget"]["reserved_credits"], 40)
        self.step("publish", attempt_id=attempt)
        self.call(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        self.assertEqual(self.sim("status")["budget"]["forfeited_credits"], 40)

    def test_erasure_removes_pending_identity_without_refunding_unknown_spend(self):
        attempt = self.send()
        self.step("publish", attempt_id=attempt)
        self.call(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        budget = self.sim("status")["budget"]
        self.assertEqual(budget["available_calls"], 1)
        self.assertEqual(budget["forfeited_credits"], 40)
        self.assertEqual(budget["spent_credits"], 0)
        with ledger(self.home) as store:
            dump = "".join(store.db.iterdump())
            for value in (self.task, self.case, self.digest, attempt):
                self.assertNotIn(value, dump)


class Restart(SimulationCase):
    def test_find_only_this_cases_open_work_without_digest_or_task_name(self):
        self.assertEqual(self.call(op="provider_sim", action="pending", case_id=self.case)["pending"], [])
        self.start()
        other = self.create()
        task = self.reserve("sensitive-alias")
        unrelated = self.reserve("other", case_id=other)
        recovered = self.call(op="provider_sim", action="pending", case_id=self.case)
        self.assertEqual([r["task_id"] for r in recovered["pending"]], [task["id"]])
        for private in (self.digest, "sensitive-alias", other, unrelated["id"]):
            self.assertNotIn(private, str(recovered))
        with self.assertRaises(ValueError):
            self.call(op="provider_sim", action="pending", case_id=self.case, route="sim-single")
        with self.assertRaises(ValueError):
            self.call(op="provider_sim", action="pending")

    def test_find_unknown_after_expiry_then_retire_after_settlement(self):
        self.start()
        task = self.reserve()
        sent = self.sim("dispatch", case_id=self.case, task_id=task["id"], digest=self.digest,
                        route="sim-single", confirm="simulate-dispatch", scenario="delivered")
        self.now += timedelta(seconds=100)
        def pending():
            return self.call(op="provider_sim", action="pending", case_id=self.case)["pending"]
        row, = pending()
        self.assertEqual(row["reason"], "expired")
        self.assertEqual(row["attempt_id"], sent["attempt"]["id"])
        self.assertEqual(row["run_id"], "pilot")
        self.sim("publish", case_id=self.case, task_id=row["task_id"], attempt_id=row["attempt_id"])
        self.sim("reconcile", case_id=self.case, task_id=row["task_id"])
        self.assertEqual(pending(), [])


class ReviewedSimulation(SimulationCase):
    def setUp(self):
        super().setUp()
        self.start()
        self.origin = self.create()
        self.note = dict(case_id=self.origin, mechanism="signature", kind="observation",
                         body="تأیید پرداخت", source="PRIVATE", save_local=True)
        self.expiry = (self.now + timedelta(seconds=50)).isoformat()
        added = self.call(op="record", if_version=1, share_until=self.expiry, **self.note)
        self.selection = dict(note_ids=[added["note_id"]], mechanisms=["signature"],
                              question="آیا منتظر بمانیم؟", expires_at=self.expiry)
        self.preview = self.sim("preview", case_id=self.case, task="review", selection=self.selection)
        self.route = dict(route="sim-reviewed", digest=self.preview["digest"])
        self.task = self.reserve(**self.route)["id"]

    def revoke(self, **args):
        self.call(op="revise", if_version=2, note_id=self.selection["note_ids"][0],
                  **self.note, **args)

    def send(self, **args):
        return self.sim("dispatch", case_id=self.case, task_id=self.task,
                        scenario="delivered", confirm="simulate-dispatch", **self.route, **args)

    def settle(self, **args):
        return self.sim("reconcile", case_id=self.case, task_id=self.task, **args)

    def publish(self):
        attempt = self.send(selection=self.selection)["attempt"]["id"]
        self.sim("publish", case_id=self.case, task_id=self.task, attempt_id=attempt)

    def test_scoped_preview_rechecked_before_use_and_no_outbound_text_saved(self):
        from council.brief import prepare
        self.assertIn(self.note["body"], self.preview["prompt"])
        self.assertNotIn("PRIVATE", self.preview["prompt"])
        for task in ("different", "other"):
            preview = self.sim("preview", case_id=self.case, task=task, selection=self.selection)
            self.assertNotEqual(preview["digest"], self.preview["digest"])
        with ledger(self.home, clock=lambda: self.now) as store:
            ordinary = prepare(store, case_id=self.case, provider="sim-reviewed",
                               model="reviewer", **self.selection)
            self.assertNotEqual(ordinary["digest"], self.preview["digest"])
        with self.assertRaises(ValueError):
            self.send()
        with self.assertRaises(ValueError):
            self.send(selection=dict(self.selection, question="different"))
        self.publish()
        state = self.settle(selection=self.selection)
        self.assertEqual(state["task"]["state"], "simulated")
        self.assertNotIn(self.note["body"], str(state))
        with ledger(self.home) as store:
            self.assertNotIn(self.selection["question"], "".join(store.db.iterdump()))

    def test_new_source_revision_blocks_dispatch_even_when_words_match(self):
        self.revoke(share_until=self.expiry)
        with self.assertRaises(ValueError):
            self.send(selection=self.selection)
        self.assertEqual(self.sim("status")["budget"]["spent_calls"], 0)

    def test_cross_case_revocation_after_dispatch_settles_without_release(self):
        self.publish()
        self.revoke()
        state = self.settle(selection=self.selection)
        self.assertEqual(state["task"]["state"], "quarantined")
        self.assertEqual(state["task"]["reason"], "permission_changed")
        self.assertEqual(state["budget"]["spent_calls"], 1)
        self.assertNotIn("prompt", state)

    def test_observed_review_expiry_fences_dispatch_after_clock_rollback(self):
        self.now += timedelta(seconds=50)
        with self.assertRaises(ValueError):
            self.send(selection=self.selection)
        self.now -= timedelta(seconds=1)
        with self.assertRaises(ValueError):
            self.send(selection=self.selection)
        status = self.sim("status", case_id=self.case, task_id=self.task)
        self.assertEqual(status["task"]["state"], "cancelled")
        self.assertEqual(status["budget"]["reserved_calls"], 0)
        self.assertEqual(status["budget"]["spent_calls"], 0)
        self.assertNotIn("attempt", status)

    def test_unbound_refusal_cannot_release_reserved_or_dispatched_work(self):
        expired = dict(self.selection, expires_at=self.now.isoformat())
        for fields in (dict(confirm=False), dict(route="sim-retry"), dict(digest="0"*64)):
            with self.assertRaises(ValueError):
                self.sim("dispatch", case_id=self.case, task_id=self.task, selection=expired,
                         **{**self.route, "scenario": "delivered", "confirm": "simulate-dispatch", **fields})
        self.send(selection=self.selection)
        with self.assertRaises(ValueError):
            self.send(selection=expired)
        status = self.sim("status", case_id=self.case, task_id=self.task)
        self.assertEqual(status["task"]["state"], "unknown")
        self.assertEqual(status["budget"]["reserved_calls"], 1)

    def test_observed_source_expiry_fences_a_still_current_brief(self):
        later = (self.now + timedelta(seconds=80)).isoformat()
        selection = dict(self.selection, expires_at=later)
        preview = self.sim("preview", case_id=self.case, task="later", selection=selection)
        route = dict(route="sim-reviewed", digest=preview["digest"])
        task = self.reserve("later", **route)
        self.now += timedelta(seconds=50)
        for seconds in (0, 1):
            self.now -= timedelta(seconds=seconds)
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                self.sim("dispatch", case_id=self.case, task_id=task["id"], scenario="delivered",
                         confirm="simulate-dispatch", selection=selection, **route)
        # The failed request cannot cancel another task.
        self.assertEqual(self.sim("status")["budget"]["reserved_calls"], 1)

    def test_expired_selection_after_dispatch_cannot_be_accepted(self):
        self.publish()
        self.now += timedelta(seconds=50)
        self.assertEqual(self.settle(selection=self.selection)["task"]["state"], "quarantined")

    def test_missing_selection_cannot_skip_delivery_check(self):
        self.publish()
        state = self.settle()
        self.assertEqual(state["task"]["state"], "quarantined")
        self.assertEqual(state["budget"]["spent_calls"], 1)


class ReplyChecks(SimulationCase):
    def setUp(self):
        super().setUp()
        from council.roles import digest

        self.start()
        self.cash = dict(op="cash", unit="toman", rials_per_toman=10, opening=10, floor=2,
                         opening_at="2026-02-01T10:00Z", as_of="2026-02-01T10:00Z",
                         obligations=[dict(id="pay", unit="toman", total=-13, events=[
                             dict(id="rent", stage="projected", amount=-13, at="2026-02-02T10:00Z")])])
        route = dict(route="sim-single", digest=digest("treasurer", self.cash))
        task = self.reserve(**route)
        self.ids = dict(case_id=self.case, task_id=task["id"])
        sent = self.sim("dispatch", **self.ids, **route, scenario="delivered", confirm="simulate-dispatch")
        self.attempt = sent["attempt"]["id"]
        summary = dict(task_id=task["id"], attempt_id=self.attempt, role="treasurer",
                       digest=route["digest"], result=dict(unit="rial", floor_status="breach",
                                                           closing=-30, shortfall=50))
        self.reply = dict(status="completed", exit_reason="completed", truncated=False,
                          schema_valid=True, api_calls=1, summary=json.dumps(summary),
                          route=dict(label="sim-single", provider="simulated", model="fixture-v1"))

    def settle(self):
        self.sim("publish", **self.ids, attempt_id=self.attempt)
        return self.sim("reconcile", **self.ids)

    def check_reply(self, **args):
        return self.sim("check_reply", **self.ids, cash=self.cash, reply={**self.reply, **args})

    def test_require_settled_receipt_current_case_and_original_schedule(self):
        with self.assertRaises(ValueError):
            self.check_reply()
        self.settle()
        self.assertEqual(self.check_reply()["check"]["status"], "consistent_fixture")
        self.cash["opening"] = 20
        with self.assertRaises(ValueError):
            self.check_reply()
        self.cash["opening"] = 10
        self.edit()
        with self.assertRaises(ValueError):
            self.check_reply()

    def test_invalid_conclusion_does_not_hide_only_negative_cash_day(self):
        before = self.settle()
        wrong = json.loads(self.reply["summary"])
        wrong["result"]["shortfall"] = 40
        self.assertEqual(self.check_reply(summary=json.dumps(wrong))["check"]["reason"], "calculation")
        for change in (dict(schema_valid=False), dict(schema_valid=1), dict(api_calls=2),
                       dict(exit_reason="max_iterations"), dict(truncated=True),
                       dict(route=dict(self.reply["route"], fallback_activated=True)),
                       dict(route=dict(self.reply["route"], model="other")),
                       dict(summary="هشدار: اجاره پرداخت نمی‌شود"), dict(status="failed"),
                       dict(summary=self.reply["summary"].replace(self.attempt, "old")),
                       dict(summary='{"role":"fake",'+self.reply["summary"][1:])):
            with self.subTest(change=change):
                result = self.check_reply(**change)
                self.assertEqual(result["check"]["status"], "quarantined")
                self.assertEqual(result["check"]["local"]["first_breach"], "rent")
                self.assertEqual(result["check"]["local"]["minimum"], -30)
                self.assertEqual(result["independent_review"], "missing")
                self.assertNotIn("هشدار", str(result))
        self.assertEqual(before, self.sim("status", **self.ids))

    def test_replay_can_clear_false_alarm_but_not_an_undated_payment(self):
        from council.roles import digest
        self.settle()
        for index, expected in enumerate(("covered", "incomplete")):
            cash = dict(self.cash, opening=15)
            if index:
                cash["obligations"] = [dict(cash["obligations"][0], events=[])]
            self.sim("stop", run_id="pilot" if not index else "covered")
            self.start(run_id=expected)
            route = dict(route="sim-single", digest=digest("treasurer", cash))
            task = self.reserve(run_id=expected, **route)
            ids = dict(run_id=expected, task_id=task["id"], case_id=self.case)
            sent = self.sim("dispatch", **ids, **route, scenario="delivered", confirm="simulate-dispatch")
            self.sim("publish", **ids, attempt_id=sent["attempt"]["id"])
            self.sim("reconcile", **ids)
            check = self.sim("check_reply", **ids, cash=cash, reply={})["check"]
            self.assertEqual(check["status"], "quarantined")
            self.assertEqual(check["local"]["floor_status"], expected)
            self.assertEqual(check["local"]["shortfall"], 0)

    def test_pinned_child_builder_preserves_urgent_warnings_without_trusting_route(self):
        import importlib.util
        import os
        import subprocess
        import sys
        if not importlib.util.find_spec("hermes_cli"):
            self.skipTest("Optional Hermes v1.0.4 child result integration")
        self.settle()
        script = """
import json, sys
from types import SimpleNamespace
from agent.subagents.child_run import _build_result_entry, _SchemaOutcome
child = SimpleNamespace(provider="simulated", model="fixture-v1",
                        _delegate_route=dict(backend="fixture", label="sim-single"))
summary = sys.stdin.read()
for valid, done in [(True, True), (False, True), (True, False)]:
    result = dict(final_response=summary, api_calls=1, completed=done)
    print(json.dumps(_build_result_entry(child, result, 0, 1.0, _SchemaOutcome({}, valid, [], 0))))
"""
        with tempfile.TemporaryDirectory() as home:
            output = subprocess.check_output([sys.executable, "-IB", "-c", script],
                input=self.reply["summary"], text=True, cwd=home,
                env=dict(HOME=home, HERMES_HOME=home, LANG="C.UTF-8", PATH=os.defpath))
        valid, broken, exhausted = [json.loads(line) for line in output.splitlines()]
        self.assertEqual([broken["status"], exhausted["status"]], ["completed"] * 2)
        def inspect(entry):
            return self.sim("check_reply", **self.ids, cash=self.cash, reply=entry,
                            envelope="hermes-v1.0.4")["check"]
        self.assertEqual(inspect(valid)["status"], "consistent_fixture")
        for entry in (broken, exhausted, dict(valid, route=None), dict(valid, task_index=True),
                      dict(valid, tool_trace=["other"]), dict(valid, missed_steer="ignored"),
                      dict(valid, route=dict(valid["route"], fallback_activated=True)),
                      dict(valid, schema_retries=1), dict(valid, summary_truncated=True)):
            check = inspect(entry)
            self.assertEqual(check["status"], "quarantined")
            self.assertEqual(check["local"]["shortfall"], 50)


class ResourcePressure(SimulationCase):
    def test_s045_three_teams_cannot_multiply_caps(self):
        self.start(call_limit=4, credit_limit=100)
        cases = [self.case, self.create(), self.create()]
        def request(n):
            return self.reserve(task=f"request-{n}", case_id=cases[n % 3],
                                route="sim-single" if n % 2 else "sim-retry")
        with ThreadPoolExecutor(5) as pool:
            rows = list(pool.map(request, range(15)))
        active = [r for r in rows if r["state"] == "reserved"]
        self.assertLessEqual(len(active), 3)
        self.assertGreaterEqual(len(active), 2)
        self.assertLessEqual(sum(r["max_calls"] for r in active), 4)
        self.assertLessEqual(sum(r["max_credits"] for r in active), 100)
        self.assertTrue(all(r["state"] in ("queued", "reserved") for r in rows))
        for change in (dict(parent=active[0]["id"]), dict(route="hidden-usage"),
                       dict(max_calls=0), dict(tools=["spawn"])):
            with self.assertRaises(ValueError):
                self.reserve(**change)


class RestoredRun(SimulationCase):
    def test_expiry_survives_restore_and_clock_rollback(self):
        from pathlib import Path
        import shutil
        self.start()
        self.reserve()
        path = Path(self.home) / "private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home) / "backup")
        self.now += timedelta(seconds=101)
        self.assertEqual(self.sim("status")["budget"]["state"], "expired")
        shutil.copyfile(backup, path)
        self.now -= timedelta(seconds=100)
        self.assertEqual(self.sim("status")["budget"]["state"], "stopped")
        with self.assertRaises(ValueError):
            self.reserve()
