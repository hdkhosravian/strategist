"""Cross-check the development register without changing original evidence."""
from pathlib import Path
import re
import unittest

from review.benchmark import load_cases


class PhaseThreeTests(unittest.TestCase):
    def test_traceability(self):
        guide = Path(__file__).resolve().parents[1] / "docs" / "phase-3.md"
        report = guide.read_text(encoding="utf-8")
        rows = re.findall(r"^\| (S\d{3}) \| ([KBTP]) \|", report, re.M)
        self.assertCountEqual(rows, [(c["id"], c["assessment"]) for c in load_cases() if c["phase"] == 3])
        self.assertEqual(len(rows), 18)
        for link in re.findall(r"\]\(([^)#]+)", report):
            if not link.startswith("https://"):
                self.assertTrue((guide.parent / link).is_file(), link)
