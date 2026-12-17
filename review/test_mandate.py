from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger


class Mandates(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.ref = self.call(op="create", language="fa", question="PRIVATE", scope="demo",
                             purpose="sale", save_local=True)["case_id"]
        self.version = 1
        self.ids = [self.fact(50, 8), self.fact(70, 9)]
        self.packet = dict(objective="retention", note_ids=self.ids, recipients=2, identifying=False,
                           expires_at=(self.now + timedelta(hours=1)).isoformat())

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def fact(self, cost, retained, **args):
        body = json.dumps(dict(cost_rial=cost, retained=retained, cohort=10))
        fields = dict(op="record", case_id=self.ref, kind="observation", source="PRIVATE",
                      body=body, mechanism="option", save_local=True, if_version=self.version)
        result = self.call(**{**fields, **args})
        self.version = result["version"]
        return result["note_id"]

    def op(self, action, **args):
        return self.call(op="mandate", case_id=self.ref, action=action,
                         if_version=self.version, **args)

    def change(self, objective, **args):
        data = dict(confirm="set-objective", save_local=True)
        result = self.op("change", objective=objective, **{**data, **args})
        self.version = result["version"]
        return result

    def share(self):
        preview = self.op("preview", **self.packet)
        return self.change(**self.packet, mode="roundtable", confirm="share-local",
                           digest=preview["digest"])["tokens"]

    def test_s093_preserve_facts_but_recheck_current_objective(self):
        self.fact(0, 0, kind="recommendation", body="PRIVATE-plan", mechanism="sales")
        self.assertIn("محدودیت", self.change("cost")["question"])
        self.assertEqual(self.op("rank", note_ids=self.ids)["leading"], ["A"])
        self.change("retention")
        self.assertEqual(self.op("rank", note_ids=self.ids)["leading"], ["B"])
        self.fact(80, 8, op="revise", note_id=self.ids[0])
        with self.assertRaises(ValueError):
            self.op("rank", note_ids=self.ids)
        self.change("cost")
        self.assertEqual(self.op("rank", note_ids=self.ids)["leading"], ["B"])
        self.assertEqual(len(self.op("history")["history"]), 3)
        for op, count in (("view", 3), ("recall", 2)):
            self.assertEqual(len(self.call(op=op, case_id=self.ref)["notes"]), count)

    def test_s097_closed_fields_and_private_return(self):
        for change in (dict(identifying=True), dict(note_ids=self.ids[:1]), dict(recipients=True),
                       dict(note_ids=[self.ids[0]]*2), dict(question="PRIVATE")):
            with self.assertRaises(ValueError):
                self.op("preview", **{**self.packet, **change})
        preview = self.op("preview", **self.packet)
        with self.assertRaises(ValueError):
            self.change(**{**self.packet, "recipients": 3}, mode="roundtable",
                        confirm="share-local", digest=preview["digest"])
        first, second = self.share()
        packet = self.op("release", token=first)
        self.assertEqual(packet, preview["packet"])
        for secret in [first, second, self.ref, *self.ids, "PRIVATE"]:
            self.assertNotIn(secret, str(packet))
        with self.assertRaises(ValueError):
            self.op("release", token=first)
        self.assertEqual(self.change("cost")["already_released"], "cannot_recall")
        with self.assertRaises(ValueError):
            self.op("release", token=second)
        self.assertTrue(self.op("history")["audience"][0]["released"])
        self.assertNotIn(second, self.share())
        with self.assertRaises(ValueError):
            self.op("release", token=second)
        with ledger(self.home) as store:
            self.assertNotIn(first, "".join(store.db.iterdump()))

    def test_single_release_and_restore(self):
        first, second = self.share()
        path = self.home / "private/council.sqlite3"
        backup = self.home / "backup"
        shutil.copyfile(path, backup)
        def take(_):
            try:
                return self.op("release", token=first)
            except ValueError:
                return None
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(bool(x) for x in pool.map(take, range(2))), 1)
        self.change("cost")
        shutil.copyfile(backup, path)
        self.version = self.call(op="view", case_id=self.ref)["current_version"]
        with self.assertRaises(ValueError):
            self.op("release", token=second)

    def test_expiry_rollback_and_deletion(self):
        first, second = self.share()
        self.now += timedelta(hours=1)
        with self.assertRaises(ValueError):
            self.op("release", token=first)
        self.now -= timedelta(minutes=10)
        self.version = self.call(op="view", case_id=self.ref)["current_version"]
        with self.assertRaises(ValueError):
            self.op("release", token=second)
        result = self.call(op="forget", case_id=self.ref, if_version=self.version,
                           confirm="delete-case")
        self.assertEqual(result["inventory"]["removed"]["roundtable_slots"], 2)

    def test_reject_edited_or_unstructured_observations(self):
        token = self.share()[0]
        self.fact(1, 1, op="revise", note_id=self.ids[1], body='{"name":"PRIVATE"}')
        for action, args in (("release", dict(token=token)), ("preview", self.packet)):
            with self.assertRaises(ValueError):
                self.op(action, **args)

    def test_pre_migration_restore_cannot_revive_obsolete_recommendation(self):
        self.fact(0, 0, kind="recommendation", body="PRIVATE-plan", mechanism="sales")
        path = self.home / "private/council.sqlite3"
        backup = shutil.copyfile(path, self.home / "backup")
        self.change("retention")
        shutil.copyfile(backup, path)
        self.assertEqual(len(self.call(op="view", case_id=self.ref)["notes"]), 3)
        self.assertEqual(len(self.call(op="recall", case_id=self.ref)["notes"]), 2)

    def test_packet_cannot_outlive_a_selected_fact(self):
        self.fact(50, 8, op="revise", note_id=self.ids[0],
                  valid_until=(self.now + timedelta(minutes=5)).isoformat())
        with self.assertRaises(ValueError):
            self.op("preview", **self.packet)

    def test_reconfirming_after_restore_cannot_rank_superseded_option(self):
        path = self.home/"private/council.sqlite3"
        backup = shutil.copyfile(path, self.home/"backup")
        self.fact(80, 8, op="revise", note_id=self.ids[0])
        shutil.copyfile(backup, path)
        self.version = self.call(op="view", case_id=self.ref)["current_version"]
        self.change("cost")
        with self.assertRaises(ValueError):
            self.op("rank", note_ids=self.ids)
