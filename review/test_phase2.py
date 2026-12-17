"""Check the annotated Phase 2 report against the original story assignments."""
from pathlib import Path
import re
import unittest

from review.benchmark import load_cases
from review.phase2 import replay


class PhaseTwoTests(unittest.TestCase):
    def test_all_assigned_stories_are_accounted_for(self):
        guide = Path(__file__).resolve().parents[1] / "docs" / "phase-2.md"
        rows = re.findall(r"^\| (S\d{3}) \| ([KBTP]) \|", guide.read_text(encoding="utf-8"), re.M)
        self.assertCountEqual(rows, [(c["id"], c["assessment"]) for c in load_cases() if c["phase"] == 2])

    def test_calculations_and_changed_facts(self):
        results = replay()
        self.assertEqual(set(results), {c["id"] for c in load_cases()
                                        if c["phase"] == 2 and c["assessment"] == "K"})
        self.assertEqual(results["S001"]["advance"]["minimum"], 3550)
        self.assertEqual(results["S002"]["delayed"]["choice"], "now")
        self.assertFalse(results["S003"]["randomized"]["causality_established"])
        self.assertFalse(results["S004"]["four"]["interval_exists"])
        self.assertEqual(results["S005"]["higher_fee"]["best_responses"], ["coast"])
        self.assertEqual(results["S006"]["higher_fee"]["status"], "eligible")
        self.assertEqual(results["S007"]["0.90"]["status"], "resolve_tie")
        self.assertEqual(results["S008"]["reduced_support"]["active"], 15)
        self.assertEqual(results["S009"]["capped"]["choices"], ["wait"])
        self.assertFalse(results["S010"]["original"]["clear"])
        self.assertTrue(results["S010"]["revised"]["clear"])
