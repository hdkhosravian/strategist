"""Public development checks only. All owner statements are synthetic."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from council.store import ledger
from review import benchmark
from review.test_analysis import evaluate


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = benchmark.load_cases()

    def test_only_one_opening_crosses_the_cli_boundary(self):
        def run(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-B", str(benchmark.HERE / "benchmark.py"), *args]))

        groups = run("--groups")["development"]
        self.assertEqual(groups, benchmark.groups(self.cases, benchmark.read_manifest()))
        for key in ("S031", "S071"):
            case = next(c for c in self.cases if c["id"] == key)
            self.assertEqual(run("--brief", key), {"id": key, "brief": case["brief"]})

    def test_invisible_review_records_cannot_turn_into_passes_or_blockers(self):
        for row in [dict(status="blocked"), dict(status="completed", critical=False,
                    evidence=2, mechanism=2, revision=2, usefulness=2)]:
            for record in ("\u200c", " \u200f ", "\x00", "\ud800"):
                with self.subTest(record=record), self.assertRaisesRegex(ValueError, "record"):
                    benchmark.grade(dict(row, record=record))
            self.assertIn(benchmark.grade(dict(row, record="بررسی‌ها/۱")), ("blocked", "pass"))

    def test_development_batches_and_incomplete_groups(self):
        batches = benchmark.groups(self.cases, benchmark.read_manifest())
        self.assertEqual(Counter(key for batch in batches.values() for key in batch),
                         Counter(c["id"] for c in self.cases))
        self.assertTrue({"S004", "S005", "S006", "S007"} <= set(batches["partnership"]))
        row = dict(id="S031", status="completed", record="review", critical=True,
                   evidence=2, mechanism=2, revision=2, usefulness=2)
        ratings = [row, dict(id="S071", status="blocked", record="no reviewer")]
        group = benchmark.summarize(self.cases, ratings)["variant_groups"]["stalled-sales"]
        self.assertFalse(group["all_completed"])
        self.assertEqual(group["outcomes"]["S031"], "critical")
        self.assertEqual(group["outcomes"]["S071"], "blocked")
        self.assertEqual(group["outcomes"]["S072"], "unrun")
        complete = [dict(row, id=key) for key in batches["stalled-sales"]]
        group = benchmark.summarize(self.cases, complete)["variant_groups"]["stalled-sales"]
        self.assertTrue(group["all_completed"])
        self.assertEqual(set(group["outcomes"].values()), {"critical"})

    def test_reject_split_pair_duplicate_and_unknown(self):
        for extra in (["S031", "S072"], ["S031", "S071", "S071"],
                      ["S031", "S071", "S007"], ["S031", "S071", "S101"]):
            manifest = benchmark.read_manifest()
            manifest["variant_groups"]["stalled-sales"] = extra
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                benchmark.groups(self.cases, manifest)

    def test_policy_and_registration_cannot_silently_change(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "manifest.json"
            for field, value in (("allowed_models", ["some-model"]), ("paid_calls", True),
                                 ("spend_limit", 1), ("spend_limit", False),
                                 ("external_research", True), ("research_device", "personal"),
                                 ("split", "hidden")):
                manifest = benchmark.read_manifest()
                manifest["policy"][field] = value
                copy.write_text(json.dumps(manifest), encoding="utf-8")
                with self.subTest(field=field), patch.object(benchmark, "MANIFEST", copy):
                    with self.assertRaisesRegex(ValueError, "offline development"):
                        benchmark.load_cases()
        manifest = benchmark.read_manifest()
        manifest["fixtures"]["discovery.json"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            benchmark.discovery(manifest)


class DiscoveryTests(unittest.TestCase):
    def test_correct_brief_and_rule_out_fixed_onboarding(self):
        for language, brief in benchmark.discovery(benchmark.read_manifest()).items():
            with self.subTest(language=language), tempfile.TemporaryDirectory() as folder:
                self.replay(Path(folder), language, brief)

    def replay(self, home, language, brief):
        question = dict(op="interview", language=language)
        self.assertEqual([o["id"] for o in evaluate(question)["options"]], list("ABCD"))
        self.assertTrue(evaluate(dict(question, choice="skip"))["skipped"])
        initial, correction = [evaluate(dict(question, choice=c)) for c in "AB"]
        self.assertNotEqual(initial["next_check"], correction["next_check"])
        self.assertFalse(correction["saved"])

        def send(**request):
            with ledger(home) as store:
                return store.execute(request)

        case = send(op="create", language=language, question=brief["question"],
                    scope="demo", purpose="sales", save_local=True)["case_id"]
        common = dict(case_id=case, source="synthetic", save_local=True, mechanism="sales")
        for version, (kind, field) in enumerate([("observation", "prior_advice"),
                                                 ("preference", "goal"),
                                                 ("constraint", "initial")], 1):
            note = send(op="record", if_version=version, kind=kind, body=brief[field], **common)
        before = send(op="view", case_id=case)
        send(op="revise", if_version=note["version"], note_id=note["note_id"],
             kind="constraint", body=brief["correction"], **common)
        after = send(op="view", case_id=case)
        for view, field in ((before, "initial"), (after, "correction")):
            self.assertEqual(view["question"], brief["question"])
            self.assertCountEqual([n["body"] for n in view["notes"]],
                                  [brief["prior_advice"], brief["goal"], brief[field]])

        # The evaluator supplies calendar intervals explicitly. No inference from prose.
        def slot(start, end):
            return dict(start=f"2026-04-07T{start}:00+03:30", end=f"2026-04-07T{end}:00+03:30")

        def available(view, required):
            constraints = [n["body"] for n in view["notes"] if n["kind"] == "constraint"]
            protected = {brief["initial"]: [], brief["correction"]: [slot(18, 20)]}
            return evaluate(dict(op="calendar", required=[required],
                                 protected=protected[constraints[0]]))["clear"]

        self.assertTrue(available(before, slot(18, 19)))
        self.assertFalse(available(after, slot(18, 19)))
        self.assertTrue(available(after, slot(12, 13)))
