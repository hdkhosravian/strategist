"""Private, clock-controlled forecast cohorts. No solver or external data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import tempfile
import unittest

from council.store import ledger


class Outcomes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.case = self.create()

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="demo", purpose="sale",
                         question="آیا مشتری تمدید می‌کند؟", save_local=True)["case_id"]

    def at(self, days=0):
        return (self.now + timedelta(days=days)).isoformat()

    def event(self, name="buyer", due=10):
        match = dict(event=name, condition="unchanged", due_at=self.at(due))
        baseline = dict(match, population="retail", rule="renewal", probability="0.5",
                        source="prior-sales")
        return dict(match, probability="0.70", source="register", baseline=baseline)

    def forecast(self, action, **args):
        args.setdefault("case_id", self.case)
        args.setdefault("cohort", "pilot")
        if action not in ("history", "report"):
            args.setdefault("save_local", True)
            args.setdefault("if_version", 1)
        return self.call(op="forecast", action=action, **args)

    def freeze(self, **args):
        options = dict(events=[self.event()], population="retail", rule="renewal", origin="synthetic")
        return self.forecast("freeze", **{**options, **args})

    def act(self, **args):
        fields = dict(event="buyer", chosen="unchanged", actual="unchanged", at=self.at(),
                      source="worklog", if_revision=0)
        return self.forecast("act", **{**fields, **args})

    def test_explicit_freeze_and_exact_baseline_match(self):
        for options in (dict(if_version=True), dict(save_local=1), dict(events=[]),
                        dict(origin="unknown"), dict(events=[self.event(), self.event()]),
                        dict(events=[self.event(due=0)])):
            with self.assertRaises(ValueError):
                self.freeze(**options)
        for field in ("population", "rule", "condition", "due_at", "event"):
            row = self.event()
            row["baseline"][field] = self.at(20) if field == "due_at" else "other"
            with self.assertRaises(ValueError):
                self.freeze(events=[self.event("first"), row])
        for probability in (True, 0.7, "-0.1", "1.01", "NaN"):
            with self.assertRaises(ValueError):
                self.freeze(events=[dict(self.event(), probability=probability)])
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        frozen = self.freeze()
        self.assertEqual(frozen["count"], 1)
        for args in ({}, dict(cohort="another")):
            with self.assertRaises(ValueError):
                self.freeze(**args)
        self.assertEqual(self.call(op="view", case_id=self.case)["notes"], [])

    def test_action_and_decision_are_separate_and_scoped(self):
        self.freeze()
        self.now += timedelta(days=1)
        for args in (dict(case_id=self.create()), dict(at=self.at(-2)), dict(at=self.at(1)),
                     dict(if_revision=False), dict(save_local=False), dict(probability="0.2")):
            with self.assertRaises(ValueError):
                self.act(**args)
        self.act(actual="doubled")
        with self.assertRaises(ValueError):
            self.act()
        history = self.forecast("history", event="buyer")
        self.assertEqual(history["forecast"]["probability"], "0.7")
        action, = history["records"]
        self.assertEqual((action["chosen"], action["actual"]), ("unchanged", "doubled"))
        self.assertEqual(action["revision"], 1)

    def test_concurrent_freeze_and_cascading_delete(self):
        def freeze(_):
            try:
                return self.freeze()
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(bool(x) for x in pool.map(freeze, range(2))), 1)
        self.now += timedelta(days=1)
        self.act()
        self.call(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertNotIn(self.case, "".join(store.db.iterdump()))
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())
