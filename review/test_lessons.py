from datetime import datetime, timedelta, timezone
import tempfile
import unittest

from council import brief
from council.store import ledger


class LessonTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.old = self.create()
        self.bid = self.create(language="en")

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self, **args):
        defaults = dict(language="fa", scope="client", purpose="sale", save_local=True,
                        question="آیا ضمانت هزینه دارد؟")
        return self.call(op="create", **{**defaults, **args})

    def write(self, case, op, action, source_id, **args):
        fields = dict(if_version=case["version"], save_local=True)
        result = self.call(op=op, case_id=case["case_id"], action=action, source_id=source_id,
                           **{**fields, **args})
        case["version"] = result["version"]
        return result

    def after(self, days):
        return (self.now + timedelta(days=days)).isoformat()

    def register(self, case, source, origin="observed", parents=None):
        return self.write(case, "lineage", "register", source, origin=origin, parents=parents or [])

    def sources(self, mechanism="warranty", share=True):
        self.register(self.old, "objection")
        self.warning = self.write(self.old, "lineage", "admit", "objection", kind="dissent",
                                  mechanism=mechanism, body="Unpriced repairs", confirm="admit-local",
                                  share_until=self.after(30) if share else None)
        self.now += timedelta(days=2)
        self.register(self.old, "invoice")
        self.invoice = self.write(self.old, "lineage", "admit", "invoice", kind="outcome",
                                  mechanism="warranty", body="Repair costs", confirm="admit-local",
                                  share_until=self.after(30))
        self.register(self.old, "check", "derived", ["objection", "invoice"])

    def review(self, **args):
        fields = dict(dissent="objection", outcome="invoice", unit="toman", margin_before=100,
                      claims=140, recovered=20, invoiced_at=self.after(-1), valid_until=self.after(15),
                      share_until=self.after(10), confirm="review-warranty")
        return self.write(self.old, "lesson", "review", "check", **{**fields, **args})

    def test_require_earlier_objection_and_matching_mechanism(self):
        self.sources()
        for change in (dict(invoiced_at=self.after(-2)), dict(invoiced_at=self.after(1)),
                       dict(confirm=True), dict(margin_before=True), dict(unit="unspecified"),
                       dict(recovered=141), dict(claims=50), dict(if_version=1),
                       dict(dissent="invoice", outcome="objection")):
            with self.assertRaises(ValueError):
                self.review(**change)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 10)
        result = self.review()
        self.assertEqual((result["margin_after"], result["unit"]), (-20, "toman"))
        self.assertEqual(result["status"], "provisional")
        with self.assertRaises(ValueError):
            self.review()
        with ledger(self.home, clock=lambda: self.now) as store:
            view = brief.prepare(store, case_id=self.bid["case_id"], question="Check this bid",
                                 mechanisms=["warranty"], note_ids=[result["note_id"]],
                                 provider="fixture", model="demo", expires_at=self.after(1))
        self.assertIn("ضمانت", view["prompt"])
        for sensitive in ("Repair costs", "invoice", "Unpriced repairs", "140"):
            self.assertNotIn(sensitive, view["prompt"])

    def test_unrelated_objection_and_unshared_parent(self):
        self.sources(mechanism="price")
        with self.assertRaises(ValueError):
            self.review()
        self.old = self.create()
        self.sources(share=False)
        with self.assertRaises(ValueError):
            self.review()
