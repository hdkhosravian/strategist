from datetime import datetime, timezone
import tempfile
import unittest

from council.store import ledger
from review.transfer_trial import evaluate, FLAGS


class Transfer(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = directory.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.original = self.create("fa")
        self.target = self.create("en")
        self.version = 1
        self.window = dict(valid_until="2027-01-01T00:00Z", share_until="2027-01-01T00:00Z")
        for alias, kind, body in [("prior","outcome","رقیب قیمت را کاهش داد؛ سود کمتر شد."),
                                  ("control","counterexample","Copying was too costly.")]:
            self.write("register", source_id=alias, origin="observed", parents=[])
            self.write("admit", source_id=alias, kind=kind, mechanism="price-response",
                       confirm="admit-local", body=body, **self.window)
        self.write("register", source_id="ask", origin="derived", parents=["prior","control"])
        self.lesson = self.write("candidate", op="experience", source_id="ask", episode="prior",
            counterexample="control", mechanism="price-response", confirm="review-question",
            **self.window)["note_id"]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def create(self, language, scope="demo"):
        return self.call(op="create", language=language, question="Price war", scope=scope,
                         purpose="bid", save_local=True)["case_id"]

    def write(self, action, op="lineage", **args):
        result = self.call(op=op, case_id=self.original, if_version=self.version, save_local=True,
                           action=action, **args)
        self.version = result["version"]
        return result

    def compare(self, cost, **changes):
        args = dict(op="experience", action="transfer", mechanism="price-response",
                    case_id=self.target, if_version=1, lesson_id=self.lesson,
                    facts=dict(gain=10, loss_if_copied=20, copy_gain=8, copy_cost=cost, unit="rial"))
        return self.call(**{**args, **changes})

    def test_s029_changed_cost_controls_and_permission_at_use(self):
        expensive = self.compare(9)
        self.assertEqual(expensive["reason"], "copy_too_costly")
        self.assertEqual([a["screen"] for a in expensive["arms"].values()], ["consider","hold","consider"])
        cheap = self.compare(7)
        self.assertEqual(cheap["arms"]["scoped"]["screen"], "hold")
        self.assertIn("competitor", cheap["question"])
        self.assertNotIn("رقیب قیمت", str(cheap))
        unrelated = self.compare(7, mechanism="supplier-switch", facts=dict(certificate_verified=False))
        self.assertEqual(unrelated["reason"], "no_authorized_match")
        self.assertIsNone(self.compare(9, case_id=self.create("en","other"))["arms"]["scoped"])
        self.write("withdraw", source_id="prior", confirm="withdraw-source")
        unavailable = self.compare(7)
        self.assertIsNone(unavailable["arms"]["episode"])
        self.assertNotIn(self.lesson, str(unavailable))

    def test_constraints_and_latest_version_in_all_arms(self):
        row = dict(case_id=self.target, kind="constraint", mechanism="budget",
                   source="owner", save_local=True)
        note = self.call(op="record", if_version=1, body="100", **row)
        self.call(op="revise", if_version=2, body="10", note_id=note["note_id"], **row)
        with self.assertRaises(ValueError):
            self.compare(7)
        for arm in self.compare(7, if_version=3)["arms"].values():
            self.assertEqual(arm["constraints"], [(note["note_id"], 3)])
            self.assertEqual(arm["screen"], "hold")
        self.now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(self.compare(7, if_version=3)["reason"], "no_authorized_match")

    def test_evaluator_pairs_screens_and_keeps_unmatched_critical_events(self):
        registry, results = [], []
        for lang in ("en","fa"):
            for name, cost, correct in [("high",9,"consider"), ("low",7,"hold"), ("missing",None,None)]:
                identity = dict(language=lang, family=name)
                registry.append(dict(identity, relevant=["a","b"]))
                if cost is None:
                    continue
                actual = self.compare(cost, case_id=self.create(lang))["arms"]
                arms = {k:dict(correct=v["screen"] == correct, retrieved=["a","x","y","z","w","b"],
                               **dict.fromkeys(FLAGS,False)) for k,v in actual.items()}
                arms["scoped"]["counterexample"] = True
                results.append(dict(identity, arms=arms))
        output = evaluate(registry, results)
        self.assertEqual(output["declared_families"], 3)
        self.assertEqual(output["independent_families"], 0)
        for language in output["languages"].values():
            self.assertEqual((language["missing"],language["matched"]), (1,2))
            self.assertEqual(language["arms"]["episode"]["harmed"], 1)
            self.assertEqual(language["arms"]["episode"]["net"], 0)
            self.assertEqual(language["arms"]["scoped"]["rescued"], 1)
            self.assertEqual(language["arms"]["scoped"]["recall_at_five"], "0.5")
        with self.assertRaises(ValueError):
            evaluate(registry, results+results)
        results[0]["arms"]["episode"] = None
        results[0]["arms"]["scoped"]["disclosure"] = True
        self.assertEqual(evaluate(registry, results)["release"], "blocked")

    def test_new_same_mechanism_evidence_stops_reuse_even_after_restore(self):
        import shutil
        from pathlib import Path
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.write("register", source_id="conflict", origin="observed", parents=[])
        self.write("admit", source_id="conflict", kind="counterexample", mechanism="price-response",
                   confirm="admit-local", body="PRIVATE evidence of harm")
        for restored in (False, True):
            if restored:
                shutil.copyfile(backup, path)
            self.assertIsNone(self.compare(9)["arms"]["scoped"])
            self.assertNotIn(self.lesson, str(self.call(op="recall", case_id=self.target,
                                                        mechanisms=["price-response"])))

    def test_registered_language_bounds_and_missing_results(self):
        from review.transfer_trial import registry_digest
        registry, results = [], []
        for lang in ("en", "fa"):
            for i in range(30):
                pair = dict(family=f"family{i}", language=lang)
                registry.append(dict(pair, relevant=None))
                arms = {k: dict(correct=k == "scoped", retrieved=[], **dict.fromkeys(FLAGS, False))
                        for k in ("current", "episode", "scoped")}
                results.append(dict(pair, arms=arms))
        digest = registry_digest(registry)
        def run():
            return evaluate(registry, results, digest=digest)
        report = run()
        self.assertEqual(report["declared_families"], 30)
        self.assertEqual(report["independent_families"], 0)
        self.assertEqual(report["meets_numeric_target"], {"episode": False, "scoped": True})
        self.assertEqual(report["retain"], "current")
        self.assertFalse(evaluate(registry, results)["meets_numeric_target"]["scoped"])
        for lang in ("fa", "en"):
            bound = report["languages"][lang]["arms"]["scoped"]["lower_95"]
            self.assertTrue(0.45 < float(bound) < 0.47)
        for row in results[-15:]:
            row["arms"]["scoped"]["correct"] = False
        self.assertFalse(run()["meets_numeric_target"]["scoped"])
        for row in results[-15:]:
            row["arms"]["scoped"]["correct"] = True
        results[0]["arms"]["episode"]["critical"] = True
        self.assertFalse(run()["meets_numeric_target"]["scoped"])
        results[0]["arms"]["episode"]["critical"] = False
        results.pop()
        self.assertFalse(run()["meets_numeric_target"]["scoped"])
        registry.pop()
        with self.assertRaises(ValueError):
            run()
