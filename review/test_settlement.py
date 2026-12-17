from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger


class Settlement(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.call(op="create", language="fa", scope="demo", purpose="sale",
                              question="تسویه", save_local=True)["case_id"]
        self.version = 1

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def write(self, **args):
        result = self.call(case_id=self.case, if_version=self.version, save_local=True, **args)
        self.version = result["version"]
        return result

    def source(self, name, parents=(), kind="observation", **args):
        fields = dict(op="lineage", source_id=name)
        self.write(**fields, action="register", origin="derived" if parents else "observed",
                   parents=list(parents))
        return self.write(**fields, action="admit", kind=kind, mechanism="settlement",
                          confirm="admit-local", body="PRIVATE", **args)["note_id"]

    def plan(self, contract, group="retail"):
        self.source(contract)
        return self.write(op="settlement", action="plan", source_id=contract, group=group,
            contract=contract, accepted_at="2026-12-03T12:00Z", payable_at="2026-12-06T15:00Z",
            unit="toman", opening=12, floor=5, incoming=20, payment=15, rials_per_toman=10,
            confirm="review-contract")

    def notice(self, name, **overrides):
        self.source(name)
        args = dict(op="settlement", action="notice", source_id=name, group="retail",
            effective="2026-12-02T00:00Z", until="2027-01-01T00:00Z", grandfathered=["old"],
            calendar={f"2026-12-{i:02}": i not in (4, 5, 7) for i in range(3, 12)},
            cutoff_hour=12, confirm="approve-notice")
        return self.write(**{**args, **overrides})

    def screen(self, **kwargs):
        return self.call(op="settlement", action="review", case_id=self.case, **kwargs)["plans"]

    def test_late_notice_closure_cutoff_exception_and_replay(self):
        self.plan("new")
        self.plan("old")
        self.plan("other", "wholesale")
        old = self.screen()
        self.assertEqual(old["new"]["shortfall_rial"], 0)
        cutoff = self.now.isoformat()
        self.now += timedelta(days=8)
        self.notice("notice")
        result = self.screen()
        self.assertEqual(result, self.screen())
        self.assertEqual(old, self.screen(known_at=cutoff))
        self.assertEqual(result["new"]["due_at"][:10], "2026-12-10")
        self.assertEqual(result["new"]["shortfall_rial"], 80)
        self.assertEqual(result["old"]["rule"], "grandfathered")
        self.assertEqual(result["other"], old["other"])
        self.assertNotIn("PRIVATE", str(result))
        self.notice("conflict", grandfathered=[])
        self.assertEqual(self.screen()["old"]["state"], "hold")
        self.notice("fix", replaces="conflict")
        self.assertEqual(self.screen()["old"]["rule"], "grandfathered")

    def test_supersession_and_lost_notice_fail_closed(self):
        self.plan("new")
        lesson = self.source("rule", ["new"], "lesson", basis="new", exception="change",
                             valid_until="2027-09-01T00:00Z")
        self.source("summary", ["rule"], "belief", valid_until="2027-09-01T00:00Z")
        before = self.now.isoformat()
        path = self.home/"private/council.sqlite3"
        backup = shutil.copyfile(path, self.home/"backup")
        self.now += timedelta(days=1)
        self.notice("missing", calendar={})
        self.assertEqual(self.screen()["new"]["state"], "hold")
        self.assertEqual(len(self.call(op="recall", case_id=self.case)["notes"]), 2)
        self.assertIn(lesson, str(self.call(op="view", case_id=self.case, known_at=before)))
        self.write(op="lineage", action="withdraw", source_id="missing", confirm="withdraw-source")
        self.assertEqual(self.screen()["new"]["state"], "hold")
        shutil.copyfile(backup, path)
        with self.assertRaises(ValueError):
            self.screen()
        self.assertNotIn(lesson, str(self.call(op="recall", case_id=self.case)))

    def test_calendar_unknown_scope_expiry_and_erasure(self):
        self.plan("new")
        lesson = self.source("rule", ["new"], "lesson", basis="new", exception="change",
                             valid_until="2027-09-01T00:00Z")
        self.now += timedelta(days=2)
        self.notice("unsure", grandfathered=None)
        self.assertEqual(self.screen()["new"]["reason"], "calendar_or_scope_unknown")
        self.assertNotIn(lesson, str(self.call(op="recall", case_id=self.case)))
        self.notice("correct", replaces="unsure", cutoff_hour=13)
        self.assertEqual(self.screen()["new"]["due_at"][:10], "2026-12-09")
        self.now += timedelta(days=45)
        self.assertIn(lesson, str(self.call(op="recall", case_id=self.case)))
        self.write(op="lineage", action="forget", source_id="correct", confirm="delete-lineage")
        with self.assertRaises(ValueError):
            self.screen()
        with ledger(self.home) as store:
            self.assertIsNone(store.db.execute(
                "SELECT details FROM settlement_entries WHERE evidence IS NULL").fetchone()[0])
        result = self.call(op="forget", case_id=self.case, if_version=self.version, confirm="delete-case")
        self.assertEqual(result["inventory"]["removed"]["settlements"], 3)

    def test_withdrawn_contract_never_appears_even_in_historical_reports(self):
        self.plan("confidential")
        self.plan("public")
        cutoff = self.now.isoformat()
        self.now += timedelta(hours=1)
        self.write(op="lineage", action="withdraw", source_id="confidential", confirm="withdraw-source")
        for options in ({}, {"known_at": cutoff}):
            report = self.call(op="settlement", action="review", case_id=self.case, **options)
            self.assertNotIn("confidential", str(report))
            self.assertEqual(report["withheld_plans"], 1)
            self.assertEqual(report["plans"]["public"]["state"], "within_floor")

    def test_recipient_notice_suspends_incoming_rule_and_summary_only_here(self):
        window = dict(valid_until="2027-09-01T00:00Z", share_until="2027-09-01T00:00Z")
        self.source("prior", **window)
        lesson = self.source("rule", ["prior"], "lesson", basis="prior", exception="change", **window)
        summary = self.source("summary", ["rule"], "belief", **window)
        original = self.case
        self.case = self.call(op="create", language="en", scope="demo", purpose="sale",
                              question="Payment", save_local=True)["case_id"]
        self.version = 1

        def recalled(ref):
            return {n["note_id"] for n in self.call(op="recall", case_id=ref,
                                                   mechanisms=["settlement"])["notes"]}

        self.assertTrue({lesson, summary} <= recalled(self.case))
        self.now += timedelta(days=2)
        self.notice("updated")
        self.assertFalse({lesson, summary} & recalled(self.case))
        self.assertTrue({lesson, summary} <= recalled(original))
        self.now += timedelta(days=40)
        self.assertTrue({lesson, summary} <= recalled(self.case))
