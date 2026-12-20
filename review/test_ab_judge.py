"""Blind A/B judge: answers are hidden behind X/Y and scores map back to the right input."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("ab_judge", Path(__file__).resolve().parents[1] / "tools/eval/ab_judge.py")
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)


class JudgeTests(unittest.TestCase):
    def test_scores_map_back_and_origin_is_hidden(self):
        seen = {}

        def fake_run(cmd, input, **kwargs):
            seen["prompt"] = input
            x_is_first = input.index("ANSWER X:\nFIRST-ANSWER") >= 0 if "ANSWER X:\nFIRST-ANSWER" in input else False
            side = lambda n: {k: {"score": n, "reason": "r"} for k in ab.RUBRIC}
            verdict = {"X": side(5 if x_is_first else 1), "Y": side(1 if x_is_first else 5), "preferred": "X" if x_is_first else "Y", "why": "w"}
            return mock.Mock(stdout=json.dumps({"result": "```json\n" + json.dumps(verdict) + "\n```"}))

        with mock.patch.object(ab.subprocess, "run", fake_run):
            for seed in range(4):
                result = ab.judge("Q", "FIRST-ANSWER", "SECOND-ANSWER", seed)
                self.assertEqual(result["preferred"], "1")
                self.assertEqual(result["totals"]["1"], 5 * len(ab.RUBRIC))
        self.assertNotIn("council", seen["prompt"].split("QUESTION:")[0].lower())


if __name__ == "__main__":
    unittest.main()
