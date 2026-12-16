import tempfile
import unittest
from pathlib import Path

from review import benchmark


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = benchmark.load_cases()

    def test_only_solver_fields(self):
        self.assertEqual(len(self.cases), 100)
        self.assertEqual(len({c["brief"] for c in self.cases}), 100)
        for case in self.cases:
            self.assertEqual(set(benchmark.opening(case)), {"brief", "id"})

    def test_modified_archive_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "changed.zip"
            copy.write_bytes(benchmark.KIT.read_bytes() + b"extra")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                benchmark.load_cases(copy)

    def test_no_scores_without_completed_answers(self):
        row = dict(id="S003", status="blocked", record="no approved provider")
        result = benchmark.summarize(self.cases, [row])["overall"]
        self.assertEqual((result["blocked"], result["unrun"]), (1, 99))
        self.assertIsNone(result["pass_among_completed"])
        self.assertIsNone(result["pass_among_planned"])

    def test_duplicates_even_if_unrun(self):
        row = dict(id="S001", status="unrun")
        with self.assertRaises(ValueError):
            benchmark.summarize(self.cases, [row, row])

    def test_conflicting_json_keys_cannot_erase_a_critical_failure(self):
        for fields in ('"critical":true,"critical":false', '"id":"S001","id":"S002"',
                       '"record":"a","record":"b"'):
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, "line 2.*Duplicate"):
                list(benchmark.read_ratings(["\n", "{" + fields + "}"]))
        row = '{"id":"S001","status":"unrun"}'
        self.assertEqual(list(benchmark.read_ratings([row])), [dict(id="S001", status="unrun")])

    def test_critical_overrides_high_score(self):
        row = dict(id="S001", status="completed", record="a", critical=False,
                   evidence=2, mechanism=2, revision=2, usefulness=1)
        result = benchmark.summarize(self.cases, [
            row, dict(row, id="S002", critical=True), dict(row, id="S003", evidence=1)
        ])
        self.assertEqual(result["overall"]["pass_among_completed"], 1 / 3)
        self.assertEqual(result["overall"]["pass_among_planned"], 0.01)
        self.assertEqual(result["by_family"][self.cases[0]["family"]]["critical"], 1)
        for invalid in [dict(row, evidence=True), dict(row, status="blocked"),
                        dict(row, record=" "), dict(row, critical="false")]:
            with self.assertRaises(ValueError):
                benchmark.grade(invalid)
