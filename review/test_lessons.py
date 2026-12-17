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

    def policy(self, source="policy", **args):
        self.register(self.bid, source)
        fields = dict(bid="new", unit="rial", exposure=200, starts=self.after(-1),
                      through=self.after(30), payout_limit=200, deductible=0,
                      confirm="reviewed-coverage")
        return self.write(self.bid, "lesson", "coverage", source, **{**fields, **args})

    def check(self, lesson, **args):
        fields = dict(case_id=self.bid["case_id"], if_version=self.bid["version"],
                      lesson_id=lesson["note_id"], bid="new", unit="rial", exposure=200,
                      reserve=0, warranty_from=self.after(1), warranty_until=self.after(20))
        return self.call(op="lesson", action="check", **{**fields, **args})

    def test_s023_separate_bid_and_verified_exception(self):
        self.sources()
        lesson = self.review()
        before = self.check(lesson)
        self.assertEqual((before["state"], before["shortfall"]), ("review_required", 200))
        self.assertNotIn("invoice", str(before))
        self.assertEqual(self.check(lesson, reserve=200)["state"], "covered")
        with self.assertRaises(ValueError):
            self.check(lesson, insured=True)
        proof = self.policy()["note_id"]
        covered = self.check(lesson, policy_id=proof)
        self.assertEqual((covered["state"], covered["recovery"]), ("covered", 200))
        partial = self.policy("limited", deductible=50, payout_limit=140)["note_id"]
        self.assertEqual(self.check(lesson, policy_id=partial, reserve=10)["shortfall"], 50)
        self.write(self.bid, "lineage", "withdraw", "policy", confirm="withdraw-source")
        with self.assertRaises(ValueError):
            self.check(lesson, policy_id=proof)
        self.write(self.old, "lineage", "withdraw", "objection", confirm="withdraw-source")
        with self.assertRaises(ValueError):
            self.check(lesson, policy_id=partial)

    def test_reject_mismatched_policy_scope_and_stale_lesson(self):
        self.sources()
        lesson = self.review()
        with self.assertRaises(ValueError):
            self.policy("bad", confirm=True)
        proof = self.policy()["note_id"]
        for change in (dict(bid="different"), dict(unit="toman"), dict(exposure=199),
                       dict(warranty_until=self.after(31)), dict(warranty_from=self.after(-2)),
                       dict(reserve=True), dict(if_version=1), dict(policy_id=lesson["note_id"])):
            with self.assertRaises(ValueError):
                self.check(lesson, **{"policy_id": proof, **change})
        for case in (self.old, self.create(scope="unrelated"), self.create(purpose="household")):
            with self.assertRaises(ValueError):
                self.check(lesson, case_id=case["case_id"], if_version=case["version"])
        short = self.policy("short", through=self.after(2))["note_id"]
        self.now += timedelta(days=2)
        with self.assertRaises(ValueError):
            self.check(lesson, policy_id=short)
        self.now += timedelta(days=8)
        with self.assertRaises(ValueError):
            self.check(lesson)

    def test_delete_review_and_policy_without_orphans(self):
        self.sources()
        lesson = self.review()
        self.policy()
        self.write(self.old, "lineage", "forget", "invoice", confirm="delete-lineage")
        with self.assertRaises(ValueError):
            self.check(lesson)
        self.call(op="forget", case_id=self.bid["case_id"], if_version=self.bid["version"],
                  confirm="delete-case")
        with ledger(self.home) as store:
            for table in ("warranty_reviews", "warranty_policies"):
                self.assertFalse(store.db.execute("SELECT 1 FROM " + table).fetchall())
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())

    def test_deductible_limits_and_fresh_case_required(self):
        self.sources()
        lesson = self.review()
        for deductible, limit, recovery in ((201, 900, 0), (50, 900, 150), (0, 0, 0),
                                            (0, 999, 200), (50, 120, 120)):
            proof = self.policy(f"p-{deductible}-{limit}", deductible=deductible,
                                payout_limit=limit)["note_id"]
            self.assertEqual(self.check(lesson, policy_id=proof)["recovery"], recovery)
        other = self.create()
        with self.assertRaises(ValueError):
            self.check(lesson, case_id=other["case_id"], if_version=1, policy_id=proof)
