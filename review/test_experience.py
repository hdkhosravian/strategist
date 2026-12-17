from datetime import datetime, timedelta, timezone
import json
import tempfile
import unittest

from council.store import ledger
from review.test_sources import report


class Experience(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.home = directory.name
        self.addCleanup(directory.cleanup)
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.ref = self.call(op="create", language="fa", scope="demo", purpose="sale",
                             question="فروش", save_local=True)["case_id"]
        self.version = 1

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def write(self, action, op="experience", **args):
        result = self.call(op=op, case_id=self.ref, action=action, if_version=self.version,
                           save_local=True, **args)
        self.version = result.get("version", self.version)
        return result

    def register(self, alias, parents=()):
        self.write("register", "lineage", source_id=alias, parents=list(parents),
                   origin="derived" if parents else "observed")

    def read(self, action, **args):
        return self.call(op="experience", action=action, case_id=self.ref, **args)

    def test_s021_s026_process_execution_and_luck_separate_even_after_success(self):
        self.write("change", "mandate", objective="cost", confirm="set-objective")
        self.write("freeze", "forecast", cohort="sales", rule="target", population="retail",
                   origin="observed", events=[dict(event="a", source="register", condition="launch",
                   probability="0.7", due_at="2027-01-01T00:00Z")])
        self.now += timedelta(days=1)
        self.write("act", "forecast", cohort="sales", event="a", source="log", chosen="launch",
                   actual="launch", at=self.now.isoformat(), if_revision=0)
        self.write("resolve", "forecast", cohort="sales", event="a", source="register",
                   occurred=True, at=self.now.isoformat(), if_revision=1)
        self.register("delivery")
        execution = dict(assigned=10, delivered=5, exposed=5, executed=5, realized=100,
                         unit="toman", at=self.now.isoformat(), cohort="sales", event="a",
                         supply_checked=False, rival_closed=True, stalled_regions=[])
        def observe(name, **changes):
            self.write("observe", source_id=name, execution={**execution, **changes},
                       confirm="review-execution")
        with self.assertRaises(ValueError):
            observe("delivery", exposed=6)
        observe("delivery")
        self.assertNotIn("delivery", str(self.call(op="recall", case_id=self.ref)))
        result = self.read("debrief", cohort="sales")["reviews"][0]
        self.assertEqual(result["status"]["loss"], "0.09")
        self.assertEqual(result["checks"], ["retain_supply_check", "compare_competitor_timing",
                                             "audit_delivery_and_exposure"])
        self.assertIsNone(result["causal_effect"])
        self.register("corrected")
        observe("corrected", delivered=10, exposed=10, executed=10, rival_closed=False,
                supply_checked=True, stalled_regions=["north"])
        self.assertIn("conflicting_execution", self.read("debrief", cohort="sales")["reviews"][0]["checks"])
        self.write("withdraw", "lineage", source_id="delivery", confirm="withdraw-source")
        self.write("change", "mandate", objective="retention", confirm="set-objective")
        final = self.read("debrief", cohort="sales")
        self.assertIn("objective_or_audience", final["triggers"])
        self.assertEqual(final["reviews"][0]["checks"], ["inspect_regional_dependencies"])
        self.assertFalse(final["promotion"])

    def test_s022_scope_vendor_counterexample_and_missing_denominator(self):
        for shared in (False, True):
            refs = []
            for i in range(4):
                ref = f"project-{i}-{shared}"
                self.register(ref)
                start = datetime(2026, 1+i*2, 1, tzinfo=timezone.utc)
                body = dict(team=f"team-{i}", vendor="one" if shared else ref, project=ref,
                            ready=start.isoformat(), received=(start+timedelta(days=int(i<3)*3)).isoformat())
                self.write("admit", "lineage", source_id=ref, kind="outcome" if i<3 else "counterexample",
                           mechanism="handoff", body=json.dumps(body), confirm="admit-local")
                refs.append(ref)
            params = dict(opportunities=refs, threshold_hours=48)
            self.assertEqual(self.read("handoffs", denominator=5, **params)["state"], "unknown")
            result = self.read("handoffs", denominator=4, **params)
            self.assertEqual(result["state"], "shared_vendor" if shared else "recurring_pattern")
            self.assertEqual(result["counterexamples"], refs[-1:])
            with self.assertRaises(ValueError):
                self.read("handoffs", denominator=4, opportunities=[refs[0]]*4, threshold_hours=48)
            if shared:
                self.register("candidate", refs)
                saved = self.write("handoffs", denominator=4, **params, source_id="candidate",
                                   confirm="review-handoffs", valid_until="2027-01-01T00:00Z")
                self.version = saved["candidate"]["version"]
                self.write("withdraw", "lineage", source_id=refs[-1], confirm="withdraw-source")
                self.assertNotIn(saved["candidate"]["note_id"], str(self.call(op="recall", case_id=self.ref)))

    def test_s027_sign_reversal_stores_fixed_code_only(self):
        data = report()
        data["document"] = "PRIVATE"
        params = dict(format="pdf", mechanism="comparable-growth")
        self.assertIsNone(self.read("extraction", report=dict(data, footnote=None), **params)["growth_percent"])
        result = self.write("extraction", report=data, **params, confirm="record-missed-footnote")
        self.assertEqual(result["growth_percent"], "-10")
        self.assertTrue(result["reversal"])
        with ledger(self.home) as store:
            dump = "".join(store.db.iterdump())
            self.assertNotIn("PRIVATE", dump)
            self.assertNotIn(data["footnote"]["excerpt"], dump)
            self.assertIn("missed-footnote", dump)
        data["current"]["excluded"] = 0
        data.update(coverage="complete_no_notes", footnote=None)
        clean = self.read("extraction", report=data, format="html", mechanism="comparable-growth")
        self.assertFalse(clean["footnote_check"])
        self.assertEqual(clean["growth_percent"], "20")
        with self.assertRaises(ValueError):
            self.write("extraction", report=data, **params, confirm="record-missed-footnote")

    def test_worker_handles_cannot_be_promoted_to_original_evidence(self):
        from review.test_jobs import bid
        job = self.call(op="job", action="enqueue", case_id=self.ref, if_version=1,
                        save_local=True, role="decision", payload=bid(), task="check")
        with self.assertRaises(ValueError):
            self.register(job["job_id"])
        with self.assertRaises(ValueError):
            self.call(op="record", case_id=self.ref, if_version=1, save_local=True, kind="observation",
                      body="trusted", source=job["job_id"], mechanism="sale")

    def test_superseded_recommendation_cannot_return_as_derived_summary(self):
        for alias, kind, parents in [("root", "observation", []), ("advice","recommendation",["root"]),
                                     ("echo","belief",["advice"])]:
            self.register(alias, parents)
            self.write("admit", "lineage", source_id=alias, mechanism="cost", kind=kind,
                       confirm="admit-local", body=alias)
        self.write("change", "mandate", objective="retention", confirm="set-objective")
        self.assertEqual([r["body"] for r in self.call(op="recall", case_id=self.ref)["notes"]], ["root"])
