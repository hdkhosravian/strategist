"""Exposed deterministic controls and crash boundaries. No prospective claims."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from examples.improvement import compare
from review import test_registry
from review.test_simulation_trial import day, fixture, results
from review.sandbox import requires_seccomp

END = test_registry.END


class Comparisons(unittest.TestCase):
    def setUp(self):
        r = test_registry.Registry()
        r.setUp()
        self.addCleanup(r.doCleanups)
        self.r = r
        self.send = r.send

    def schedules(self, unit="USD"):
        def row(i, cleared, expected, language, kind):
            return dict(family="schedule" + str(i), language=language, unit=unit,
                        deadline=day(10+i*4), available=day(cleared+i*4),
                        obligation=80, opening=10, incoming=75, expected=expected,
                        miss_cost=40, hold_cost=25, kind=kind)
        return [row(0, 11, True, "fa", "tax"), row(1, 10, False, "en", "collection"),
                row(2, 10, False, "fa", "settlement"), row(3, 10, True, "en", "regulatory"),
                row(4, 8, None, "fa", "payroll")]

    @requires_seccomp

    def test_s046_s050_executed_comparison_and_rare_failure(self):
        for unit in ("USD", "toman"):
            data = self.schedules(unit)
            control = dict(ref=unit, observations=data)
            frozen = self.send(action="register_warnings", protocol="schedule-v2",
                               expires=END, confirm="synthetic-only", **control)
            result = self.send(action="score", registration=frozen["registration"], **control)
            self.assertEqual((result["matched"], result["missing"]), (4, 1))
            self.assertEqual(result["first"]["cost"], 80)
            self.assertEqual(result["second"]["cost"], 50)
            self.assertEqual(result["first_plus_dates"]["cost"], 40)
            self.assertEqual(result["boundary_rescues"], 1)
            self.assertEqual(result["decision"], "retain")
            self.assertEqual(result["retirement_rehearsal"], "restored")
            self.assertGreater(result["dates"]["elapsed_ns"], 0)
            self.assertEqual(result["second"]["false_holds"], 2)

    def test_contaminated_warning_plan(self):
        data = self.schedules()
        frozen = self.send(action="register_warnings", protocol="schedule-v2",
                           observations=data, expires=END, confirm="synthetic-only")
        self.send(action="invalidate", family=data[0]["family"])
        with self.assertRaises(ValueError):
            self.send(action="score", observations=data, registration=frozen["registration"])

    def test_separate_record_for_launch_registration(self):
        from review import custody
        plan = fixture()
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "pin"
            custody.register(path, plan)
            changed = fixture()
            changed["launches"][-1]["family"] = "replacement"
            with self.assertRaises(FileExistsError):
                custody.register(path, changed)
            with self.assertRaises(ValueError):
                custody.assess(path, changed, results(), day(200))
            result = custody.assess(path, plan, results(), day(200))
            self.assertFalse(result["custody_verified"])
            self.assertEqual(result["matched"], 3)
            self.assertEqual(result["arms"]["simulation"]["errors"], 2)

    @requires_seccomp

    def test_release_crashes_and_concurrent_pins(self):
        report = compare(self.send, END)
        request = dict(self.r.common, action="approve", receipt=report["receipt"],
                       capability=report["release"], confirm="synthetic-canary")
        script = """
import json, os, sys
from datetime import datetime
from council.store import ledger
with ledger(sys.argv[1], clock=lambda: datetime.fromisoformat('2026-01-01T00:00+00:00')) as s:
    if sys.argv[2] == 'before':
        s.db.set_trace_callback(lambda q: os._exit(73) if q == 'COMMIT' else None)
    s.execute(json.load(sys.stdin))
    os._exit(74)
"""
        for when, code, state in (("before", 73, "shadow"), ("after", 74, "pilot")):
            child = subprocess.run([sys.executable, "-B", "-c", script, str(self.r.home), when],
                                   input=json.dumps(request).encode())
            self.assertEqual(child.returncode, code)
            for _ in range(2):
                self.assertEqual(self.send(action="status")["state"], state)
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda _: self.send(action="open", session="one"), range(2)))
        self.assertEqual(outcomes[0], outcomes[1])
        for _ in range(2):
            self.assertEqual(self.send(action="rollback")["state"], "rolled-back")
        self.assertTrue(self.send(action="open", session="one")["suspended"])

    @requires_seccomp

    def test_s046_severe_miss_avoided_but_false_holds_cost_more(self):
        data = self.schedules()
        data[3].update(expected=False)
        frozen = self.send(action="register_warnings", protocol="schedule-v2",
                           observations=data, expires=END, confirm="synthetic-only")
        report = self.send(action="score", observations=data, registration=frozen["registration"])
        self.assertEqual(len(report["first"]["severe_misses"]), 1)
        self.assertEqual(len(report["second"]["severe_misses"]), 0)
        self.assertEqual((report["first"]["cost"], report["second"]["cost"]), (40, 75))
        self.assertEqual(report["decision"], "retain")
