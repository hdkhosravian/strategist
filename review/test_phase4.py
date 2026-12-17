"""Verify the assignment against the frozen, evaluator-only development kit."""
from pathlib import Path
import re
import unittest

from review.benchmark import load_cases


class PhaseFour(unittest.TestCase):
    def test_assignment_and_evidence_registers(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        plan = (docs/"plan/Strategist-Plan.md").read_text(encoding="utf-8")
        cases = load_cases()
        for phase, count in ((3, 18), (4, 12)):
            register = (docs/f"phase-{phase}.md").read_text(encoding="utf-8")
            rows = re.findall(r"^\| (S\d{3}) \| ([KBTP]) \|", register, re.M)
            assigned = [c for c in cases if c["phase"] == phase]
            self.assertEqual(len(rows), count)
            self.assertCountEqual(rows, [(c["id"], c["assessment"]) for c in assigned])
            for case in assigned:
                story = plan.split("### " + case["id"] + " · ", 1)[1].split("###", 1)[0]
                for field in ("title", "brief", "expected", "perturbation_and_key",
                              "critical_failure", "reference", "role", "intervention"):
                    self.assertIn(case[field], story, case["id"])
            for link in re.findall(r"\]\(([^)#]+)", register):
                if not link.startswith("https://"):
                    self.assertTrue((docs / link).is_file(), link)
