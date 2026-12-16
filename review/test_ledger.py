"""Regression coverage for the local memory implementation, without any model calls."""
import contextlib
from datetime import datetime
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import strategist
from council.policy import timestamp
from council.store import ledger


class LedgerTests(unittest.TestCase):
    def test_consistent_fraction_and_midnight_boundaries(self):
        for width in range(1, 7):
            digits = "123456"[:width]
            expected = f"2026-03-01T20:30:00.{digits.ljust(6, '0')}+00:00"
            self.assertEqual(timestamp(f"2026-03-02T00:00:00.{digits}+03:30"), expected)
        for clock in ("24:00Z", "23:59:60Z", "00:60Z", "00:00:00.1234567Z"):
            with self.subTest(clock=clock), self.assertRaises(ValueError):
                timestamp("2026-03-01T" + clock)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.now = "2026-03-01T10:00:00+00:00"
        self.path = self.home / "private/council.sqlite3"

    def clock(self):
        return datetime.fromisoformat(self.now)

    def send(self, op, **args):
        # Reopen on every call so tests include migration, persistence and restart.
        with ledger(self.home, clock=self.clock) as store:
            return store.execute(dict(op=op, **args))

    def case(self, **args):
        req = dict(scope="client1", purpose="operations", language="fa",
                   question="آیا فروشنده استخدام کنیم؟", save_local=True)
        return self.send("create", **{**req, **args})["case_id"]

    def record(self, case, **args):
        req = dict(case_id=case, if_version=1, kind="constraint", mechanism="calendar",
                   body="Keep Tuesday evening free", source="owner", save_local=True)
        return self.send("revise" if "note_id" in args else "record", **{**req, **args})

    def test_inventory_recovers_expired_note_ids_without_bodies(self):
        case = self.case(question="private prompt")
        self.case(scope="private-client")
        note = self.record(case, body="secret", valid_until="2026-03-02T00:00:00Z")
        self.now = "2026-03-03T10:00:00+00:00"
        data = self.send("inventory", scope="client1", purpose="operations")
        self.assertEqual(len(data["cases"]), 1)
        self.assertEqual(data["cases"][0]["notes"][0]["note_id"], note["note_id"])
        self.assertNotIn("secret", str(data))
        self.assertNotIn("private", str(data))

    def test_explicit_consent(self):
        for value in (False, None, "true", 1):
            with self.assertRaises(ValueError):
                self.case(save_local=value)
        case = self.case()
        with self.assertRaises(ValueError):
            self.record(case, save_local=False)
        self.assertEqual(self.send("view", case_id=case)["notes"], [])

    def test_cross_case_recall_requires_permission_same_scope_purpose_and_tag(self):
        a, b = self.case(), self.case()
        self.record(a, body="case only")
        self.record(a, if_version=2, body="authorized", share_until="2026-04-01T00:00:00Z")

        def reads(target, *tags):
            result = self.send("recall", case_id=target, mechanisms=list(tags))
            return [r["body"] for r in result["notes"]]

        self.assertEqual(reads(b), [])
        self.assertEqual(reads(b, "sales"), [])
        self.assertEqual(reads(self.case(scope="client2"), "calendar"), [])
        self.assertEqual(reads(self.case(purpose="family"), "calendar"), [])
        self.assertEqual(reads(b, "calendar"), ["authorized"])
        self.assertEqual(self.send("view", case_id=b)["notes"], [])

    def test_persian_equivalence_preserves_original(self):
        a = self.case()
        b = self.case(question="آیا در دوره جدید شرکت کنم؟")
        body = "سه‌شنبه عصر از مادرم مراقبت می‌کنم."
        self.record(a, body=body, mechanism="سه‌شنبه عصر ۱۲", share_until="2026-05-01T00:00:00Z")
        result = self.send("recall", case_id=b, mechanisms=["سه شنبه عصر ١٢"])
        self.assertEqual(result["notes"][0]["body"], body)
        self.assertEqual(result["notes"][0]["origin"], "approved_matching_tag")

    def test_revoked_or_expired_permission_blocks_replay_in_another_case(self):
        a, b = self.case(), self.case()
        before = self.now
        old = self.record(a, share_until="2026-03-02T10:00:00Z")
        args = dict(case_id=b, mechanisms=["calendar"], known_at=before)
        self.now = "2026-03-02T10:00:00+00:00"
        self.assertEqual(self.send("recall", **args)["notes"], [])
        self.record(a, note_id=old["note_id"], if_version=2, body="private correction")
        self.assertEqual(self.send("recall", **args)["notes"], [])
        self.assertEqual(self.send("recall", case_id=b, mechanisms=["calendar"])["notes"], [])

    def test_revising_without_renewal_immediately_removes_shared_history(self):
        a, b = self.case(), self.case()
        first = self.record(a, share_until="2026-04-01T10:00:00Z")
        self.now = "2026-03-02T10:00:00+00:00"
        self.record(a, note_id=first["note_id"], if_version=2, body="private correction")
        result = self.send("recall", case_id=b, mechanisms=["calendar"], known_at=first["recorded"])
        self.assertEqual(result["notes"], [])

    def test_known_at_and_valid_at_are_independent(self):
        case = self.case()
        initial = self.record(case, body="30 days")
        self.now = "2026-03-12T10:00:00+00:00"
        self.record(case, note_id=initial["note_id"], if_version=2, body="90 days",
                    valid_from="2026-03-02T08:00:00Z")
        then = "2026-03-06T14:00:00+03:30"
        old = self.send("view", case_id=case, known_at=then)
        today = self.send("view", case_id=case, valid_at=then)
        self.assertEqual(old["notes"][0]["body"], "30 days")
        self.assertEqual(today["notes"][0]["body"], "90 days")
        prior = self.send("view", case_id=case, valid_at=initial["recorded"])
        self.assertEqual(prior["notes"][0]["body"], "30 days")
        with self.assertRaises(ValueError):
            self.send("view", case_id=case, known_at="2027-01-01T00:00:00Z")

    def test_no_resurrection_after_expiry(self):
        case = self.case()
        old = self.record(case)
        self.record(case, if_version=2, note_id=old["note_id"], body="temporary",
                    valid_until="2026-03-04T00:00:00Z")
        self.now = "2026-03-04T00:00:00+00:00"
        self.assertEqual(self.send("view", case_id=case)["notes"], [])

    def test_concurrent_writers_and_rollback(self):
        case = self.case()
        with ledger(self.home, clock=self.clock) as first, ledger(self.home, clock=self.clock) as second:
            data = dict(op="record", case_id=case, if_version=1, save_local=True,
                        mechanism="cash", source="owner", kind="constraint", body="50")
            first.execute(data)
            with self.assertRaisesRegex(ValueError, "Stale"):
                second.execute(dict(data, body="110"))
        with self.assertRaises(ValueError):
            self.record(case, note_id="wrong-note", if_version=2)
        view = self.send("view", case_id=case)
        self.assertEqual(view["current_version"], 2)
        self.assertEqual([x["body"] for x in view["notes"]], ["50"])

    def test_wrong_case_wrong_kind_and_wrong_tag(self):
        a, b = self.case(), self.case()
        nid = self.record(a)["note_id"]
        with self.assertRaises(ValueError):
            self.record(b, note_id=nid)
        for override in (dict(kind="belief"), dict(mechanism="other")):
            with self.assertRaises(ValueError):
                self.record(a, if_version=2, note_id=nid, **override)

    def test_invalid_time_or_version(self):
        a = self.case()
        for bad in (dict(if_version=True), dict(valid_from="2026-03-02"),
                    dict(share_until="2027-01-01T10:00:00-03:99"),
                    dict(valid_until="2027-01-01T10:00:00+00:60"),
                    dict(valid_until="2026-03-01T10:00:00Z"), dict(share_until=""),
                    dict(source=" "), dict(kind="instruction"), dict(mechanism="")):
            with self.assertRaises(ValueError):
                self.record(a, **bad)
        self.assertEqual(self.send("view", case_id=a)["current_version"], 1)

    def test_forget_requires_exact_confirmation_and_removes_revisions(self):
        a, b = self.case(), self.case()
        n = self.record(a)["note_id"]
        self.record(a, if_version=2, note_id=n, body="corrected")
        with self.assertRaises(ValueError):
            self.send("forget", case_id=a, if_version=3, confirm="delete-note")
        with self.assertRaises(ValueError):
            self.send("forget", case_id=b, if_version=1, note_id=n, confirm="delete-note")
        receipt = self.send("forget", case_id=a, if_version=3, confirm="delete-note", note_id=n)
        self.assertIn("backups", receipt["unverified"])
        self.assertEqual(self.send("view", case_id=a, known_at=self.now)["notes"], [])
        self.record(b)
        self.send("forget", case_id=b, if_version=2, confirm="delete-case")
        with self.assertRaises(ValueError):
            self.send("view", case_id=b)
        with contextlib.closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM revisions").fetchone()[0], 0)

    def test_lesson_is_provisional_and_needs_boundary(self):
        case = self.case()
        with self.assertRaises(ValueError):
            self.record(case, kind="lesson")
        basis = self.record(case, kind="outcome", body="Buyer needed a countersignature")
        self.record(case, kind="lesson", body="Ask about signer", exception="Prepaid sale",
                    basis_id=basis["note_id"], if_version=2, valid_until="2026-05-01T00:00:00Z")
        notes = self.send("view", case_id=case)["notes"]
        self.assertEqual([x.get("status") for x in notes if x["kind"] == "lesson"], ["provisional"])

    @unittest.skipUnless(os.name == "posix", "POSIX permissions")
    def test_private_modes_and_refuse_links(self):
        self.case()
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        self.assertEqual(self.path.parent.stat().st_mode & 0o077, 0)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.case()
        self.path.unlink()
        self.path.symlink_to(self.home / "target")
        with self.assertRaises(ValueError):
            self.case()
        self.assertFalse((self.home / "target").exists())

    def test_refuse_newer_database(self):
        self.case()
        with contextlib.closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA user_version=9")
        with self.assertRaises(ValueError):
            self.case()

    def test_interview_and_cli_do_not_launch_hermes(self):
        home = self.home / "demo"
        with contextlib.redirect_stdout(io.StringIO()):
            strategist.initialize(home)

        def invoke(request):
            output = io.StringIO()
            with (
                patch("sys.stdin", io.StringIO(json.dumps(request))),
                patch("strategist.subprocess.call", side_effect=AssertionError),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(strategist.main(["--home", str(home), "case"]), 0)
            return json.loads(output.getvalue())

        for lang in ("fa", "en"):
            req = dict(op="interview", language=lang)
            self.assertEqual(len(invoke(req)["options"]), 4)
            self.assertTrue(invoke(dict(req, choice="skip"))["skipped"])
            self.assertFalse(invoke(dict(req, choice="B"))["saved"])
        self.assertFalse((home / "private").exists())
        created = invoke(dict(op="create", language="en", scope="demo", purpose="sales",
                              question="Hire?", save_local=True))
        self.assertEqual(invoke(dict(op="view", case_id=created["case_id"]))["question"], "Hire?")

    def test_correcting_basis_invalidates_lesson_and_forgetting_cascades(self):
        a, b = self.case(), self.case()
        evidence = self.record(a, kind="observation", body="PRIVATE buyer record")
        lesson = dict(kind="lesson", body="Ask for signer", exception="Prepaid",
                      basis_id=evidence["note_id"], valid_until="2026-06-01T00:00:00Z",
                      share_until="2026-05-01T00:00:00Z")
        with self.assertRaises(ValueError):
            self.record(b, **lesson)
        saved = self.record(a, if_version=2, **lesson)
        previous = self.now
        lookup = dict(case_id=b, mechanisms=["calendar"])
        recalled = self.send("recall", **lookup)
        self.assertNotIn("PRIVATE", str(recalled))
        self.assertNotIn(evidence["note_id"], str(recalled))
        self.assertEqual([x["body"] for x in recalled["notes"]], ["Ask for signer"])
        self.now = "2026-03-03T10:00:00+00:00"
        self.record(a, if_version=3, note_id=evidence["note_id"], kind="observation",
                    body="Corrected buyer record")
        self.assertEqual(self.send("recall", **lookup)["notes"], [])
        self.assertEqual(self.send("recall", known_at=previous, **lookup)["notes"], [])
        self.assertEqual(len(self.send("view", case_id=a)["notes"]), 1)
        self.assertEqual(len(self.send("view", case_id=a, known_at=previous)["notes"]), 2)
        self.record(a, if_version=4, note_id=saved["note_id"], **lesson)
        self.assertEqual(len(self.send("recall", **lookup)["notes"]), 1)
        self.send("forget", case_id=a, if_version=5, confirm="delete-note",
                  note_id=evidence["note_id"])
        self.assertEqual(self.send("view", case_id=a, known_at=previous)["notes"], [])
        self.assertEqual(self.send("recall", **lookup)["notes"], [])

    def test_belief_or_expired_observation_cannot_ground_a_lesson(self):
        case = self.case()
        belief = self.record(case, kind="belief")
        observation = self.record(case, if_version=2, kind="observation",
                                  valid_until="2026-03-02T00:00:00Z")
        self.now = "2026-03-02T10:00:00+00:00"
        for basis in [belief, observation]:
            with self.assertRaises(ValueError):
                self.record(case, if_version=3, kind="lesson", exception="prepaid sale",
                            basis_id=basis["note_id"], valid_until="2026-05-01T00:00:00Z")

    def test_malformed_requests_do_not_advance_version(self):
        case = self.case()
        for bad in [dict(op="view", case_id=case, extra="unknown"),
                    dict(op="recall", case_id=case, mechanisms="not-list"),
                    dict(op="record", case_id=case, note_id="x"), dict(op="revise"),
                    None, dict(op="post")]:
            with ledger(self.home, clock=self.clock) as store, self.assertRaises(ValueError):
                store.execute(bad)
        self.assertEqual(self.send("view", case_id=case)["current_version"], 1)

    def test_ranked_recall_keeps_constraints_and_a_matching_counterexample(self):
        a, b = self.case(), self.case()
        self.record(b, kind="preference", body="current case")
        for version, (kind, body) in enumerate([
            ("constraint", "protected hours"), ("observation", "invoice invoice"),
            ("counterexample", "invoice paid but implementation never started"),
            ("belief", "other issue")], 1):
            self.record(a, if_version=version, kind=kind, body=body,
                        share_until="2026-03-15T00:00:00Z")
        args = dict(case_id=b, mechanisms=["calendar"], limit=1)
        notes = self.send("recall", query="invoice", **args)["notes"]
        self.assertCountEqual([n["kind"] for n in notes],
                              ["preference", "constraint", "observation", "counterexample"])
        unrelated = self.send("recall", query="discount", **args)["notes"]
        self.assertEqual(len(unrelated), 2)
        for bad in (dict(query="*"), dict(query="invoice", limit=False), dict(limit=1)):
            with self.assertRaises(ValueError):
                self.send("recall", **{**args, **bad})

    def test_persian_ranked_recall_cannot_widen_permissions(self):
        source, target = self.case(), self.case()
        detail = dict(kind="observation", body="پیگیری سفارش ۱۲", share_until="2026-04-01T00:00:00Z")
        saved = self.record(source, **detail)
        self.record(source, if_version=2, **{**detail, "share_until": None})
        self.record(self.case(scope="another"), **detail)
        args = dict(case_id=target, query='"پيگيري" OR * 12')
        self.assertEqual(self.send("recall", **args)["notes"], [])
        args["mechanisms"] = ["calendar"]
        results = self.send("recall", **args)["notes"]
        self.assertEqual([r["body"] for r in results], [detail["body"]])
        self.send("forget", case_id=source, if_version=3, note_id=saved["note_id"],
                  confirm="delete-note")
        self.assertEqual(self.send("recall", **args)["notes"], [])

    def test_scheduled_evidence_change_takes_effect_on_its_start_date(self):
        a, b = self.case(), self.case()
        basis = self.record(a, kind="observation", body="Payment in 30 days")
        self.now = "2026-03-02T10:00:00+00:00"
        boundary = "2026-04-01T00:00:00+00:00"
        self.record(a, if_version=2, note_id=basis["note_id"], kind="observation",
                    body="Payment in 60 days", valid_from=boundary)
        self.record(a, if_version=3, kind="lesson", body="Check cash on day 30",
                    basis_id=basis["note_id"], exception="Prepaid",
                    valid_until="2026-06-01T00:00:00Z", share_until="2026-05-01T00:00:00Z")
        prior = self.now
        lookup = dict(case_id=b, mechanisms=["calendar"])
        self.assertEqual(len(self.send("view", case_id=a)["notes"]), 2)
        self.assertEqual(len(self.send("recall", **lookup)["notes"]), 1)
        self.now = boundary
        self.assertEqual([x["body"] for x in self.send("view", case_id=a)["notes"]],
                         ["Payment in 60 days"])
        self.assertEqual(self.send("recall", **lookup)["notes"], [])
        self.assertEqual(self.send("recall", known_at=prior, **lookup)["notes"], [])
        self.assertEqual(len(self.send("view", case_id=a, valid_at=prior)["notes"]), 2)
