"""Synthetic case to Hermes. The subprocess boundary is mocked for every test."""
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import strategist


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "home"
        with redirect_stdout(io.StringIO()):
            strategist.initialize(self.home)
        for mock in (patch.dict("os.environ", {"HERMES_TUI_GATEWAY_URL": ""}),
                     patch("council.cli.shutil.which", return_value="/trusted/hermes"),
                     patch("council.cli.subprocess.run")):
            self.process = mock.start()
            self.addCleanup(mock.stop)
        self.process.return_value.returncode = 0
        self.case = self.invoke("case", dict(op="create", language="fa", scope="demo",
                                            purpose="work", question="PRIVATE", save_local=True))["case_id"]
        self.note = dict(op="record", case_id=self.case, kind="observation", mechanism="sales",
                         source="PRIVATE", if_version=1, save_local=True, body="بودجه تأیید شد")
        self.nid = self.invoke("case", self.note)["note_id"]
        self.fields = dict(case_id=self.case, note_ids=[self.nid], question="استخدام کنیم؟",
                           provider="example", model="example-model",
                           expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat())
        self.preview = self.invoke("case", dict(self.fields, op="preview"))
        self.approved = dict(self.fields, op="advise", confirm="send-to-hermes",
                             digest=self.preview["digest"])
        self.process.assert_not_called()

    def invoke(self, command, fields):
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(json.dumps(fields))), redirect_stdout(output):
            code = strategist.main(["--home", str(self.home), command])
        return json.loads(output.getvalue()) if command == "case" else code

    def test_explicit_send_uses_reviewed_utf8_stdin_and_propagates_exit(self):
        self.process.return_value.returncode = 7
        self.assertEqual(self.invoke("advise", self.approved), 7)
        self.process.assert_called_once()
        (args,), kwargs = self.process.call_args
        self.assertEqual(args, ["/trusted/hermes", "chat", "--cli", "--safe-mode", "--oneshot",
                                "--quiet", "--provider", "example", "--model", "example-model",
                                "--toolsets", "clarify", "--query-file", "-"])
        self.assertEqual(kwargs["input"].decode(), self.preview["prompt"])
        self.assertNotIn(b"PRIVATE", kwargs["input"])
        self.assertEqual(kwargs["env"]["HERMES_HOME"], str(self.home))
        self.assertEqual(kwargs["cwd"], self.home / "workspace")

    def test_s092_optional_receipt_matches_hermes_input_without_private_values(self):
        log = io.StringIO()
        with redirect_stderr(log):
            self.invoke("advise", dict(self.approved, receipt=True))
        receipt = json.loads(log.getvalue())
        payload = self.process.call_args.kwargs["input"]
        self.assertEqual(receipt["boundary"], "hermes_stdin")
        self.assertEqual(receipt["provider_delivery"], "unverified")
        self.assertEqual(receipt["prompt_sha256"], sha256(payload).hexdigest())
        self.assertEqual(receipt["byte_count"], len(payload))
        self.assertNotIn("PRIVATE", str(receipt))
        self.assertNotIn(self.note["body"], str(receipt))
        self.assertNotIn(self.nid, str(receipt))

    def test_loopback_custom_endpoint_is_bound_and_checked_before_acceptance(self):
        for bad in (dict(provider="custom"), dict(base_url="http://127.0.0.1:8787/v1"),
                    dict(provider="custom", base_url="https://api.example.com/v1"),
                    dict(provider="custom", base_url="http://127.0.0.1/v1"),
                    dict(provider="custom", base_url="http://localhost:8787/v1"),
                    dict(provider="custom", base_url="http://user:pw@127.0.0.1:8787/v1"),
                    dict(provider="custom", base_url="http://127.0.0.1:8787/v1?x=1")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.invoke("case", dict(self.fields, op="preview", **bad))
        fields = dict(self.fields, provider="custom", base_url="http://127.0.0.1:8787/v1")
        preview = self.invoke("case", dict(fields, op="preview"))
        self.assertEqual(preview["base_url"], "http://127.0.0.1:8787/v1")
        self.assertNotEqual(preview["digest"], self.invoke(
            "case", dict(fields, op="preview", base_url="http://127.0.0.1:9999/v1"))["digest"])
        approved = dict(fields, op="advise", confirm="send-to-hermes", digest=preview["digest"])
        with patch("council.cli.build_opener", side_effect=OSError("refused")), \
                self.assertRaises(ValueError):
            self.invoke("advise", approved)
        self.process.assert_not_called()
        with patch("council.cli.build_opener"):
            self.assertEqual(self.invoke("advise", approved), 0)  # Not burned by the failed check.
        (args,), _ = self.process.call_args
        self.assertEqual(args[6:12], ["--provider", "custom", "--base-url", "http://127.0.0.1:8787/v1",
                                      "--api-key", "local"])
        self.assertIn("127.0.0.1", self.process.call_args.kwargs["env"]["NO_PROXY"])

    def test_reject_stale_or_altered_approval(self):
        for change in (dict(confirm=False), dict(provider="elsewhere"), dict(digest=""),
                       dict(op="preview"), dict(note_ids=[]), dict(prompt="bypass"),
                       dict(expires_at="2020-01-01T00:00:00Z")):
            with self.assertRaises(ValueError):
                self.invoke("advise", dict(self.approved, **change))
        with self.assertRaises(ValueError):
            self.invoke("case", self.approved)
        with patch.dict("os.environ", {"HERMES_TUI_GATEWAY_URL": "https://example.invalid"}):
            with self.assertRaises(ValueError):
                self.invoke("advise", self.approved)
        self.invoke("case", dict(self.note, op="revise", if_version=2, note_id=self.nid))
        with self.assertRaisesRegex(ValueError, "changed"):
            self.invoke("advise", self.approved)
        self.process.assert_not_called()

    def test_forgotten_note_not_sent(self):
        self.invoke("case", dict(op="forget", case_id=self.case, note_id=self.nid,
                                 if_version=2, confirm="delete-note"))
        with self.assertRaisesRegex(ValueError, "unavailable"):
            self.invoke("advise", self.approved)
        self.process.assert_not_called()

    @unittest.skipUnless(find_spec("hermes_cli"), "Optional Hermes v1.0.4 integration check")
    def test_hermes_accepts_command_and_reads_exact_prompt_without_network(self):
        self.invoke("advise", self.approved)
        (cmd,), kwargs = self.process.call_args
        with patch.dict("os.environ", {"HERMES_HOME": str(self.home)}):
            from hermes_cli._parser import build_top_level_parser
            from hermes_cli import gateway_chat
            parser, _, _ = build_top_level_parser()
            args = parser.parse_args(cmd[1:])
            with (
                patch("sys.stdin", io.StringIO(kwargs["input"].decode())),
                patch.object(gateway_chat, "_register_terminal_process"),
                patch.object(gateway_chat, "run_gateway_chat", return_value=0) as gateway,
            ):
                self.assertEqual(gateway_chat.launch_from_args(args), 0)
                gateway.assert_awaited_once()
                self.assertEqual(gateway.await_args.args[0].query, self.preview["prompt"])
