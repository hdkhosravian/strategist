import json
from datetime import datetime
import tempfile
from pathlib import Path
import unittest

from council.brief import prepare
from council.store import ledger


class BriefTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.now = "2026-03-01T10:00:00+00:00"
        context = ledger(Path(home.name), clock=lambda: datetime.fromisoformat(self.now))
        self.store = context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        self.creation = dict(op="create", language="fa", scope="client", purpose="work",
                             question="PRIVATE question", save_local=True)
        self.case = self.store.execute(self.creation)["case_id"]
        self.note = dict(op="record", case_id=self.case, if_version=1, save_local=True,
                         mechanism="approval", kind="observation", source="PRIVATE source",
                         body="تأیید نهایی هنوز نرسیده است.")
        self.nid = self.store.execute(self.note)["note_id"]
        self.args = dict(case_id=self.case, note_ids=[self.nid], question="استخدام کنیم؟",
                         model="vendor/model-1.0", provider="example",
                         expires_at="2026-03-02T00:00:00Z")

    def test_preview_contains_only_selected_data(self):
        self.store.execute(dict(self.note, if_version=2, body="PRIVATE note"))
        preview = prepare(self.store, **self.args)
        for excluded in ("PRIVATE", self.case, self.nid, "client", "approval"):
            self.assertNotIn(excluded, preview["prompt"])
        body = json.loads(preview["prompt"].split("\n", 1)[1])
        self.assertEqual(body["notes"], [{"body": self.note["body"], "kind": "observation"}])
        self.assertEqual(body["language"], "fa")

    def test_digest_binds_route_question_and_edit(self):
        before = prepare(self.store, **self.args)["digest"]
        self.now = "2026-03-01T11:00:00+00:00"
        self.assertEqual(before, prepare(self.store, **self.args)["digest"])
        for change in (dict(provider="changed"), dict(model="another"), dict(question="new"),
                       dict(note_ids=[]), dict(expires_at="2026-03-03T00:00:00Z")):
            self.assertNotEqual(before, prepare(self.store, **{**self.args, **change})["digest"])
        self.store.execute(dict(self.note, op="revise", if_version=2, note_id=self.nid))
        self.assertNotEqual(before, prepare(self.store, **self.args)["digest"])

    def test_private_expired_or_revoked_selections_rejected(self):
        other = self.store.execute(self.creation)["case_id"]
        args = dict(self.args, case_id=other, mechanisms=["approval"])
        with self.assertRaises(ValueError):
            prepare(self.store, **args)
        update = dict(self.note, op="revise", if_version=2, note_id=self.nid,
                      share_until="2026-03-01T12:00:00Z")
        self.store.execute(update)
        self.assertIn(self.note["body"], prepare(self.store, **args)["prompt"])
        self.now = "2026-03-01T12:00:00+00:00"
        with self.assertRaises(ValueError):
            prepare(self.store, **args)
        self.store.execute(dict(op="forget", confirm="delete-note", case_id=self.case,
                                note_id=self.nid, if_version=3))
        with self.assertRaises(ValueError):
            prepare(self.store, **self.args)

    def test_bad_request_rejected(self):
        for change in (dict(note_ids=[self.nid] * 2), dict(provider="--quiet"),
                       dict(model="--model"), dict(expires_at=self.now), dict(question=" ")):
            with self.assertRaises(ValueError):
                prepare(self.store, **{**self.args, **change})
