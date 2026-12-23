"""Offline checks for the dedicated Hermes home. Never launch a model."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import strategist


class SetupTests(unittest.TestCase):
    def test_compare_without_replacing_owner_files(self):
        target = self.home / "config.yaml"
        target.write_text("owner edits")
        (self.home / strategist.SKILL / "extra").touch()
        status = strategist.profile_status(self.home)
        self.assertEqual(status["files"]["config.yaml"], "owner-edit")
        self.assertEqual(status["unexpected_skill_files"], 1)
        self.assertNotIn("owner edits", str(status))
        target.unlink()
        self.assertFalse(strategist.profile_status(self.home)["complete"])
        target.symlink_to(self.home / "SOUL.md")
        with self.assertRaises(ValueError):
            strategist.profile_status(self.home)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "council"
        self.initialize()

    def initialize(self):
        with contextlib.redirect_stdout(io.StringIO()):
            strategist.initialize(self.home)

    def test_exact_snapshot(self):
        files = {path.relative_to(self.home) for path in self.home.rglob("*") if path.is_file()}
        self.assertEqual(files, {*strategist.bundle(), Path(strategist.MARKER)})
        included = {p.name for p in (self.home / strategist.SKILL / "references").glob("*.md")}
        original = {p.name for p in (strategist.ROOT / strategist.SKILL / "references").glob("*.md")}
        self.assertEqual(included, original)
        self.assertEqual(len(included), 12)
        for rel, source in strategist.bundle().items():
            self.assertEqual((self.home / rel).read_bytes(), source.read_bytes())
        if os.name == "posix":
            self.assertEqual(self.home.stat().st_mode & 0o077, 0)
            self.assertEqual((self.home / "config.yaml").stat().st_mode & 0o077, 0)

    def test_repeated_init_preserves_owner_settings(self):
        config = self.home / "config.yaml"
        config.write_text("owner edits")
        self.initialize()
        self.assertEqual(config.read_text(), "owner edits")

    def test_refuse_unrelated_directory(self):
        existing = self.home.parent / "other"
        existing.mkdir()
        with self.assertRaisesRegex(ValueError, "already exists"):
            strategist.initialize(existing)
        self.assertEqual(list(existing.iterdir()), [])

    def test_incomplete_skill_is_reported_before_launch(self):
        (self.home / strategist.SKILL / "references/evidence.md").unlink()
        with self.assertRaisesRegex(ValueError, "evidence.md"):
            strategist.main(["--home", str(self.home), "chat"])

    def test_reject_runtime_under_checkout_or_default_home(self):
        for root in (strategist.ROOT, Path.home() / ".hermes"):
            with self.subTest(root=root), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    strategist.main(["--home", str(root / "test-case"), "skills"])
                self.assertEqual(error.exception.code, 2)

    def test_cli_and_web_permissions(self):
        for flags, tools in [([], "skills,clarify,delegation"),
                             (["--web"], "skills,clarify,delegation,web"),
                             (["--calculators"], "skills,clarify,delegation,mcp-council")]:
            with self.subTest(flags=flags):
                argv = self.launch("chat", *flags)
                self.assertEqual(argv, ["hermes", "chat", "--cli", "--skills",
                                       "strategy-council", "--toolsets", tools])

    def test_optional_plugin_is_pinned_and_configured_separately(self):
        argv = self.launch("install-routes")
        self.assertEqual(argv, ["hermes", "plugins", "install", "advanced-delegation",
                                "--ref", strategist.PLUGIN_REVISION, "--enable"])
        self.assertRegex(strategist.PLUGIN_REVISION, r"^[0-9a-f]{40}$")
        self.assertEqual(self.launch("routes"), ["hermes", "delegation", "config"])
        self.assertEqual(self.launch("show-routes"), ["hermes", "delegation", "config", "--show"])

    def launch(self, *args):
        with patch("strategist.shutil.which", return_value="hermes"), \
                patch("strategist.subprocess.call", return_value=0) as call, \
                patch.dict(os.environ, {"HERMES_HOME": "original"}):
            result = strategist.main(["--home", str(self.home), *args])
            self.assertEqual(result, 0)
            self.assertEqual(os.environ["HERMES_HOME"], "original")
            call.assert_called_once()
            self.assertEqual(call.call_args.kwargs["cwd"], self.home / "workspace")
            self.assertEqual(call.call_args.kwargs["env"]["HERMES_HOME"], str(self.home))
            return call.call_args.args[0]


if __name__ == "__main__":
    unittest.main()
