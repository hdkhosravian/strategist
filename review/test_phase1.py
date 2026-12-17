"""Owner-controlled continuity across fresh sessions, without accounts or providers."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from council import brief
from council.intake import TOPICS, interview
from council.store import ledger
from review.benchmark import load_cases

ROOT = Path(__file__).resolve().parents[1]
EXPIRY = "2027-01-01T00:00Z"


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.path = self.home / "private/council.sqlite3"
        self.history = self.home / "revocations.sqlite3"
        self.now = "2026-03-01T10:00:00+00:00"
        self.source = self.create("personal")
        self.target = self.create("company", "fa")

    def send(self, op, **args):
        with ledger(self.home, clock=lambda: datetime.fromisoformat(self.now)) as store:
            return store.execute(dict(op=op, **args))

    def create(self, scope, language="en"):
        return self.send("create", scope=scope, purpose="review", language=language,
                         question="PRIVATE", save_local=True)["case_id"]

    def write(self, version, body, **kwargs):
        data = dict(if_version=version, case_id=self.source, body=body, source="PRIVATE",
                    kind="constraint", mechanism="limit", save_local=True)
        return self.send("revise" if "note_id" in kwargs else "record", **{**data, **kwargs})

    def grant(self, note, topic, **kwargs):
        data = dict(action="grant", case_id=self.source, note_id=note["note_id"],
                    recipient=self.target, topic=topic, save_local=True, expires_at=EXPIRY,
                    if_version=note["version"], confirm="share-" + topic)
        if topic == "household":
            data["rule"] = "household_no_debt"
        return self.send("continuity", **{**data, **kwargs})

    def check(self, topic, **kwargs):
        data = dict(action="check", case_id=self.target, topic=topic, save_local=True)
        return self.send("continuity", **{**data, **kwargs})

    def test_s011_exception_then_permanent_revision_without_rewriting_may(self):
        cap = self.write(1, "two trips")
        self.write(2, "launch exception: four", valid_from="2026-05-01T00:00Z",
                   valid_until="2026-06-01T00:00Z")
        self.now = "2026-06-01T00:00:00+00:00"
        def limits(**args):
            return {r["body"] for r in self.send("view", case_id=self.source, **args)["notes"]}
        self.assertEqual(limits(), {"two trips"})
        self.write(3, "three trips", note_id=cap["note_id"])
        self.assertEqual(limits(), {"three trips"})
        self.assertEqual(limits(known_at="2026-05-10T00:00Z"), {"two trips", "launch exception: four"})

    def test_s012_explicit_grant_and_personal_guarantee(self):
        note = self.write(1, "PRIVATE household cap")
        for bad in (dict(confirm=True), dict(rule=None), dict(save_local=False), dict(recipient=self.source),
                    dict(expires_at="2026-01-01T00:00Z"), dict(if_version=1)):
            with self.assertRaises(ValueError):
                self.grant(note, "household", **bad)
        self.grant(note, "household")
        for guarantee, expected in ((None, "check_personal_guarantee"),
                                    (False, "company_credit_separate"),
                                    (True, "reopen_household_exposure")):
            result = self.check("household", personal_guarantee=guarantee)
            self.assertEqual(result["status"], expected)
            self.assertNotIn("PRIVATE", str(result))
        self.assertEqual(self.send("recall", case_id=self.target, mechanisms=["limit"])["notes"], [])
        self.now = "2027-01-01T00:00:00+00:00"
        self.assertEqual(self.check("household", personal_guarantee=True)["status"], "no_authorized_match")

    def test_overlapping_broad_permission_refused_and_migration_rolled_back(self):
        note = self.write(1, "do not reclassify", kind="observation", share_until=EXPIRY)
        with self.assertRaisesRegex(ValueError, "case-only"):
            self.grant(note, "public", public_id="filing")
        with ledger(self.home) as store:
            self.assertEqual(store.db.execute("PRAGMA user_version").fetchone()[0], 3)
        self.assertEqual(self.send("view", case_id=self.source)["current_version"], 2)

    def test_s013_no_keyword_match_half_open_overlap_and_correction(self):
        note = self.write(1, "مراقبت از مادرم")
        window = dict(start="2026-03-03T18:00+03:30", end="2026-03-03T20:00+03:30")
        self.grant(note, "calendar", window=window)
        def read(required, start="2026-03-03T16:00Z"):
            return self.check("calendar", attendance_required=required,
                              window=dict(start=start, end="2026-03-03T17:00Z"))
        self.assertIn("تداخل", read(True)["answer"])
        self.assertNotIn("مادرم", str(read(True)))
        self.assertIn("ضبط", read(False)["answer"])
        self.assertEqual(read(True, "2026-03-03T16:30Z")["status"], "no_authorized_match")
        self.write(3, "Corrected time", note_id=note["note_id"])
        self.assertEqual(read(True)["status"], "no_authorized_match")

    def test_s014_delete_note_revisions_and_dependent_then_restore_twice(self):
        obs = self.write(1, "PRIVATE", kind="observation")
        self.write(2, "PRIVATE revised", note_id=obs["note_id"], kind="observation")
        self.write(3, "derived", kind="lesson", basis_id=obs["note_id"],
                   exception="other", valid_until=EXPIRY)
        self.write(4, "keep")
        backup = shutil.copy2(self.path, self.home / "backup")
        receipt = self.send("forget", case_id=self.source, if_version=5,
                            confirm="delete-note", note_id=obs["note_id"])
        self.assertEqual(receipt["inventory"]["removed"], dict(notes=2, revisions=3))
        self.assertIn("exports", receipt["inventory"]["external_pending"])
        self.assertNotIn(b"PRIVATE", self.history.read_bytes())
        for _ in range(2):
            shutil.copy2(backup, self.path)
            result = self.send("view", case_id=self.source, known_at=self.now)
            self.assertEqual([r["body"] for r in result["notes"]], ["keep"])
            self.assertEqual(result["current_version"], 6)
        self.send("forget", case_id=self.source, if_version=6, confirm="delete-case")
        shutil.copy2(backup, self.path)
        with self.assertRaisesRegex(ValueError, "Unknown case"):
            self.send("view", case_id=self.source)
        self.assertEqual(self.send("view", case_id=self.target)["notes"], [])

    def test_s014_stale_or_missing_history_blocks_open(self):
        stale = shutil.copy2(self.history, self.home / "stale")
        self.send("forget", case_id=self.source, if_version=1, confirm="delete-case")
        shutil.copy2(stale, self.history)
        with self.assertRaisesRegex(ValueError, "stale"):
            self.send("view", case_id=self.target)
        self.history.unlink()
        with self.assertRaisesRegex(ValueError, "revocation"):
            self.send("view", case_id=self.target)

    def test_s014_withdraw_then_erase_summary_and_restore(self):
        def step(action, alias, **args):
            self.send("lineage", case_id=self.source, action=action, source_id=alias, save_local=True,
                      if_version=self.send("view", case_id=self.source)["current_version"], **args)
        for alias, origin, parents, kind in (("interview", "observed", [], "observation"),
                                            ("summary", "derived", ["interview"], "belief")):
            step("register", alias, origin=origin, parents=parents)
            step("admit", alias, confirm="admit-local", kind=kind, mechanism="sale", body="PRIVATE")
        backup = shutil.copy2(self.path, self.home / "backup")
        step("withdraw", "interview", confirm="withdraw-source")
        shutil.copy2(backup, self.path)
        self.assertFalse(self.send("view", case_id=self.source, known_at=self.now)["notes"])
        step("forget", "interview", confirm="delete-lineage")
        shutil.copy2(backup, self.path)
        self.assertFalse(self.send("inventory", purpose="review", scope="personal")["cases"][0]["notes"])
        self.assertNotIn(b"interview", self.history.read_bytes())

    def test_s015_replay_recommendation_and_late_discovery(self):
        note = self.write(1, "30 days", kind="observation")
        self.now = "2026-03-06T09:00:00+00:00"
        self.write(2, "proceed on 30 days", kind="recommendation")
        then = self.now
        self.now = "2026-03-12T10:00:00+00:00"
        self.write(3, "90 days", kind="observation", note_id=note["note_id"],
                   valid_from="2026-03-02T00:00Z")
        for args, term in ((dict(known_at=then), "30 days"), (dict(valid_at=then), "90 days")):
            notes = self.send("view", case_id=self.source, **args)["notes"]
            self.assertCountEqual([n["body"] for n in notes], [term, "proceed on 30 days"])

    def test_s017_public_field_only_and_no_grant_resurrection(self):
        other = self.create("company")
        self.write(1, "PRIVATE price", kind="observation")
        note = self.write(2, "published date", kind="observation")
        self.grant(note, "public", public_id="filing-1")
        def read(case):
            return self.check("public", public_id="filing-1", case_id=case)["fields"]
        self.assertEqual(read(self.target), ["published date"])
        self.assertEqual(read(other), [])
        log = self.send("continuity", case_id=self.target, action="log")["access"]
        self.assertEqual(log[0]["released"], 1)
        self.assertNotIn("PRIVATE", str(log))
        self.assertNotIn(self.source, str(log))
        backup = shutil.copy2(self.path, self.home / "backup")
        self.write(4, "new private version", note_id=note["note_id"], kind="observation")
        self.assertEqual(read(self.target), [])
        shutil.copy2(backup, self.path)
        self.assertEqual(read(self.target), [])

    def test_revoke_only_one_grant_survives_restore(self):
        note = self.write(1, "no household borrowing")
        first = self.grant(note, "household")
        other = self.create("other")
        self.grant(note, "household", if_version=3, recipient=other)
        backup = shutil.copy2(self.path, self.home / "backup")
        fields = dict(action="revoke", if_version=4, grant_id=first["grant_id"],
                      confirm="revoke-grant", save_local=True)
        with self.assertRaises(ValueError):
            self.send("continuity", case_id=self.target, **fields)
        self.send("continuity", case_id=self.source, **fields)
        shutil.copy2(backup, self.path)
        self.assertEqual(self.check("household", personal_guarantee=True)["status"], "no_authorized_match")
        self.assertEqual(self.check("household", personal_guarantee=True, case_id=other)["status"],
                         "reopen_household_exposure")
        permissions = self.send("continuity", action="permissions", case_id=self.source)
        self.assertEqual([p["recipient"] for p in permissions["permissions"]], [other])

    def test_s018_owner_clarifies_pending_scopes(self):
        note = self.write(1, "80")
        def review(version, scope, limit):
            return self.send("budget", case_id=self.source, note_id=note["note_id"],
                             base_version=2, if_version=version, save_local=True,
                             proposals=[dict(scope="all", limit=110), dict(scope=scope, limit=limit)])
        self.assertEqual(review(2, "all", 50)["status"], "ask_owner")
        for version, value in ((2, 50), (3, 60), (3, True)):
            with self.assertRaises(ValueError):
                review(version, "bid", value)
        self.assertEqual(review(3, "bid", 50)["protective_limits"], {"all": 110, "bid": 50})

    def test_s018_both_arrival_orders_and_project_exception(self):
        for first, last, scope in ((110, 50, "all"), (50, 110, "all"), (110, 50, "bid")):
            self.source = self.create("budget")
            note = self.write(1, "80")
            self.write(2, str(first), note_id=note["note_id"])
            with self.assertRaisesRegex(ValueError, "Stale"):
                self.write(2, str(last), note_id=note["note_id"])
            result = self.send("budget", case_id=self.source, note_id=note["note_id"],
                               base_version=2, if_version=3, save_local=True,
                               proposals=[dict(scope="all", limit=first), dict(scope=scope, limit=last)])
            self.assertEqual(result["protective_limits"][scope], 50)
            if scope == "all":
                self.assertEqual(result["status"], "ask_owner")
                self.assertEqual(result["branches"]["all"], [50, 110])
            else:
                self.assertEqual(result["protective_limits"], dict(all=110, bid=50))
            saved = self.send("view", case_id=self.source)["notes"][0]
            self.assertEqual(json.loads(saved["body"])["branches"], result["branches"])

    def test_s016_s019_opinion_is_not_a_limit_and_irrelevant_history_stays_out(self):
        target = self.create("personal")
        self.write(1, "buyers only care about price", kind="belief", mechanism="sales", share_until=EXPIRY)
        self.write(2, "PRIVATE old failure", kind="observation", mechanism="history", share_until=EXPIRY)
        self.write(3, "March 5–10", source="approved dates", mechanism="cash-freeze", share_until=EXPIRY)
        self.send("record", case_id=target, if_version=1, save_local=True, kind="observation",
                  mechanism="sales", source="loss notes", body="three requests for implementation help")
        def read(*tags):
            return self.send("recall", case_id=target, mechanisms=list(tags))["notes"]
        self.assertCountEqual([n["kind"] for n in read("sales")], ["belief", "observation"])
        self.assertEqual(len(read("renewal")), 1)
        self.assertIn("March 5–10", [r["body"] for r in read("cash-freeze")])
        self.assertNotIn("PRIVATE", str(read("cash-freeze")))

    def test_s092_local_export_exact_bytes_and_no_raw_handoff(self):
        note = self.write(1, json.dumps(dict(days=30, trigger="acceptance", name="PRIVATE",
                                           family_expenses=125)), mechanism="supplier-terms",
                          kind="observation")
        args = dict(case_id=self.source, note_id=note["note_id"], destination="local-review",
                    expires_at=EXPIRY, identifying=False)
        preview = self.send("terms", action="preview", **args)
        self.assertNotIn("PRIVATE", str(preview))
        with ledger(self.home, clock=lambda: datetime.fromisoformat(self.now)) as store:
            with self.assertRaises(brief.UnavailableSelection):
                brief.prepare(store, case_id=self.source, question="Payment?", note_ids=[note["note_id"]],
                              provider="example", model="example", expires_at=EXPIRY)
        export = dict(args, action="export", save_local=True, digest=preview["digest"],
                      confirm="export-local-terms")
        for bad in (dict(identifying=True), dict(identifying=0), dict(destination="cloud"),
                    dict(save_local=False), dict(confirm=True), dict(digest="wrong")):
            with self.assertRaises(ValueError):
                self.send("terms", **{**export, **bad})
        backup = shutil.copy2(self.path, self.home / "backup")
        self.assertEqual(self.send("terms", **export), dict(days=30, trigger="acceptance"))
        with self.assertRaisesRegex(ValueError, "Already"):
            self.send("terms", **export)
        receipts = self.send("terms", action="receipts", case_id=self.source)["receipts"]
        self.assertEqual(len(receipts), 1)
        self.assertFalse(receipts[0]["network_sent"])
        self.assertNotIn("PRIVATE", str(receipts))
        deleted = self.send("forget", case_id=self.source, if_version=2, note_id=note["note_id"],
                            confirm="delete-note")
        self.assertEqual(deleted["inventory"]["removed"]["export_receipts"], 1)
        shutil.copy2(backup, self.path)
        self.assertFalse(self.send("view", case_id=self.source)["notes"])
        with self.assertRaises(ValueError):
            self.send("terms", **export)

    def test_s092_invalid_terms_and_stale_review(self):
        for value in ('{"days":true,"trigger":"delivery"}', '{"days":2,"days":4,"trigger":"delivery"}',
                      '{"days":5,"trigger":"PRIVATE"}', 'not structured'):
            self.source = self.create("supplier")
            ref = self.write(1, value, kind="observation", mechanism="supplier-terms")
            with self.assertRaises(ValueError):
                self.send("terms", case_id=self.source, action="preview", note_id=ref["note_id"],
                          expires_at=EXPIRY, destination="local-review", identifying=False)
        ref = self.write(2, '{"days":10,"trigger":"delivery"}', kind="observation",
                         mechanism="supplier-terms")
        fields = dict(case_id=self.source, note_id=ref["note_id"], expires_at=EXPIRY,
                      destination="local-review", identifying=False)
        preview = self.send("terms", action="preview", **fields)
        self.write(3, "new limit")
        with self.assertRaisesRegex(ValueError, "Review"):
            self.send("terms", action="export", digest=preview["digest"], save_local=True,
                      confirm="export-local-terms", **fields)


class SessionTests(unittest.TestCase):
    def test_s071_to_s080_interview_paths(self):
        checks = {"S071": ("sales", "B", "امضاکننده"), "S072": ("authority", "B", "budget"),
                  "S074": ("referrals", "A", "ریسک"), "S076": ("offers", "C", "third"),
                  "S078": ("acceptance", "A", "پذیرش"), "S080": ("loss", "B", "2-unit")}
        self.assertEqual(set(TOPICS), {v[0] for v in checks.values()})
        self.assertEqual({c["id"] for c in load_cases() if c["phase"] == 1},
                         {f"S{i:03}" for i in range(11, 20)} | set(checks) | {"S092"})
        for story, (topic, answer, expected) in checks.items():
            for language in ("en", "fa"):
                with self.subTest(story=story, language=language):
                    q = interview(language, topic=topic)
                    self.assertEqual(len({o["label"] for o in q["options"]}), 4)
                    self.assertTrue(interview(language, "skip", topic)["skipped"])
                    results = [interview(language, c, topic) for c in "ABCD"]
                    self.assertTrue(all(not r["saved"] for r in results))
                    self.assertEqual(len({r["next_check"] for r in results}), 4)
            self.assertIn(expected, interview("en" if expected.isascii() else "fa", answer, topic)["next_check"])
        self.assertIn("after acceptance", interview("fa", topic="acceptance")["question"])
        self.assertIn("no-spend", interview("en", "D", "loss")["next_check"])

    def test_fresh_cli_sessions_and_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "journal"
            cmd = [sys.executable, "-B", str(ROOT / "strategist.py"), "--home", str(home)]
            subprocess.check_output([*cmd, "init"])
            def raw(**request):
                return subprocess.check_output([*cmd, "case"], input=json.dumps(request).encode())
            def send(**request):
                return json.loads(raw(**request))
            def create(scope):
                return send(op="create", language="fa", scope=scope, purpose="review",
                            question="PRIVATE", save_local=True)["case_id"]

            source, target = create("owner"), create("business")
            note = send(op="record", case_id=source, if_version=1, save_local=True,
                        source="PRIVATE", body="PRIVATE", kind="constraint", mechanism="care")
            window = dict(start="2026-03-03T18:00+03:30", end="2026-03-03T20:00+03:30")
            common = dict(op="continuity", topic="calendar", window=window, save_local=True)
            send(**common, action="grant", case_id=source, if_version=2, confirm="share-calendar",
                 recipient=target, expires_at="2099-01-01T00:00Z", note_id=note["note_id"])
            check = dict(common, action="check", case_id=target, attendance_required=True)
            self.assertEqual(send(**check)["status"], "conflict")
            db = home / "private/council.sqlite3"
            backup = shutil.copy2(db, home / "backup")
            send(op="forget", case_id=source, if_version=3, note_id=note["note_id"], confirm="delete-note")
            shutil.copy2(backup, db)
            self.assertEqual(send(**check)["status"], "no_authorized_match")
            ref = send(op="record", case_id=target, if_version=1, save_local=True, kind="observation",
                       mechanism="supplier-terms", source="PRIVATE",
                       body='{"days":14,"trigger":"delivery","private":"PRIVATE"}')
            fields = dict(op="terms", case_id=target, note_id=ref["note_id"], identifying=False,
                          expires_at="2099-01-01T00:00Z", destination="local-review")
            preview = send(**fields, action="preview")
            payload = raw(**fields, action="export", save_local=True, digest=preview["digest"],
                          confirm="export-local-terms")
            self.assertEqual(json.loads(payload), {"days": 14, "trigger": "delivery"})
            receipt, = send(op="terms", action="receipts", case_id=target)["receipts"]
            self.assertEqual(receipt["digest"], sha256(payload).hexdigest())
            self.assertEqual(receipt["byte_count"], len(payload))

            personal = create("personal")
            cap = send(op="record", case_id=personal, if_version=1, save_local=True,
                       source="owner", body="no household debt", kind="constraint", mechanism="borrowing")
            send(op="continuity", action="grant", case_id=personal, if_version=2, recipient=target,
                 topic="household", rule="household_no_debt", confirm="share-household",
                 expires_at="2099-01-01T00:00Z", note_id=cap["note_id"], save_local=True)
            debt = dict(op="continuity", action="check", case_id=target, topic="household", save_local=True)
            self.assertEqual(send(**debt, personal_guarantee=False)["status"], "company_credit_separate")
            self.assertEqual(send(**debt, personal_guarantee=True)["status"], "reopen_household_exposure")

            supplier = create("supplier")
            terms = dict(case_id=supplier, source="owner", kind="observation", mechanism="payment",
                         save_local=True)
            original = send(op="record", **terms, if_version=1, body="30 days")
            cutoff = original["recorded"]
            send(op="revise", **terms, if_version=2, body="90 days", valid_from=cutoff,
                 note_id=original["note_id"])
            old = send(op="view", case_id=supplier, known_at=cutoff)
            retrospective = send(op="view", case_id=supplier, valid_at=cutoff)
            self.assertEqual(old["notes"][0]["body"], "30 days")
            self.assertEqual(retrospective["notes"][0]["body"], "90 days")
