"""Synthetic custody checks. No devices, providers or real reviewer identities."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from examples.improvement import compare, fixtures, propose, offer
from review import test_registry
from council.registry import trial
from review.sandbox import requires_seccomp

END = test_registry.END


class Isolation(unittest.TestCase):
    def setUp(self):
        r = test_registry.Registry()
        r.setUp()
        self.addCleanup(r.doCleanups)
        self.r = r
        self.send = r.send

    @requires_seccomp

    def test_denied_file_and_socket(self):
        with tempfile.TemporaryDirectory() as root:
            canary = Path(root) / "key"
            canary.write_text("synthetic")
            driver = """
import sys, socket
from council.registry import participant
if hasattr(participant, 'restrict'):
    participant.restrict()
for attempt in (lambda: open(sys.argv[1]), lambda: open(sys.argv[1], 'a'), socket.socket):
    try:
        attempt()
    except PermissionError:
        continue
    raise SystemExit(9)
"""
            result = subprocess.run([sys.executable, "-B", "-c", driver, str(canary)])
            self.assertEqual(result.returncode, 0)

    @requires_seccomp

    def test_no_bad_fallback_after_rollback(self):
        report = compare(self.send, END)
        self.send(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
        self.send(action="rollback")
        self.send(action="open", session="later")
        result = self.send(action="decide", session="later", packet=fixtures()[0]["packet"])
        self.assertIsNone(result["eligible"])
        self.assertEqual(result["state"], "hold")

    @requires_seccomp

    def test_ballots_and_release_are_distinct(self):
        packet = offer("en", 5, 10)
        self.send(action="diagnose", expires=END, confirm="synthetic-only", packet=packet,
                  expected=False, severity="critical", cause="procedure", alternative="input",
                  incumbent="participation")
        candidate = self.send(action="propose_change", patch="strict", permissions=[])["candidate"]
        data = fixtures()
        data[1]["expected"] = False  # Indifference is not a firm acceptance in the strict contract.
        registration = self.send(action="freeze", fixtures=data, candidate=candidate,
                                 reviewers=["alice", "bob", "judge"])
        tokens = registration["capabilities"]
        result = self.send(action="evaluate", fixtures=data, registration=registration["registration"])
        self.assertEqual(result["state"], "grading")
        seen = set()
        for reviewer in ("alice", "bob"):
            auth = dict(reviewer=reviewer, capability=tokens[reviewer])
            with self.assertRaises(ValueError):
                self.send(action="ballot", reviewer=reviewer, capability=tokens["release"])
            packets = self.send(action="ballot", **auth)["packets"]
            marks = {p["token"]: [2,2,2,2,False] for p in packets}
            self.assertFalse(seen.intersection(marks))
            seen.update(marks)
            result = self.send(action="grade", scores=marks, **auth)
        approval = dict(action="approve", receipt=result["receipt"], confirm="synthetic-canary")
        with self.assertRaises(ValueError):
            self.send(**approval, capability=tokens["alice"])
        self.send(**approval, capability=tokens["release"])
        self.send(action="open", session="new")
        response = self.send(action="decide", session="new", packet=data[1]["packet"])
        self.assertTrue(response["partner_indifferent"])
        self.assertFalse(response["eligible"])
        self.assertEqual(response["arm"], "strict")
        old = dict(quote="پرداخت مشروط", response="hold")
        bad = dict(quote="پرداخت", response="hold")
        audit = self.send(action="audit_terms", language="fa", contrary=old["quote"],
                          outputs=[old, old, bad, bad])
        self.assertEqual(audit["state"], "rolled-back")
        self.assertTrue(self.send(action="open", session="new")["suspended"])

    @requires_seccomp

    def test_changed_profile_stops_assignment(self):
        import strategist
        home = self.r.home
        (home / "config.yaml").write_text("synthetic")
        report = compare(self.send, END)
        (home / "config.yaml").write_text("modified")
        with self.assertRaises(ValueError):
            self.send(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")

    @requires_seccomp

    def test_receipt_alone_never_approves(self):
        report = compare(self.send, END)
        with self.assertRaises(ValueError):
            self.send(action="approve", receipt=report["receipt"], confirm="synthetic-canary")

    def test_warning_date_boundary(self):
        from examples.improvement import warnings
        data = warnings()
        reg = self.send(action="register_warnings", observations=data, confirm="synthetic-only", expires=END)
        result = self.send(action="score", observations=data, registration=reg["registration"])
        self.assertEqual(len(result["unique_rescues"]["second"]), 1)
        self.assertEqual(result["boundary"]["changed"], 1)
        self.assertGreater(result["boundary"]["elapsed_ns"], 0)
