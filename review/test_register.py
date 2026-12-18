"""Evaluator-side traceability. This does not grade any public story."""
import csv
from pathlib import Path
import unittest

from review.benchmark import load_cases

HERE = Path(__file__).resolve().parent
AUDIT = HERE / "audits" / "4dd0c0d"


class Register(unittest.TestCase):
    def test_complete_repair_ledger(self):
        with (HERE / "repairs/ledger.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        ids = [f"{letter}{i:0{width}d}" for letter, width, n in (
            ("R", 2, 14), ("A", 2, 39), ("S", 3, 100)) for i in range(1, n+1)]
        self.assertEqual([row["ID"] for row in rows], ids)
        for row in rows:
            self.assertTrue(all(v.strip() for v in row.values()), row["ID"])
            for name in (row["Code"] + " " + row["Tests"]).split():
                self.assertTrue((HERE.parent / name).is_file(), name)
        for line, row in zip((AUDIT / "results.txt").read_text().splitlines(), rows[14:53], strict=True):
            self.assertEqual(row["Before_evidence"], "Reproduced " + line.split(" ", 1)[1])
        with (AUDIT / "100-stories.csv").open(encoding="utf-8-sig") as f:
            original = list(csv.reader(f))[1:]
        for case, row, old in zip(load_cases(), rows[53:], original, strict=True):
            self.assertEqual((row["ID"], row["Phase"], row["Original_class"]),
                             (case["id"], str(case["phase"]), case["assessment"]))
            self.assertEqual(old[:3], [row["ID"], row["Phase"], row["Original_class"]])
            self.assertIn(old[6], row["Acceptance"])
            self.assertIn(case["expected"], row["Requirement"])
