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
