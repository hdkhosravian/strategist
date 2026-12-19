"""Cross-component audit regressions. Use synthetic journals and mocked delivery only."""
from contextlib import closing
from datetime import timedelta
import hmac
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from review import test_jobs, test_outcomes, test_handoff, test_registry
from examples.improvement import compare, fixtures, propose, warnings
from review.sandbox import requires_seccomp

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
        with closing(sqlite3.connect(Path(r.home) / "private/council.sqlite3")) as db, db:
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
        with closing(sqlite3.connect(r.home / "revocations.sqlite3")) as db, db:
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
    @requires_seccomp
    def test_terminal_lineage_across_edit_expiry_and_cancel(self):
        for terminal in ("edit", "cancel", "expiry", "invalidate"):
            with self.subTest(terminal=terminal):
                r = self.fresh()
                compare(r.send, END)
                if terminal == "edit":
                    from council.store import ledger
                    with ledger(r.home) as store, store.db:
                        store._advance(r.common["case_id"], 1, START)
                    r.common["if_version"] = 2
                elif terminal == "expiry":
                    r.now = END
                    r.send(action="status")
                elif terminal == "cancel":
                    r.send(action="cancel")
                else:
                    r.send(action="invalidate", family="reverse")
                r.send(action="withdraw")
                with patch("council.registry.trial.run", return_value=[True]) as worker:
                    with self.assertRaises(ValueError):
                        propose(lambda **kw: r.send(ref="alias", **kw), "2026-03-01T00:00Z")
                    worker.assert_not_called()

    @requires_seccomp

    def test_sibling_contamination_and_cancelled_withdrawal(self):
        for action in ("invalidate", "withdraw"):
            r = self.fresh()
            compare(r.send, END)
            other = lambda **kw: r.send(ref="other", **kw)
            report = compare(other, END)
            if action == "withdraw":
                r.send(action="cancel")
                r.send(action="withdraw")
            else:
                r.send(action="invalidate", family="reverse")
            with self.assertRaises(ValueError):
                other(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")

    def test_warning_aliases_registration_and_coverage(self):
        r = self.fresh()
        data = warnings()
        def register(ref):
            return r.send(ref=ref, action="register_warnings", observations=data,
                          confirm="synthetic-only", expires=END)["registration"]
        first = register("trial")
        self.assertNotEqual(first, register("other"))
        metrics = r.send(action="score", registration=first, observations=data)
        self.assertEqual(metrics["coverage"]["second"]["completed"], 4)
        r.send(action="withdraw")
        for item in data:
            item["family"] += "2"
        with self.assertRaises(ValueError):
            register("another")

    @requires_seccomp

    def test_family_normalization_and_status_mask(self):
        r = self.fresh()
        candidate = propose(r.send, END)["candidate"]
        data = fixtures()
        data[1]["family"] = data[0]["family"].upper()
        with self.assertRaises(ValueError):
            r.send(action="freeze", fixtures=data, candidate=candidate)
        reg = r.send(action="freeze", fixtures=fixtures(), candidate=candidate,
                     reviewers=["r1", "r2", "judge"])
        r.send(action="evaluate", fixtures=fixtures(), registration=reg["registration"])
        status = r.send(action="status")
        self.assertNotIn("allocation", status)
        self.assertNotIn("expected", str(status))

    def test_late_review_and_prospective_effect(self):
        r = self.fresh()
        r.grant("feed")
        item = dict(action="check", available=True, source="port", origin="notice",
                    stage="settlement", occurred=END, published=START, known=START, value=1)
        with self.assertRaises(ValueError):
            r.send(**item)
        item.update(stage="announcement", occurred=START, effective=END)
        self.assertEqual(r.send(**item)["result"], "notice")
        self.assertEqual(r.send(**dict(item, origin="NOTICE"))["result"], "duplicate")
        self.assertEqual(r.send(**dict(item, origin="other", value=2))["result"], "conflict")
        self.assertIn("conflict", str(r.send(action="status")))
        r.send(action="ack", receipt=1)
        r.now = END
        self.assertEqual(r.send(action="status")["disposition"]["acknowledged"], 1)
        with self.assertRaises(ValueError):
            r.send(action="not-a-command", unexpected=True)

    @requires_seccomp

    def test_weekly_veto_and_currency(self):
        r = self.fresh()
        report = compare(r.send, END)
        approval = dict(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
        fields = dict(r.common, op="weekly", action="open", authority="signed",
                      minutes={"2026-01-05": 840}, limit_minutes=720, confirm="set-weekly-limit")
        from council.store import ledger
        from datetime import datetime
        fields.pop("ref")
        with ledger(r.home, clock=lambda: datetime.fromisoformat(START.replace("Z", "+00:00"))) as s:
            s.execute(fields)
        with self.assertRaises(ValueError):
            r.send(**approval)
        r = self.fresh()
        report = compare(r.send, END)
        r.send(**dict(approval, receipt=report["receipt"], capability=report["release"]))
        r.send(action="open", session="pilot")
        with self.assertRaises(ValueError):
            r.send(action="decide", session="pilot", packet=dict(fixtures()[0]["packet"], unit="EUR"))

    def test_scoped_review_persists_case_state_and_exhaustion(self):
        r = self.fresh()
        scope = dict(goods="grain", port="north", transaction="A")
        r.send(action="authorize", kind="feed", source="agency", due=START, lock=END,
               expires=END, attempts=1, scope=scope, confirm="local-review")
        event = dict(action="check", source="agency", origin="document", stage="execution",
                     occurred=START, known=START, published=START, value=1, available=True)
        with self.assertRaises(ValueError):
            r.send(**event, scope=dict(scope, transaction="B"))
        receipt = r.send(**event, scope=scope)
        self.assertIn("presented", receipt)
        with self.assertRaises(ValueError):
            r.send(**event, scope=scope)
        from council.store import ledger
        from datetime import datetime
        with ledger(r.home, clock=lambda: datetime.fromisoformat(START.replace("Z", "+00:00"))) as s:
            view = dict(op="view", case_id=r.common["case_id"])
            self.assertEqual(s.execute(view)["reviews"], {"pending": 1})
            r.send(action="ack", receipt=1)
            self.assertEqual(s.execute(view)["reviews"], {"acknowledged": 1})

    def test_presentation_crosses_lock(self):
        from council.store import ledger
        from datetime import datetime
        r = self.fresh()
        r.grant()
        clocks = iter(datetime.fromisoformat(t.replace("Z", "+00:00"))
                      for t in (START, "2026-01-06T00:00Z"))
        with ledger(r.home, clock=clocks.__next__) as s:
            receipt = s.execute(dict(r.common, action="check", available=True))
        self.assertEqual((receipt["result"], receipt["seconds_left"]), ("remedy", 0))
        self.assertLess(receipt["reviewed"], receipt["presented"])

    def test_expiry_during_final_binding(self):
        from datetime import datetime
        from council import cli, store
        r = self.fresh(test_handoff.HandoffTests)
        bind = cli._bind
        samples = []
        def delayed(home, preview):
            samples.append(1)
            if len(samples) == 2:
                s.clock = lambda: datetime.fromisoformat(r.fields["expires_at"])
            return bind(home, preview)
        with store.ledger(r.home) as s, patch.object(cli, "_bind", delayed):
            from contextlib import nullcontext
            with patch.object(cli, "ledger", return_value=nullcontext(s)), self.assertRaises(ValueError):
                r.invoke("advise", r.approved)
            self.assertFalse(s.db.execute("SELECT 1 FROM protection.revocations WHERE action='handoff-uncertain'").fetchone())
        r.process.assert_not_called()

    def test_mandate_weekly_veto(self):
        from review.test_mandate import Mandates
        r = self.fresh(Mandates)
        r.change("cost")
        r.call(op="weekly", action="open", case_id=r.ref, if_version=r.version, save_local=True,
               authority="signed", minutes={"2026-12-07": 840}, limit_minutes=720,
               confirm="set-weekly-limit")
        result = r.op("rank", note_ids=r.ids)
        self.assertEqual(result["leading"], [])
        self.assertIn("weekly", result["blockers"])

    def test_receipt_must_precede_reconciliation(self):
        r = self.fresh(test_jobs.Jobs)
        auth = r.dispatch()
        r.job("deliver", payload=test_jobs.bid(), **auth)
        r.job("reconcile", job_id=auth["job_id"])
        r.now += timedelta(seconds=2)
        with closing(sqlite3.connect(Path(r.home) / "private/council.sqlite3")) as db, db:
            db.execute("UPDATE job_receipts SET at=?", ((r.now-timedelta(seconds=1)).isoformat(timespec="microseconds"),))
        with self.assertRaises(ValueError):
            r.job("status", job_id=auth["job_id"])

    @requires_seccomp

    def test_unregistered_pilot_combination(self):
        r = self.fresh()
        report = compare(r.send, END)
        r.send(action="approve", receipt=report["receipt"], capability=report["release"],
               confirm="synthetic-canary")
        r.send(action="open", session="pilot")
        unseen = dict(fixtures()[0]["packet"], direction="owner_pays")
        with self.assertRaises(ValueError):
            r.send(action="decide", session="pilot", packet=unseen)

    def test_legacy_inventory_returns_block_financial_recommendation(self):
        from review.test_scenario import Scenario
        r = self.fresh(Scenario)
        for world in r.plan["worlds"].values():
            world["market"]["events"] = [dict(turn=2, returns=1)]
        r.prepare()
        result = r.send("run", if_turn=0)
        self.assertFalse(result["comparison"]["choices"])
        for branch in result["paths"]["control"].values():
            self.assertIn("unpriced_return", branch["blocked"])
