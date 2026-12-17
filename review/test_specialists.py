from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger


def example(day, eligible=False, expiry=None):
    return dict(family=f"lot-{day}", eligible=eligible,
                input=dict(transport=True, certificate=bool(expiry), through=expiry,
                           arrival=f"2026-12-{day:02d}T12:00Z"))


class Specialists(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.end = "2026-12-20T12:00Z"
        self.ref = self.call(op="create", language="fa", scope="demo", purpose="sale",
                             question="کنترل زنجیره سرد", save_local=True)["case_id"]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def act(self, action, **args):
        params = dict(op="specialist", action=action, case_id=self.ref, if_version=1)
        if action != "draft":
            params["pilot_id"] = self.pilot
        return self.call(**{**params, **args})

    def draft(self, **args):
        fields = dict(gap="cold-chain", save_local=True, expires_at=self.end,
                      examples=[example(2), example(3)])
        self.pilot = self.act("draft", **{**fields, **args})["pilot_id"]

    def approve(self):
        self.draft()
        result = self.act("evaluate", examples=[example(6, True, self.end), example(20, False, self.end)])
        stats = result["comparison"]
        self.assertEqual((stats["ordinary_correct"], stats["specialist_correct"]), (1, 2))
        with self.assertRaises(ValueError):
            self.act("promote", confirm="approve-local-pilot", digest="tampered")
        self.act("promote", confirm="approve-local-pilot", digest=stats["digest"])

    def test_measured_scoped_pilot_and_restore(self):
        self.approve()
        self.assertFalse(self.act("status")["role"]["network"])
        for day in (4, 21):
            check = self.act("check", sample=example(day, expiry=self.end)["input"])
            self.assertEqual(check["certificate_screen"], day == 4)
        with self.assertRaises(ValueError):
            self.act("check", sample=dict(example(7)["input"], tool="browse"))
        path = self.home / "private/council.sqlite3"
        backup = self.home / "copy"
        shutil.copyfile(path, backup)
        self.act("retire", confirm="retire-pilot")
        shutil.copyfile(backup, path)
        self.assertEqual(self.act("status")["state"], "retired")
        with self.assertRaises(ValueError):
            self.act("check", sample=example(8)["input"])
        result = self.call(op="forget", case_id=self.ref, if_version=1, confirm="delete-case")
        self.assertEqual(result["inventory"]["removed"]["pilots"], 1)

    def test_single_error_duplicate_groups_and_harm(self):
        self.assertFalse(self.act("draft", gap="unit-only")["pilot_created"])
        with self.assertRaises(ValueError):
            self.draft(examples=[example(2)])
        self.draft()
        with self.assertRaises(ValueError):
            self.draft()
        for row in (example(2), dict(example(2), family="new"), dict(example(8), family="Lot-3")):
            with self.assertRaises(ValueError):
                self.act("evaluate", examples=[row, example(10)])
        unfavorable = self.act("evaluate", examples=[example(7), example(8, True), example(9)])
        self.assertEqual(unfavorable["state"], "rejected")
        with self.assertRaises(ValueError):
            self.act("promote", confirm="approve-local-pilot", digest=unfavorable["comparison"]["digest"])

    def test_tie_or_missing_positive_never_qualifies(self):
        for pair in ([example(5), example(6)], [example(4, True, self.end), example(7, True, self.end)]):
            self.draft()
            self.assertEqual(self.act("evaluate", examples=pair)["state"], "rejected")
            self.act("retire", confirm="retire-pilot")

    def test_expiry_and_case_change(self):
        self.approve()
        self.now += timedelta(days=20)
        with self.assertRaises(ValueError):
            self.act("check", sample=example(2)["input"])
        self.call(op="mandate", action="change", if_version=1, case_id=self.ref,
                  objective="cost", save_local=True, confirm="set-objective")
        self.assertFalse(self.act("status", if_version=2)["current"])
