"""Profile integrity, migration and bounded request regressions."""
from contextlib import redirect_stdout, closing
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import strategist
from council.cli import run
from council.operations import calendar, capacity
from council.store import ledger, _extend


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "profile"
        with redirect_stdout(io.StringIO()):
            strategist.initialize(self.home)

    def test_bad_marker_edit_and_linked_workspace(self):
        marker = self.home / strategist.MARKER
        initial = marker.read_bytes()
        marker.write_text("{}")
        status = strategist.profile_status(self.home)
        self.assertFalse(status["complete"])
        self.assertFalse(status["approved_runtime"])
        marker.write_bytes(initial)
        (self.home / "config.yaml").write_text("edited")
        self.assertFalse(strategist.profile_status(self.home)["approved_runtime"])
        (self.home / "workspace").rename(self.home / "old")
        (self.home / "workspace").symlink_to(self.home / "old")
        with self.assertRaises(ValueError):
            strategist.check_installation(self.home)

    def test_interruption_and_repeated_explicit_switch(self):
        other = self.root / "next"
        (self.home / "config.yaml").write_text("owner-only")
        (self.home / "auth.json").write_text("private fixture")
        with patch("strategist.json.dump", side_effect=OSError("interrupted")), self.assertRaises(OSError):
            strategist.initialize(other)
        self.assertFalse(other.exists())
        with redirect_stdout(io.StringIO()):
            strategist.initialize(other)
        for profile in (other, self.home, other, self.home):
            strategist.check_installation(profile)
        self.assertFalse((other / "auth.json").exists())
        self.assertEqual((self.home / "config.yaml").read_text(), "owner-only")
        self.assertTrue(strategist.profile_status(other)["matches_bundle"])

    def test_omitted_trigger_and_index(self):
        for kind, name in (("TRIGGER", "erase_settlement"), ("INDEX", "job_states")):
            home = self.root / kind
            home.mkdir(mode=0o700)
            with ledger(home) as s, s.db:
                _extend(s.db, 18, True)
                s.db.execute(f"DROP {kind} {name}")
            with self.assertRaises(ValueError), ledger(home):
                pass

    def test_bounded_work(self):
        with self.assertRaises(ValueError):
            capacity(dict(op="capacity", hours=1, fixed=0, onboarding=1, support=0,
                          active=0, target=5000, months=5000))
        slot = dict(start="2026-01-01T00:00Z", end="2026-01-02T00:00Z")
        with self.assertRaises(ValueError):
            calendar(dict(op="calendar", required=[slot]*129, protected=[slot]*129))

    def test_bounded_json_before_creating_a_journal(self):
        request = dict(op="create", language="en", scope="demo", purpose="sale", save_local=True)
        for question in ("a"*1100000, "["*2000):
            body = json.dumps(dict(request, question=question)) if question[0]=="a" else question
            with self.assertRaises(ValueError), redirect_stdout(io.StringIO()):
                run(self.home, io.StringIO(body))
        self.assertFalse((self.home / "private").exists())

    def test_protection_structure_and_serial_gap(self):
        for i, sql in enumerate(("CREATE TRIGGER forged AFTER INSERT ON revocations BEGIN SELECT 1; END",
                                 "DELETE FROM revocations WHERE serial=2",
                                 "UPDATE revocations SET action='clock' WHERE serial=1")):
            home = self.root / str(i)
            home.mkdir(mode=0o700)
            with ledger(home) as s:
                s.execute(dict(op="create", language="en", scope="demo", purpose="sale", question="time", save_local=True))
                s.execute(dict(op="create", language="en", scope="demo", purpose="sale", question="time", save_local=True))
            with closing(sqlite3.connect(home / "revocations.sqlite3")) as db, db:
                db.execute(sql)
            with self.subTest(sql=sql), self.assertRaises(ValueError), ledger(home):
                pass

    def test_excessive_transaction_time_rolls_back_mutation(self):
        with ledger(self.home) as store:
            with patch("time.monotonic", side_effect=[0, 60]), self.assertRaises(ValueError):
                store.execute(dict(op="create", language="en", scope="demo", purpose="sale",
                                   question="delay", save_local=True))
            self.assertEqual(store.db.execute("SELECT count(*) FROM cases").fetchone()[0], 0)
