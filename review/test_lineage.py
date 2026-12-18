from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import tempfile
import unittest

from council import brief
from council.store import ledger


class SourceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.create()
        self.other = self.create()

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="client", purpose="sale",
                         question="آیا این نقل‌قول معتبر است؟", save_local=True)["case_id"]

    def request(self, action, source_id, **args):
        case = args.pop("case_id", self.case)
        if action != "trace":
            args.setdefault("if_version", self.call(op="view", case_id=case)["current_version"])
            args.setdefault("save_local", True)
        return self.call(op="lineage", action=action, case_id=case, source_id=source_id, **args)

    def register(self, alias, origin="observed", parents=None, **args):
        return self.request("register", alias, origin=origin,
                            parents=[] if parents is None else parents, **args)

    def test_synthetic_chain_mixed_ancestry_and_no_raw_content(self):
        self.register("customer", "synthetic")
        self.register("interview")
        for i in range(5):
            self.register(f"agent{i}", "derived", ["customer" if not i else f"agent{i-1}"])
        self.register("claim", "derived", ["interview", "agent4", "agent0"])
        trace = self.request("trace", "customer")
        self.assertEqual(len(trace["affected"]), 7)
        self.assertEqual({row["state"] for row in trace["affected"]}, {"quarantined"})
        self.assertEqual(self.request("trace", "claim")["roots"], ["customer", "interview"])
        with self.assertRaises(ValueError):
            self.register("customer")
        with self.assertRaises(ValueError):
            self.call(op="record", case_id=self.case, if_version=9, save_local=True,
                      source="customer", body="fabricated", kind="observation", mechanism="price")
        self.assertEqual(self.call(op="view", case_id=self.case)["notes"], [])

    def test_invalid_registration_rolls_back(self):
        for fields in (dict(origin="derived"), dict(parents=["unknown"]),
                       dict(origin="derived", parents=["bad"]), dict(save_local=1),
                       dict(if_version=True), dict(body="fabricated"), dict(origin="agent")):
            with self.assertRaises(ValueError):
                self.register("bad", **fields)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        self.register("one")
        with self.assertRaises(ValueError):
            self.register("dup", "derived", ["one", "one"])
        with self.assertRaises(ValueError):
            self.register("two", "derived", ["one"], case_id=self.other)
        with self.assertRaises(ValueError):
            self.request("trace", "one", case_id=self.other)

    def test_version_race_and_preexisting_source(self):
        def attempt(alias):
            try:
                return self.register(alias, if_version=1)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(bool(x) for x in pool.map(attempt, ("a", "b"))), 1)
        self.call(op="record", case_id=self.case, if_version=2, save_local=True,
                  source="old", body="historical", kind="observation", mechanism="price")
        with self.assertRaises(ValueError):
            self.register("old", "synthetic")

    def admit(self, alias, **args):
        defaults = dict(kind="observation", mechanism="price", body="قیمت بررسی شد",
                        confirm="admit-local")
        return self.request("admit", alias, **{**defaults, **args})

    def after(self, days):
        return (self.now + timedelta(days=days)).isoformat()

    def recall(self):
        return self.call(op="recall", case_id=self.other, mechanisms=["price"], query="قیمت")["notes"]

    def preview(self, note):
        with ledger(self.home, clock=lambda: self.now) as store:
            return brief.prepare(store, case_id=self.other, question="How much?", mechanisms=["price"],
                                 provider="fixture", model="demo", expires_at=self.after(1),
                                 note_ids=[note])

    def test_quarantine_reaches_fts_handoff_and_replacement_needs_new_consent(self):
        self.register("sim", "synthetic")
        self.register("copy", "derived", ["sim"])
        for alias, kind in (("sim", "observation"), ("copy", "belief")):
            with self.assertRaises(ValueError):
                self.admit(alias, kind=kind, body="fabricated", share_until=self.after(5))
        with ledger(self.home) as store:
            self.assertNotIn("fabricated", "".join(store.db.iterdump()))
        self.assertEqual(self.recall(), [])
        self.register("real")
        for change in (dict(confirm=True), dict(save_local=False), dict(kind="lesson")):
            with self.assertRaises(ValueError):
                self.admit("real", **change)
        ref = self.admit("real", share_until=self.after(3))["note_id"]
        self.assertEqual([n["note_id"] for n in self.recall()], [ref])
        self.assertIn("قیمت", self.preview(ref)["prompt"])
        with self.assertRaises(ValueError):
            self.admit("real")

    def test_parent_bounds_and_no_manual_relabelling(self):
        self.register("interview")
        self.register("copy", "derived", ["interview"])
        with self.assertRaises(ValueError):
            self.admit("copy", kind="belief")
        ref = self.admit("interview", share_until=self.after(2), valid_until=self.after(3))
        for args in (dict(kind="observation"), dict(kind="belief", valid_until=self.after(4)),
                     dict(kind="belief", share_until=self.after(3)), dict(kind="belief")):
            with self.assertRaises(ValueError):
                self.admit("copy", **args)
        for op, args in (("revise", dict(note_id=ref["note_id"], kind="observation")),
                         ("record", dict(kind="lesson", basis_id=ref["note_id"],
                                         exception="samples", valid_until=self.after(2)))):
            with self.assertRaises(ValueError):
                self.call(op=op, case_id=self.case, if_version=ref["version"], save_local=True,
                          source="other", body="changed", mechanism="price", **args)
        self.admit("copy", kind="belief", valid_until=self.after(3), share_until=self.after(2))
        self.assertEqual(len(self.recall()), 2)
        self.now += timedelta(days=2)
        self.assertFalse(self.recall())

    def test_withdrawal_blocks_older_cutoffs_and_leaves_other_parent_intact(self):
        for alias in ("A", "B"):
            self.register(alias)
            self.admit(alias, share_until=self.after(3))
        self.register("joint", "derived", ["A", "B"])
        joint = self.admit("joint", kind="belief", share_until=self.after(3))
        self.register("next", "derived", ["joint"])
        last = self.admit("next", kind="dissent", share_until=self.after(3))
        self.preview(last["note_id"])
        before = self.after(0)
        self.now += timedelta(hours=1)
        self.request("withdraw", "A", confirm="withdraw-source")
        self.assertEqual([r["source"] for r in self.recall()], ["B"])
        old = self.call(op="view", case_id=self.case, known_at=before)
        self.assertEqual([n["source"] for n in old["notes"]], ["B"])
        self.assertEqual({r["state"] for r in self.request("trace", "A")["affected"]},
                         {"withdrawn"})
        for note in (joint, last):
            with self.assertRaises(brief.UnavailableSelection):
                self.preview(note["note_id"])
        self.assertEqual(self.register("later", "derived", ["next"])["state"], "quarantined")

    def test_forget_requires_explicit_subtree_and_removes_only_dependents(self):
        self.register("root")
        root = self.admit("root")
        self.register("other")
        self.admit("other")
        self.register("child", "derived", ["root", "other"])
        self.admit("child", kind="belief", body="private conclusion")
        with self.assertRaises(ValueError):
            self.call(op="forget", case_id=self.case, note_id=root["note_id"],
                      if_version=7, confirm="delete-note")
        with self.assertRaises(ValueError):
            self.request("forget", "root", confirm="delete-note")
        deleted = self.request("forget", "root", confirm="delete-lineage")
        self.assertEqual(deleted["deleted_sources"], 2)
        with self.assertRaises(ValueError):
            self.request("trace", "child")
        self.assertEqual(len(self.request("trace", "other")["affected"]), 1)
        with ledger(self.home) as store:
            self.assertNotIn("private conclusion", "".join(store.db.iterdump()))
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())
        self.call(op="forget", case_id=self.case, if_version=8, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertNotIn(self.case, "".join(store.db.iterdump()))

    def test_inventory_recovers_quarantine_and_edges_without_note_content(self):
        def inventory(case_id):
            return self.call(op="lineage", action="list", case_id=case_id)
        self.assertEqual(inventory(self.case)["sources"], [])
        self.register("sim", "synthetic")
        self.register("real")
        note = self.admit("real", body="confidential")
        self.register("joint", "derived", ["sim", "real"])
        result = inventory(self.case)
        self.assertEqual(result["version"], 5)
        self.assertEqual([s["source_id"] for s in result["sources"]], ["sim", "real", "joint"])
        self.assertEqual(result["sources"][1]["note_id"], note["note_id"])
        self.assertEqual(result["sources"][2]["parents"], ["real", "sim"])
        self.assertNotIn("confidential", str(result))
        self.assertEqual(inventory(self.other)["sources"], [])
        self.assertEqual(self.request("trace", "sim")["affected"][-1], result["sources"][2])
        self.call(op="forget", case_id=self.case, if_version=5, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())
            self.assertNotIn(self.case, "".join(store.db.iterdump()))

    def test_leaf_delete_and_lesson_withdrawal(self):
        self.register("invoice")
        self.admit("invoice", kind="outcome", share_until=self.after(4))
        self.register("rule", "derived", ["invoice"])
        with self.assertRaises(ValueError):
            self.admit("rule", kind="lesson", basis="unknown", exception="paid",
                       valid_until=self.after(3))
        lesson = self.admit("rule", kind="lesson", basis="invoice", exception="paid",
                            valid_until=self.after(3), share_until=self.after(2))
        self.preview(lesson["note_id"])
        self.request("withdraw", "invoice", confirm="withdraw-source")
        self.assertFalse(self.recall())
        with self.assertRaises(brief.UnavailableSelection):
            self.preview(lesson["note_id"])
        self.call(op="forget", case_id=self.case, if_version=6, note_id=lesson["note_id"],
                  confirm="delete-note")
        self.assertEqual(len(self.request("trace", "invoice")["affected"]), 1)

    def test_leaf_erase_survives_pre_admission_restore(self):
        from pathlib import Path
        import shutil
        self.register("leaf")
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        leaf = self.admit("leaf")
        self.call(op="forget", case_id=self.case, if_version=3, note_id=leaf["note_id"],
                  confirm="delete-note")
        shutil.copyfile(backup, path)
        with self.assertRaises(ValueError):
            self.request("trace", "leaf")
        with self.assertRaises(ValueError):
            self.register("leaf")

    def test_erased_simulated_aliases_cannot_be_relabelled(self):
        self.register("sim", "synthetic")
        self.register("echo", "derived", ["sim"])
        self.request("forget", "sim", confirm="delete-lineage")
        for alias in ("sim", "echo"):
            with self.assertRaises(ValueError):
                self.register(alias)
            with self.assertRaises(ValueError):
                self.call(op="record", case_id=self.case, if_version=4, save_local=True,
                          source=alias, kind="observation", body="PRIVATE", mechanism="sales")
        self.register("echo", case_id=self.other)
        self.register("fresh")

    def test_withdrawal_survives_restore_before_registration(self):
        from pathlib import Path
        import shutil
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.register("prior")
        self.register("copy", "derived", ["prior"])
        self.request("withdraw", "prior", confirm="withdraw-source")
        shutil.copyfile(backup, path)
        for alias in ("prior", "copy"):
            with self.assertRaises(ValueError):
                self.register(alias)
        self.register("replacement")

    def test_quarantine_survives_restore_before_registration_even_without_erasure(self):
        import shutil
        from pathlib import Path
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.register("customer", "synthetic")
        self.register("copy", "derived", ["customer"])
        shutil.copyfile(backup, path)
        for alias in ("copy", "customer"):
            with self.assertRaises(ValueError):
                self.register(alias)
        self.register("independent")

    def test_aggregate_derivatives_stay_restricted_on_restore(self):
        import shutil
        from pathlib import Path
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.register("member", "aggregate")
        self.register("summary", "derived", ["member"])
        self.register("profile", "derived", ["summary"])
        with self.assertRaises(ValueError):
            self.admit("summary", kind="belief")
        shutil.copyfile(backup, path)
        for alias in ("member", "summary", "profile"):
            with self.subTest(alias=alias), self.assertRaises(ValueError):
                self.register(alias)
        self.register("independent")
