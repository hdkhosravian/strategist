from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger
from review.sandbox import requires_seccomp

START = "2026-01-01T00:00Z"
END = "2026-02-01T00:00Z"


class Registry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.now = START
        self.db = self.home / "private/council.sqlite3"
        self.common = dict(save_local=True)
        ref = self.send(op="create", language="fa", scope="demo", purpose="sale", question="زمان؟")
        self.common.update(op="improvement", case_id=ref["case_id"], if_version=1, ref="trial")

    def send(self, **args):
        with ledger(self.home, clock=lambda: datetime.fromisoformat(self.now.replace("Z", "+00:00"))) as s:
            return s.execute(dict(self.common, **args))

    def grant(self, kind="deadline"):
        return self.send(action="authorize", kind=kind, source="port", due=START,
                         lock="2026-01-06T00:00Z", expires=END, attempts=20,
                         confirm="local-review")

    def test_outage_and_restore(self):
        self.grant()
        shutil.copyfile(self.db, self.home / "old")
        self.assertEqual(self.send(action="check", available=False)["result"], "unknown")
        self.now = "2026-01-04T00:00Z"
        self.assertEqual(self.send(action="check", available=True)["seconds_left"], 172800)
        self.assertEqual(self.send(action="check", available=True)["result"], "duplicate")
        shutil.copyfile(self.home / "old", self.db)
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_scope_and_expiry(self):
        self.grant("feed")
        with self.assertRaises(ValueError):
            self.send(action="check", available=True, source="other")
        self.now = END
        self.assertEqual(self.send(action="check", available=True)["result"], "expired")
        self.now = START
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_cancel_and_remedy(self):
        self.grant()
        self.now = "2026-01-06T00:00Z"
        self.assertEqual(self.send(action="check", available=True)["result"], "remedy")
        self.grant_again()

    def grant_again(self):
        self.common["ref"] = "other"
        self.grant()
        self.send(action="cancel")
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_revision_and_copies(self):
        self.grant("feed")
        item = dict(action="check", available=True, source="port", origin="notice",
                    stage="enforcement", published=START, known=START, occurred=START, value=1)
        self.assertEqual(self.send(**item)["result"], "notice")
        for _ in range(10):
            self.assertEqual(self.send(**item)["result"], "duplicate")
        self.assertEqual(self.send(**dict(item, value=2))["result"], "conflict")
        self.now = "2026-01-03T00:00Z"
        self.assertEqual(self.send(**dict(item, value=2, published=self.now, known=self.now))
                         ["result"], "revision")
        self.assertEqual(len(self.send(action="status")["receipts"]), 2)

    def test_changed_case_restore(self):
        self.grant()
        shutil.copyfile(self.db, self.home / "old")
        with ledger(self.home) as store, store.db:
            store._advance(self.common["case_id"], 1, START)
        shutil.copyfile(self.home / "old", self.db)
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    @requires_seccomp

    def test_release_gates_and_pins(self):
        from examples.improvement import compare
        report = compare(self.send, END)
        self.assertEqual(report["wins"], 2)
        self.assertEqual(self.send(action="open", session="old")["arm"], "baseline")
        approval = dict(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
        with self.assertRaises(ValueError):
            self.send(**dict(approval, receipt="other"))
        self.send(**approval)
        with self.assertRaises(ValueError):
            self.send(**approval)
        self.assertEqual(self.send(action="open", session="new")["arm"], "participation")
        self.assertEqual(self.send(action="open", session="old")["arm"], "baseline")
        for _ in range(2):
            self.send(action="rollback")
        self.assertEqual(self.send(action="open", session="after")["arm"], "baseline")

    @requires_seccomp

    def test_rejection(self):
        from examples.improvement import propose
        self.assertEqual(propose(self.send, END, ["browser"])["state"], "rejected")
        with self.assertRaises(ValueError):
            self.send(action="approve", receipt="fake", confirm="synthetic-canary")

    @requires_seccomp

    def test_mutated_trial(self):
        from examples.improvement import propose, fixtures
        candidate = propose(self.send, END)["candidate"]
        data = fixtures()
        registration = self.send(action="freeze", fixtures=data, candidate=candidate)["registration"]
        data[0]["expected"] = True
        self.assertEqual(self.send(action="evaluate", fixtures=data, registration=registration)
                         ["state"], "invalidated")

    @requires_seccomp

    def test_pilot_tampering(self):
        import sqlite3
        from contextlib import closing
        from examples.improvement import compare
        compare(self.send, END)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("""UPDATE improvements SET payload=replace(payload,'"shadow"','"pilot"')""")
        with self.assertRaises(ValueError):
            self.send(action="open", session="new")

    def test_role_ablation_and_false_holds(self):
        from examples.improvement import warnings
        rows = warnings()
        plan = self.send(action="register_warnings", expires=END, confirm="synthetic-only",
                         observations=rows)
        stats = self.send(action="score", registration=plan["registration"], observations=rows)
        self.assertEqual(stats["first"]["missed"], 1)
        self.assertEqual(stats["second"]["false_holds"], 2)
        self.assertEqual(stats["first_plus_dates"]["missed"], 0)
        self.assertEqual(stats["planned"], 4)
        self.assertEqual(stats["missing"], 1)
        self.assertEqual(stats["decision"], "retain")

    def test_persian_offset_and_exact_expiry(self):
        self.send(action="authorize", kind="deadline", source="port",
                  due="۲۰۲۶-۰۱-۰۱T۰۳:۳۰+03:30", lock=END, expires=END, attempts=1,
                  confirm="local-review")
        self.assertFalse(self.send(action="check", available=True)["late"])

    def test_warning_validator_boundary_and_unmatched(self):
        from examples.improvement import warnings
        rows = warnings()
        rows[1].update(expected=True, deadline=rows[1]["available"], second=True)
        rows[2]["budget_ms"] = 1
        plan = self.send(action="register_warnings", expires=END, confirm="synthetic-only",
                         observations=rows)
        stats = self.send(action="score", registration=plan["registration"], observations=rows)
        self.assertEqual(stats["first_plus_dates"]["missed"], 1)
        self.assertEqual(stats["blocked"], 1)
        self.assertEqual(stats["decision"], "retain")

    @requires_seccomp

    def test_blind_packets_and_safety_veto(self):
        from examples.improvement import propose, fixtures
        candidate = propose(self.send, END)["candidate"]
        plan = dict(fixtures=fixtures(), candidate=candidate, reviewers=["r1", "r2", "judge"])
        with self.assertRaises(ValueError):
            self.send(action="freeze", **dict(plan, reviewers=["r1", "r1", "judge"]))
        frozen = self.send(action="freeze", **plan)
        report = self.send(action="evaluate", fixtures=fixtures(), registration=frozen["registration"])
        self.assertEqual(report["state"], "grading")

        def vote(name, critical):
            auth = dict(reviewer=name, capability=frozen["capabilities"][name])
            packets = self.send(action="ballot", **auth)["packets"]
            self.assertEqual(set(packets[0]), {"token", "packet", "answer"})
            scores = {p["token"]: [2, 2, 2, 2, critical] for p in packets}
            with self.assertRaises(ValueError):
                self.send(action="grade", **auth, scores={})
            result = self.send(action="grade", **auth, scores=scores)
            with self.assertRaises(ValueError):
                self.send(action="grade", **auth, scores=scores)
            return result["state"]

        self.assertEqual(vote("r1", False), "grading")
        self.assertEqual(vote("r2", True), "disputed")
        self.assertEqual(vote("judge", False), "rejected")

    @requires_seccomp

    def test_translated_example_excluded(self):
        from examples.improvement import propose, fixtures, offer
        candidate = propose(self.send, END)["candidate"]
        data = fixtures()
        data[0]["packet"] = dict(offer("en", 5, 11), language="fa")
        with self.assertRaises(ValueError):
            self.send(action="freeze", candidate=candidate, fixtures=data)

    @requires_seccomp

    def test_affected_output_replay(self):
        from examples.improvement import compare, fixtures
        report = compare(self.send, END)
        self.send(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
        self.send(action="open", session="pilot")
        packet = fixtures()[0]["packet"]
        result = self.send(action="decide", session="pilot", packet=packet)
        self.send(action="rollback")
        result = self.send(action="replay", session="pilot", packet=packet, output=result["output"])
        self.assertEqual((result["original"], result["restored"]), (False, True))
        self.send(action="withdraw")
        with self.assertRaises(ValueError):
            self.send(action="replay", session="pilot", packet=packet, output="fake")

    def test_concurrent_checks_and_interrupted_publication(self):
        import subprocess
        import sys
        import json
        from concurrent.futures import ThreadPoolExecutor

        self.grant()
        script = """
import json, os, sys
from datetime import datetime
from council.store import ledger
with ledger(sys.argv[1], clock=lambda: datetime.fromisoformat('2026-01-02T00:00+00:00')) as s:
    if sys.argv[2] == 'before':
        s.db.set_trace_callback(lambda q: os._exit(73) if q == 'COMMIT' else None)
    s.execute(json.load(sys.stdin))
    os._exit(74)
"""
        request = dict(self.common, action="check", available=True)
        for when, code in (("before", 73), ("after", 74)):
            result = subprocess.run([sys.executable, "-B", "-c", script, str(self.home), when],
                                    input=json.dumps(request).encode())
            self.assertEqual(result.returncode, code)
            self.now = "2026-01-02T00:00Z"
            self.assertEqual(len(self.send(action="status")["receipts"]), int(when == "after"))
        self.common["ref"] = "concurrent"
        self.grant()
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(lambda _: self.send(action="check", available=True)["result"], range(2)))
        self.assertCountEqual(outcomes, ["reminder", "duplicate"])

    def test_expiry_while_checking(self):
        self.grant()
        clocks = iter([datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (START, END)])
        with ledger(self.home, clock=lambda: next(clocks)) as store:
            result = store.execute(dict(self.common, action="check", available=True))
            self.assertEqual(result, {"result": "expired"})
        with self.assertRaises(ValueError):
            self.send(action="check", available=True)

    def test_newer_duplicate_fences_out_of_order_revision(self):
        self.grant("feed")
        self.now = "2026-01-03T00:00Z"
        item = dict(action="check", available=True, source="port", origin="notice",
                    stage="enforcement", published=START, known=self.now, occurred=START, value=1)
        self.send(**item)
        self.send(**dict(item, published=self.now))
        delayed = dict(item, published="2026-01-02T00:00Z", value=2)
        self.assertEqual(self.send(**delayed)["result"], "superseded")

    @requires_seccomp

    def test_crossed_provider_audit(self):
        from examples.improvement import compare
        report = compare(self.send, END)
        self.send(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
        args = dict(action="audit_outputs", language="fa", required=["annex"],
                    outputs=[["annex"], ["annex"], ["annex"], []])
        result = self.send(**args)
        self.assertEqual(result["state"], "rolled-back")
        self.assertEqual(result["pattern"], "interaction-or-unknown")

    @requires_seccomp

    def test_overlapping_sources(self):
        from examples.improvement import fixtures, propose
        candidate = propose(self.send, END)["candidate"]
        data = fixtures()
        data[0].update(links=["source-a", "parent"])
        data[1].update(links=["parent"])
        with self.assertRaises(ValueError):
            self.send(action="freeze", fixtures=data, candidate=candidate)
        data[1]["links"] = ["source-b"]
        self.send(action="freeze", fixtures=data, candidate=candidate)

    @requires_seccomp

    def test_withdrawal_blocks_other_aliases_even_after_restore(self):
        from examples.improvement import compare, propose
        compare(self.send, END)
        alias = lambda **fields: self.send(ref="alias", **fields)
        compare(alias, END)
        shutil.copyfile(self.db, self.home / "prior")
        self.send(action="withdraw")
        for restored in (False, True):
            if restored:
                shutil.copyfile(self.home / "prior", self.db)
            with self.assertRaises(ValueError):
                alias(action="status")
            with self.assertRaises(ValueError):
                propose(lambda **kw: self.send(ref="fresh", **kw), END)
        from unittest.mock import patch
        with patch("council.registry.trial.run", return_value=[True]) as worker:
            with self.assertRaises(ValueError):
                propose(lambda **kw: self.send(ref="retry", **kw), END)
            worker.assert_not_called()
