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
        if action not in ("history", "report", "status"):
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

    def resolve(self, **args):
        defaults = dict(event="buyer", if_revision=1, occurred=True, at=self.at(), source="register")
        return self.forecast("resolve", **{**defaults, **args})

    def status(self, **args):
        return self.forecast("status", event="buyer", **args)

    def test_s024_actual_action_and_correction_as_known_then(self):
        self.freeze()
        self.now += timedelta(days=1)
        acted = self.at()
        self.act(actual="doubled")
        self.now += timedelta(days=2)
        self.resolve()
        before = self.at()
        wrong = self.status()
        self.assertEqual(wrong["state"], "inapplicable")
        self.assertTrue(wrong["occurred"])
        self.assertIsNone(wrong["loss"])
        self.now += timedelta(days=1)
        with self.assertRaises(ValueError):
            self.act(at=acted, if_revision=2)
        self.act(at=acted, if_revision=2, correction="audit-1")
        self.assertEqual(self.status()["loss"], "0.09")
        self.assertEqual(self.status()["baseline_loss"], "0.25")
        self.assertEqual(self.status(known_at=before), wrong)
        self.assertEqual(self.status(known_at=acted)["state"], "inapplicable")
        self.assertIsNone(self.status(known_at=acted)["occurred"])
        with self.assertRaises(ValueError):
            self.act(at=self.at(), if_revision=3, correction="after-outcome")
        self.assertEqual(len(self.forecast("history", event="buyer")["records"]), 3)

    def test_resolution_window_negative_evidence_and_withdrawal(self):
        self.freeze()
        self.now += timedelta(days=2)
        with self.assertRaises(ValueError):
            self.resolve(if_revision=0)
        self.act(chosen="other")
        for options in (dict(at=self.at(-1)), dict(at=self.at(1)), dict(occurred=False),
                        dict(occurred=1), dict(source="summary"), dict(if_revision=True)):
            with self.assertRaises(ValueError):
                self.resolve(**options)
        self.now += timedelta(days=9)
        self.assertEqual(self.status()["state"], "overdue")
        with self.assertRaises(ValueError):
            self.resolve()
        self.resolve(occurred=False)
        self.assertEqual(self.status()["loss"], "0.49")
        self.resolve(if_revision=2, occurred=True, at=self.at(-1), correction="late-proof")
        self.assertEqual(self.status()["loss"], "0.09")
        self.forecast("withdraw", event="buyer", if_revision=3, reason="unreliable")
        self.assertEqual(self.status()["state"], "withdrawn")
        self.assertIsNone(self.status()["loss"])
        with self.assertRaises(ValueError):
            self.resolve(if_revision=4, at=self.at(-2), correction="revive")

    def test_censoring_and_late_record_exclusion(self):
        self.freeze()
        self.now += timedelta(days=1)
        self.act()
        self.forecast("censor", event="buyer", if_revision=1, reason="lost-contact")
        self.assertEqual(self.status()["state"], "censored")
        self.now += timedelta(days=4)
        earlier = self.at(-1)
        self.resolve(at=self.at(-2), if_revision=2, correction="recovered")
        self.assertEqual(self.status(known_at=earlier)["state"], "censored")
        self.assertEqual(self.status()["state"], "resolved")
        for invalid in (self.at(1), self.at(-10)):
            with self.assertRaises(ValueError):
                self.status(known_at=invalid)

    def test_clock_rollback_cannot_restore_a_withdrawn_score(self):
        self.freeze()
        self.now += timedelta(days=1)
        self.act()
        self.resolve()
        earlier = self.at()
        self.now += timedelta(days=2)
        self.forecast("withdraw", event="buyer", if_revision=2, reason="bad-source")
        self.assertEqual(self.status(known_at=earlier)["loss"], "0.09")
        self.now -= timedelta(days=1)
        with self.assertRaises(ValueError):
            self.status()

    def test_s025_delayed_credit_recomputes_matched_baseline(self):
        rows = [self.event(str(i), due=5 if i < 6 else 10) for i in range(10)]
        for row in rows[6:]:
            row["baseline"]["probability"] = "0.8"
        self.freeze(events=rows)
        self.now += timedelta(days=1)
        for i in range(10):
            self.act(event=str(i))
        self.now += timedelta(days=4)
        for i in range(6):
            self.resolve(event=str(i))
        cutoff = self.at()
        early = self.forecast("report")
        self.assertEqual((early["total"], early["eligible"], early["coverage"]), (10, 6, "0.6"))
        self.assertEqual(early["states"]["pending"], 4)
        self.assertEqual(early["paired"], dict(count=6, forecast="0.09", baseline="0.25"))
        self.assertTrue(early["delay_bias_possible"])
        self.now += timedelta(days=6)
        for i in (6, 7):
            self.resolve(event=str(i), occurred=False)
        late = self.forecast("report")
        self.assertEqual(late["coverage"], "0.8")
        self.assertEqual(late["paired"], dict(count=8, forecast="0.19", baseline="0.3475"))
        self.assertEqual(late["states"]["overdue"], 2)
        self.assertEqual(late["late_reports"], 2)
        self.assertEqual(self.forecast("report", known_at=cutoff), early)
        with self.assertRaises(ValueError):
            self.forecast("report", events=["0"])

    def test_unmatched_and_excluded_results_cannot_improve_paired_score(self):
        events = [self.event(str(i), due=2) for i in range(5)]
        del events[0]["baseline"]
        self.freeze(events=events)
        empty = self.forecast("report")
        self.assertEqual(empty["paired"], dict(count=0, forecast=None, baseline=None))
        self.assertIsNone(empty["mean_loss"])
        self.now += timedelta(days=1)
        for i in range(5):
            self.act(event=str(i), actual="doubled" if i == 2 else "unchanged")
        self.now += timedelta(days=1)
        for i in range(3):
            self.resolve(event=str(i), occurred=i != 1)
        self.forecast("censor", event="3", if_revision=1, reason="unobservable")
        self.forecast("withdraw", event="4", if_revision=1, reason="duplicate")
        result = self.forecast("report")
        self.assertEqual(result["mean_loss"], "0.29")
        self.assertEqual(result["paired"], dict(count=1, forecast="0.49", baseline="0.25"))
        self.assertEqual(result["missing_baseline"], 1)
        self.assertEqual(result["coverage"], "0.4")
        for state in ("withdrawn", "censored", "inapplicable"):
            self.assertEqual(result["states"][state], 1)
        self.assertEqual(sum(result["states"].values()), 5)
        self.assertEqual(result["origin"], "synthetic")
        with self.assertRaises(ValueError):
            self.forecast("report", case_id=self.create())

    def test_exact_losses_against_integer_basis_points(self):
        from fractions import Fraction
        from itertools import product

        samples = list(product((0, 1, 1250, 3333, 5000, 7000, 9999, 10000), (False, True)))
        rows = []
        for i, (points, _) in enumerate(samples):
            row = self.event(str(i), due=2)
            row["probability"] = f"{points // 10000}.{points % 10000:04d}"
            if i % 3 == 0:
                del row["baseline"]
            rows.append(row)
        self.freeze(events=rows)
        self.now += timedelta(days=1)
        for i in range(len(rows)):
            self.act(event=str(i))
        self.now += timedelta(days=1)
        for i, (_, outcome) in enumerate(samples):
            self.resolve(event=str(i), occurred=outcome)
        report = self.forecast("report")
        expected = [(p - 10000 * y) ** 2 for p, y in samples]
        matched = [x for i, x in enumerate(expected) if i % 3 != 0]
        self.assertEqual(Fraction(report["mean_loss"]), Fraction(sum(expected), 10**8 * len(rows)))
        self.assertEqual(Fraction(report["paired"]["forecast"]), Fraction(sum(matched), 10**8 * len(matched)))
        self.assertEqual(report["paired"]["baseline"], "0.25")
        self.assertFalse(report["delay_bias_possible"])
        self.assertEqual(report["coverage"], "1")
        for entry in report["events"]:
            self.assertEqual(Fraction(entry["loss"]), Fraction(expected[int(entry["event"])], 10**8))

    def test_partial_record_and_fresh_case_version_never_rebind_old_question(self):
        self.freeze()
        self.now += timedelta(days=1)
        self.act()
        self.call(op="record", case_id=self.case, if_version=1, save_local=True,
                  kind="constraint", mechanism="service", body="قانون جدید", source="owner")
        with self.assertRaises(ValueError):
            self.resolve()
        self.resolve(if_version=2)
        report = self.forecast("report")
        self.assertEqual(report["header"]["version"], 1)
        self.assertEqual(report["mean_loss"], "0.09")
        self.now += timedelta(days=1)
        self.forecast("withdraw", if_version=2, event="buyer", if_revision=2, reason="bad-source")
        updated = self.forecast("report")
        self.assertEqual(updated["total"], 1)
        self.assertEqual(updated["coverage"], "0")
        self.assertIsNone(updated["paired"]["forecast"])
        self.assertEqual(self.forecast("report", known_at=report["known_at"]), report)

    def test_s095_selection_abstention_and_equal_coverage(self):
        rows = [dict(self.event(str(i)), analysts={"selective": "0.9" if not i else None,
                                                   "broad": "0.7"}) for i in range(2)]
        for change in ({"analysts": {"a": 0, "b": 1}}, {"analysts": {"selective": 2, "broad": 1}}):
            with self.assertRaises(ValueError):
                self.freeze(events=[rows[0], dict(rows[1], **change)])
        with self.assertRaises(ValueError):
            self.freeze(events=rows, equal_coverage=True)
        self.freeze(events=rows, abstention_cost="0.4")
        self.assertEqual(self.forecast("report")["comparison"]["matched"], 0)
        self.now += timedelta(days=1)
        for i in range(2):
            self.act(event=str(i))
        self.now += timedelta(days=9)
        for i in range(2):
            self.resolve(event=str(i), occurred=not i)
        result = self.forecast("report")["comparison"]
        self.assertEqual(result["matched"], 1)
        self.assertIsNone(result["ranking"])
        self.assertEqual(result["analysts"]["selective"]["coverage"], "0.5")
        self.assertEqual(result["analysts"]["selective"]["abstention_loss"], "0.4")
        self.assertEqual(result["analysts"]["broad"]["matched_loss"], "0.09")
        self.assertEqual(result["analysts"]["broad"]["calibration"][0]["frequency"], "0.5")
        for i, row in enumerate(rows):
            row.update(event="next"+str(i), due_at=self.at(1))
            row.pop("baseline")
            row["analysts"]["selective"] = "0.8"
        self.freeze(events=rows, cohort="next", equal_coverage=True)
        self.now += timedelta(hours=1)
        for row in rows:
            self.act(event=row["event"], cohort="next")
            self.resolve(event=row["event"], cohort="next")
        followup = self.forecast("report", cohort="next")["comparison"]
        self.assertEqual(followup["matched"], 2)
        self.assertIsNone(followup["analysts"]["broad"]["abstention_loss"])

    def test_restore_cannot_recover_withdrawn_forecast_as_scored(self):
        from pathlib import Path
        import shutil
        self.freeze()
        self.now += timedelta(days=1)
        self.act()
        self.resolve()
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.forecast("withdraw", event="buyer", if_revision=2, reason="unreliable")
        shutil.copyfile(backup, path)
        with self.assertRaises(ValueError):
            self.forecast("report")

    def test_registered_source_revocation_precedes_report_and_historical_cutoff(self):
        scope = dict(op="lineage", case_id=self.case, source_id="register", save_local=True)
        self.call(**scope, action="register", if_version=1, origin="observed", parents=[])
        self.call(**scope, action="admit", if_version=2, kind="observation", body="PRIVATE",
                  mechanism="renewal", confirm="admit-local")
        self.freeze(if_version=3)
        cutoff = self.at()
        self.now += timedelta(days=1)
        self.act(if_version=3)
        self.resolve(if_version=3)
        self.assertEqual(self.forecast("report")["eligible"], 1)
        self.call(**scope, action="withdraw", if_version=3, confirm="withdraw-source")
        for action, args in [("report", dict(known_at=cutoff)), ("history", dict(event="buyer")),
                             ("status", dict(event="buyer"))]:
            with self.assertRaises(ValueError):
                self.forecast(action, **args)

    def test_erased_alias_cannot_become_untracked_forecast_evidence(self):
        scope = dict(op="lineage", case_id=self.case, source_id="register", save_local=True)
        self.call(**scope, action="register", if_version=1, origin="synthetic", parents=[])
        self.call(**scope, action="forget", if_version=2, confirm="delete-lineage")
        with self.assertRaises(ValueError):
            self.freeze(if_version=3, origin="observed")

    def test_quarantined_late_declaration_invalidates_an_unbound_citation(self):
        from pathlib import Path
        import shutil
        self.freeze(origin="observed")
        self.now += timedelta(days=1)
        self.act()
        self.resolve()
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.call(op="lineage", action="register", source_id="prior-sales", case_id=self.case,
                  origin="synthetic", parents=[], if_version=1, save_local=True)
        for restored in (False, True):
            if restored:
                shutil.copyfile(backup, path)
            for op in ("report", "history", "status"):
                with self.assertRaises(ValueError):
                    self.forecast(op, **({} if op == "report" else {"event": "buyer"}))
