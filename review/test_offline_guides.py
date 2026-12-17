"""Exercise documented JSON with the real launcher, without executing Markdown shell text."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class OfflineGuidesTests(unittest.TestCase):
    def test_examples_are_local_and_do_not_create_journal(self):
        expected = {
            "cash": ("floor_status", "breach"),
            "research_plan": ("manual_only", True),
            "evidence": ("status", "unknown"),
            "report_growth": ("growth_percent", "-10"),
            "quote_review": ("eligible", {"vendor": 835}),
            "information": ("choice", "test"),
            "compare_rates": ("reversal", True),
            "partnership": ("status", "decline"),
            "capacity": ("active", 13),
            "calendar": ("clear", False),
            "regret": ("choices", ["stage"]),
        }
        seen = set()
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "profile"
            command = [sys.executable, "-B", str(ROOT / "strategist.py"), "--home", str(home)]
            subprocess.check_output([*command, "init"])
            for name in ("analysis.md", "cash.md", "evidence.md", "source-review.md"):
                guide = (ROOT / "docs" / name).read_text(encoding="utf-8")
                for raw in re.findall(r"<<'JSON'\n(.*?)\nJSON", guide, re.S):
                    op = json.loads(raw)["op"]
                    with self.subTest(guide=name, op=op):
                        self.assertIn(op, expected)
                        field, value = expected[op]
                        output = subprocess.check_output([*command, "case"], input=raw.encode("utf-8"))
                        self.assertEqual(json.loads(output)[field], value)
                        self.assertFalse((home / "private").exists())
                        seen.add(op)
        self.assertEqual(seen, set(expected))
