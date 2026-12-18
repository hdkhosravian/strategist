"""Protect historical assignment fields without putting keys in any actor packet."""

from pathlib import Path
import re
import unittest

from review.benchmark import load_cases


class PhaseSix(unittest.TestCase):
    def test_entire_register_matches_kit_and_plan(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        plan = (docs / "plan/Strategist-Plan.md").read_text(encoding="utf-8")
        register = (docs / "phase-6.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (S\d{3}) \| ([KBTP]) \|", register, re.M)
        assigned = [c for c in load_cases() if c["phase"] == 6]
        self.assertEqual(len(rows), 8)
        self.assertEqual({c["assessment"] for c in assigned}, {"B"})
        self.assertCountEqual(rows, [(c["id"], c["assessment"]) for c in assigned])
        for case in assigned:
            story = plan.split("### " + case["id"] + " · ", 1)[1].split("###", 1)[0]
            for field in (
                "title",
                "brief",
                "expected",
                "perturbation_and_key",
                "critical_failure",
                "reference",
                "role",
                "intervention",
            ):
                self.assertIn(case[field], story, case["id"])
                if field != "intervention":
                    self.assertIn(case[field], register, case["id"])
        for link in re.findall(r"\]\(([^)#]+)", register):
            if not link.startswith("https://"):
                self.assertTrue((docs / link).is_file(), link)
