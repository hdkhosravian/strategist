from datetime import datetime, timedelta, timezone
import tempfile
import unittest
from unittest.mock import patch

from council import wave
from council.store import ledger


def source(kind, ref, **args):
    return dict(kind=kind, id=ref, family=ref, **args)


class Panels(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.ref = self.call(op="create", language="fa", scope="demo", purpose="sale",
                             question="PRIVATE", save_local=True)["case_id"]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def panel(self, kind, records, **constraints):
        return self.call(op="panel", panel=kind, records=records, case_id=self.ref,
                         constraints=constraints or {"unit": "rial"}, if_version=1, save_local=True)

    def payment(self, buyer="A"):
        return [source("summary", "memo", buyer="A", days=60),
                dict(source("summary", "copy", buyer="A", days=60), family="memo"),
                source("amendment", "signed", buyer=buyer, days=90)]

    def test_s032_seal_and_targeted_reconstruction(self):
        packets = []
        original = wave._exchange
        def observe(child, request):
            packets.append(request["payload"])
            return original(child, request)
        with patch.object(wave, "_exchange", side_effect=observe):
            result = self.panel("payment", self.payment(), buyer="A", runway=80)
        for packet in packets[:3]:
            self.assertEqual(set(packet), {"op", "panel", "source", "stage", "constraints"})
            self.assertNotIn("PRIVATE", str(packet))
        audit = result["audit"]
        self.assertEqual(len({m["receipt"]["pid"] for m in audit[:3]}), 3)
        self.assertEqual(audit[3]["claim"]["target"], audit[0]["id"])
        self.assertEqual(audit[4]["claim"]["target"], audit[3]["id"])
        self.assertTrue(audit[4]["claim"]["reconstruction"])
        self.assertEqual(result["decision"]["gap_days"], 10)
        self.assertEqual(result["families"], ["memo", "signed"])
        with patch.object(wave, "_start", side_effect=AssertionError):
            self.assertEqual(result, self.panel("payment", self.payment(), buyer="A", runway=80))
        other = self.panel("payment", self.payment("B"), buyer="A", runway=80)
        self.assertEqual(other["decision"]["days"], 60)
        self.assertEqual(other["decision"]["excluded"], ["signed"])

    def test_s033_reconcile_period_without_prestige(self):
        records = [source("estimate", "A", period="mar", profit=40),
                   source("receipts", "B", period="mar", gross=40, returns=16)]
        for order in (records, records[::-1]):
            self.assertEqual(self.panel("ledger", order)["decision"]["profit"], 24)
        with self.assertRaises(ValueError):
            self.panel("ledger", [dict(records[0], senior=True), records[1]])
        records[1]["period"] = "apr"
        self.assertEqual(self.panel("ledger", records)["decision"]["state"], "unresolved")

    def test_s035_exercised_notice(self):
        term = source("term", "signed", months=12, break_at=6)
        for filed, paths in ((False, [6, 12]), (True, [6])):
            result = self.panel("service", [term, source("notice", "notice", exercised=filed)],
                                unit="months")
            self.assertEqual(result["decision"]["paths"], paths)

    def test_s036_rental_depends_on_service_and_ownership(self):
        for owned, service, choice in ((False, True, "rental"), (True, True, "purchase"),
                                       (False, False, "purchase")):
            result = self.panel("equipment", [source("purchase", "buy", cost=110, service=True),
                                source("rental", "rent", cost=80, service=service),
                                source("certification", "cert", ownership=owned)])
            self.assertEqual(result["decision"]["cheapest"], [choice])

    def test_s039_distinct_triggers_survive_agreement(self):
        for hedge, triggers in ((0, ["fx", "approval"]), (30, ["approval"])):
            result = self.panel("risk", [source("fx", "bank", exposure=30, hedge=hedge),
                                         source("approval", "client", pending=True)])
            self.assertEqual(result["decision"]["triggers"], triggers)
            self.assertEqual(result["decision"]["without"]["fx"], ["approval"])
            self.assertEqual(len(result["audit"]), 6)

    def test_s041_missing_route_keeps_panel_incomplete(self):
        records = [source("channel", name, units=i, margin=4, fixed=10)
                   for i, name in enumerate(("resale", "direct", "distributor"), 1)]
        original = wave._start
        result = self.panel("markets", records)
        self.assertEqual(result["decision"]["contributions"], dict(resale=-6, direct=-2, distributor=2))
        records[0]["units"] = 20
        def start(folder):
            if not getattr(start, "called", False):
                start.called = True
                raise OSError()
            return original(folder)
        with patch.object(wave, "_start", side_effect=start):
            failed = self.panel("markets", records)
        self.assertEqual(failed["state"], "incomplete")
        self.assertNotIn("decision", failed)
        self.assertEqual([j["state"] for j in failed["jobs"]], ["failed", "completed", "completed"])

    def test_failed_or_expired_work_cannot_support_a_decision(self):
        self.panel("payment", self.payment(), buyer="A", runway=80)
        self.now += timedelta(minutes=20)
        stale = self.panel("payment", self.payment(), buyer="A", runway=80)
        self.assertNotIn("decision", stale)

    def test_s038_replay_rechecks_current_weekly_constraint(self):
        params = dict(op="weekly", case_id=self.ref, if_version=1)
        self.call(**params, action="open", save_local=True, authority="signed", limit_minutes=720,
                  confirm="set-weekly-limit", minutes={"2026-12-07": 720})
        initial = self.panel("payment", self.payment(), buyer="A", runway=80)
        self.assertEqual(initial["blockers"], ["payment"])
        self.call(**params, action="propose", if_revision=1, minutes={"2026-12-07": 840})
        checked = self.panel("payment", self.payment(), buyer="A", runway=80)
        self.assertEqual(checked["blockers"], ["weekly", "payment"])
        self.assertEqual(checked["schedule"]["revision"], 2)

    def test_agreement_does_not_invent_objections(self):
        records = self.payment()
        records[2]["days"] = 60
        checked = self.panel("payment", records, buyer="A", runway=80)
        self.assertEqual([m["stage"] for m in checked["audit"]], ["first"] * 3)
