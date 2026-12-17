from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import tempfile
import unittest

from council.store import ledger


FIRST, SECOND = "2026-12-07", "2026-12-14"


class WeeklyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.case = self.create()

    def call(self, **args):
        with ledger(self.home, clock=lambda: datetime(2026, 12, 1, tzinfo=timezone.utc)) as store:
            return store.execute(args)

    def create(self):
        return self.call(op="create", language="fa", scope="demo", purpose="sale", save_local=True,
                         question="آیا زمان کافی داریم؟")["case_id"]

    def week(self, action, **args):
        args.setdefault("case_id", self.case)
        args.setdefault("if_version", 1)
        return self.call(op="weekly", action=action, **args)

    def start(self, **args):
        fields = dict(save_local=True, confirm="set-weekly-limit", limit_minutes=720,
                      authority="signed-1", minutes={FIRST: 600, SECOND: 720})
        return self.week("open", **{**fields, **args})

    def test_s096_peak_moves_when_launches_are_staggered(self):
        same = self.start(limit_minutes=30 * 60, minutes={FIRST: 36 * 60, SECOND: 12 * 60})
        self.assertEqual(same["violations"], [FIRST])
        self.assertEqual(same["weeks"][FIRST]["over_minutes"], 6 * 60)
        staggered = self.week("propose", if_revision=1, minutes={FIRST: 18 * 60, SECOND: 24 * 60})
        self.assertEqual(staggered["state"], "within_limit")
        duty = self.week("propose", if_revision=2, minutes={FIRST: 18 * 60, SECOND: 34 * 60})
        self.assertEqual(duty["violations"], [SECOND])
        self.assertEqual(duty["weeks"][SECOND]["over_minutes"], 4 * 60)

    def test_limit_cannot_be_removed_by_revision(self):
        opened = self.start()
        self.assertEqual(opened["state"], "within_limit")
        for minutes in ({FIRST: 840}, {FIRST: 0, SECOND: True}, {FIRST: -1, SECOND: 720},
                        {FIRST: 0, SECOND: 720, "2026-12-21": 0}):
            with self.assertRaises(ValueError):
                self.week("propose", if_revision=1, minutes=minutes)
        change = dict(if_revision=1, minutes={FIRST: 840, SECOND: 720})
        with self.assertRaises(ValueError):
            self.week("propose", **change, limit_minutes=900)
        veto = self.week("propose", **change)
        self.assertEqual(veto["state"], "rejected")
        self.assertEqual(veto["violations"], [FIRST])
        self.assertEqual(veto["weeks"][FIRST]["over_minutes"], 120)
        self.assertEqual(veto["weeks"][FIRST]["limit_revision"], 1)
        self.assertEqual(veto["weeks"][SECOND], opened["weeks"][SECOND])
        self.assertEqual(veto["revision"], 2)
        with self.assertRaises(ValueError):
            self.start(limit_minutes=900)
        with self.assertRaises(ValueError):
            self.week("propose", **change)
        self.assertEqual(self.week("status"), veto)
        self.assertNotIn(opened["owner_token"], str(veto))

    def test_input_calendar_and_failed_migration(self):
        for fields in (dict(save_local=1), dict(if_version=True), dict(limit_minutes=False),
                       dict(confirm=None), dict(minutes={}), dict(minutes={"2026-12-08": 0}),
                       dict(minutes={FIRST: 0, "2026-12-21": 10}),
                       dict(minutes={"2026-02-29": 0}), dict(minutes={FIRST: 10081})):
            with self.assertRaises(ValueError):
                self.start(**fields)
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)

    def test_version_race_and_case_edit(self):
        self.start()
        def propose(n):
            try:
                return self.week("propose", if_revision=1, minutes={FIRST: n, SECOND: 720})
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(bool(x) for x in pool.map(propose, (721, 722))), 1)
        self.assertEqual(self.week("status")["revision"], 2)
        self.call(op="record", case_id=self.case, if_version=1, save_local=True,
                  kind="constraint", mechanism="risk", body="New cap", source="owner")
        for version in (1, 2):
            with self.assertRaises(ValueError):
                self.week("status", if_version=version)

    def test_owner_exception_replays_one_week_and_preserves_audit(self):
        from unittest.mock import patch
        from council import decision
        token = self.start()["owner_token"]
        before = self.week("propose", if_revision=1, minutes={FIRST: 840, SECOND: 720})
        amendment = dict(if_revision=2, owner_token=token, authority="exception-1",
                         confirm="amend-one-week", week=FIRST, limit_minutes=900)
        for change in (dict(owner_token="invalid"), dict(week="2026-12-21"),
                       dict(limit_minutes=True), dict(confirm="yes"), dict(if_revision=True),
                       dict(minutes={FIRST: 0}), dict(authority="signed-1")):
            with self.assertRaises(ValueError):
                self.week("amend", **{**amendment, **change})
        with patch.object(decision, "_check", wraps=decision._check) as check:
            after = self.week("amend", **amendment)
            self.assertEqual(check.call_count, 1)
        self.assertEqual(after["state"], "within_limit")
        self.assertEqual(after["weeks"][FIRST]["limit_revision"], 3)
        self.assertEqual(after["weeks"][FIRST]["authority"], "exception-1")
        self.assertEqual(after["weeks"][SECOND], before["weeks"][SECOND])
        newer = self.week("propose", if_revision=3, minutes={FIRST: 900, SECOND: 721})
        self.assertEqual(newer["violations"], [SECOND])
        self.assertEqual(newer["weeks"][SECOND]["over_minutes"], 1)
        history = self.week("history")["revisions"]
        self.assertEqual(history[1:], [before, after, newer])
        self.assertNotIn(token, str(history))
        with ledger(self.home) as store:
            self.assertNotIn(token, "".join(store.db.iterdump()))

    def test_owner_token_scope_and_delete(self):
        token = self.start()["owner_token"]
        other = self.create()
        self.start(case_id=other)
        with self.assertRaises(ValueError):
            self.week("amend", case_id=other, if_revision=1, owner_token=token, authority="changed",
                      confirm="amend-one-week", week=FIRST, limit_minutes=900)
        self.call(op="forget", case_id=self.case, if_version=1, confirm="delete-case")
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM weekly_checks").fetchone()[0], 1)
            self.assertNotIn(self.case, "".join(store.db.iterdump()))
            self.assertFalse(store.db.execute("PRAGMA foreign_key_check").fetchall())

    def test_combined_screen_preserves_both_vetoes_and_requires_current_revision(self):
        token = self.start()["owner_token"]

        def panel(days):
            opened = self.call(op="board", action="open", case_id=self.case, if_version=1,
                               save_local=True, buyer="A", runway=80, sources=[
                                   dict(id="term", family="sales", kind="amendment",
                                        buyer="A", days=days)])
            ref = opened["board_id"]
            pending = self.week("screen", board_id=ref, if_revision=1)
            self.assertEqual(pending["blockers"], ["payment"])
            for reviewer in opened["tokens"]:
                self.call(op="board", action="submit", case_id=self.case, board_id=ref,
                          source="term", token=reviewer)
            return ref

        covered, late = panel(60), panel(90)
        self.week("propose", if_revision=1, minutes={FIRST: 840, SECOND: 720})
        with self.assertRaises(ValueError):
            self.week("screen", if_revision=1, board_id=covered)
        with self.assertRaises(ValueError):
            self.week("screen", if_revision=2, board_id=covered, state="within_limit")
        self.assertEqual(self.week("screen", if_revision=2, board_id=covered)["blockers"], ["weekly"])
        self.assertEqual(self.week("screen", if_revision=2, board_id=late)["blockers"],
                         ["weekly", "payment"])
        self.week("amend", if_revision=2, week=FIRST, limit_minutes=900, owner_token=token,
                  authority="approved", confirm="amend-one-week")
        self.assertEqual(self.week("screen", if_revision=3, board_id=late)["blockers"], ["payment"])
        ready = self.week("screen", if_revision=3, board_id=covered)
        self.assertEqual(ready["blockers"], [])
        self.assertFalse(ready["independent_review"])
        self.assertNotIn(token, str(ready))

    def test_s038_case_edits_cannot_reset_limits_or_exceptions(self):
        token = self.start()["owner_token"]
        self.week("amend", if_revision=1, owner_token=token, authority="exception",
                  confirm="amend-one-week", week=FIRST, limit_minutes=900)
        self.call(op="record", case_id=self.case, if_version=1, save_local=True,
                  kind="observation", mechanism="sales", source="new", body="New data")
        with self.assertRaises(ValueError):
            self.start(if_version=2, minutes={FIRST: 840}, limit_minutes=900)
        resume = dict(if_version=2, if_revision=2, from_version=1, save_local=True,
                      minutes={FIRST: 840, SECOND: 840})
        for change in (dict(if_revision=1), dict(minutes={FIRST: 840}), dict(from_version=True),
                       dict(limit_minutes=900), dict(save_local=False)):
            with self.assertRaises(ValueError):
                self.week("resume", **{**resume, **change})
        check = self.week("resume", **resume)
        self.assertEqual(check["violations"], [SECOND])
        self.assertEqual(check["weeks"][FIRST]["authority"], "exception")
        self.assertEqual(check["revision"], 3)
        self.assertEqual(self.week("amend", if_version=2, if_revision=3, owner_token=token,
                                   authority="updated", confirm="amend-one-week", week=SECOND,
                                   limit_minutes=900)["state"], "within_limit")

    def test_restoring_an_old_schedule_cannot_clear_a_new_veto(self):
        from pathlib import Path
        import shutil
        self.start()
        path = Path(self.home)/"private/council.sqlite3"
        backup = shutil.copyfile(path, Path(self.home)/"backup")
        self.week("propose", if_revision=1, minutes={FIRST: 840, SECOND: 720})
        shutil.copyfile(backup, path)
        with self.assertRaises(ValueError):
            self.week("status")
