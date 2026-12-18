"""Audit decision and evaluation semantics independently of the archived illustration."""
import unittest
from datetime import timedelta
from council import roles
from council.analysis import information
from council.operations import calendar
from council.simulation import engine
from review import test_scenario, test_outcomes, test_jobs, test_simulation_trial as trials
from review.test_finance import at, run
from review.test_market import path, option, market
from review.test_evidence import source, check


class Validity(unittest.TestCase):
    def fresh(self, cls):
        r = cls()
        r.setUp()
        self.addCleanup(r.doCleanups)
        return r

    def test_calendar_and_travel(self):
        slots = [dict(start=at(i), end=at(i+1)) for i in (1, 2)]
        request = dict(op="calendar", protected=[], required=slots)
        self.assertTrue(calendar(request)["plan_clear"])
        self.assertFalse(calendar(dict(request, travel_minutes=5))["plan_clear"])
        result = calendar(dict(request, required=slots * 2))
        self.assertTrue(result["clear"])
        self.assertFalse(result["plan_clear"])

    def test_tracking_aliases_but_distinct_reports(self):
        url = "https://example.org/report?edition=2&utm_source="
        a = source(document=url+"x")
        b = source("b", family="other", document=url+"y")
        with self.assertRaises(ValueError):
            check(a, b)
        self.assertEqual(len(check(a, dict(b, document=url.replace("2", "3")) )["families"]), 2)

    def test_summary_survives_receipt(self):
        r = self.fresh(test_jobs.Jobs)
        for i, changes in enumerate((dict(loss_limit=1), dict(prior=1), dict(weak_payoff=-80),
                                     dict(test_cost=100), dict(positive_if_strong=0))):
            payload = dict(test_jobs.bid(), **changes)
            direct = information(payload)
            job = r.enqueue(payload=payload, task=str(i))
            auth = dict(job_id=job, worker="a", lease=r.claim(job)["lease"], payload=payload)
            r.job("dispatch", **auth)
            r.job("deliver", **auth)
            result = r.job("reconcile", job_id=job)["result"]
            self.assertEqual(result, roles.calculate("decision", payload))
            self.assertEqual(result["immediate"], direct["now"]["action"])
            self.assertEqual(result["blocked"], direct.get("blocked"))
            self.assertNotIn("payoff", str(result))

    def test_unserved_orders_and_platform(self):
        r = self.fresh(test_scenario.Scenario)
        r.plan.update(objective="retention", options=dict(hold=option(orders=[10]*4),
                      cut=option(capacity=0, orders=[99]*4, wait=False)))
        r.plan["worlds"]["control"]["platform"] = dict(sellers=0, orders=100, capacity=10, fixed=False)
        r.prepare()
        result = r.send("run", if_turn=0)
        self.assertFalse(result["comparison"]["choices"])
        row = result["paths"]["control"]["cut"]
        self.assertIsNone(row["retained"])
        self.assertFalse(row["platform_in_payoff"])
        self.assertEqual(sum(t["lost"]["p0"] for t in row["turns"]), 396)

    def test_return_against_named_sale(self):
        lot = dict(party="p0", sale_turn=1, units=5, refund=10, recovery=2)
        world = market(stock=5, actors={}, events=[dict(turn=2, reversals=[lot])])
        row = path(world, option(orders=[5, 5]), 2)
        self.assertEqual(row["contribution"], 10 * 8 - 5 * (10 + 2))
        self.assertEqual(row["turns"][1]["returns"], 5)
        with self.assertRaises(ValueError):
            path(dict(world, events=[dict(turn=2, reversals=[lot, lot])]), option(orders=[5, 5]), 2)

    def test_shared_facilities_and_outages(self):
        reserve = dict(kind="reserve", amount=80, at=at(2), committed=True, independent=True,
                       included=False)
        pay = dict(id="pay", kind="payment", amount=200, at=at(3))
        with self.assertRaises(ValueError):
            run(flows=[dict(reserve,id="one"),dict(reserve,id="two"),pay])
        line = dict(reserve, facility="line", collateral="bond", facility_cap=80, collateral_cap=80)
        flows = [dict(line, id="a"), dict(line, id="b"), pay]
        self.assertEqual(run(flows=flows)["shortfall"], 80)
        flows[1].update(facility="other", collateral="asset")
        self.assertEqual(run(flows=flows)["shortfall"], 0)
        shock = dict(at=at(2), until=at(8), dependency="line", correlated=["asset"],
                     delay_hours=24, surcharge=1, channel="buyer")
        self.assertEqual(run(flows=flows, shock=shock)["shortfall"], 160)

    def test_signal_root_alias(self):
        p = test_scenario.plan()
        p["signals"] = [dict(source_id="one", origin=name, entity="p0", verified=True, event=at(1),
                        known=at(1), visibility="private", slots=["p0"], kind="delivery", locator="x")
                        for name in ("original", "translated")]
        with self.assertRaises(ValueError):
            engine.signals(p, engine.validate(p), dict(one=dict(recorded="2026-01-01T00:00:00.000000+00:00", body="10", version=3)))

    def test_correction_denominator_and_withdrawal(self):
        r = self.fresh(test_outcomes.Outcomes)
        r.freeze()
        r.now += timedelta(days=1)
        r.act()
        r.resolve()
        r.forecast("censor", event="buyer", if_revision=2, reason="unavailable", correction="recheck")
        report = r.forecast("report")
        self.assertEqual((report["initial_eligible"], report["eligible"], report["disputed"]), (1,0,1))
        self.assertEqual(report["transitions"][0]["reason"], "recheck")
        r.forecast("withdraw", event="buyer", if_revision=3, reason="retire")
        self.assertIsNone(r.forecast("status", event="buyer")["occurred"])

    def test_rating_and_family_counts(self):
        from review.benchmark import grade
        from review.transfer_trial import evaluate
        with self.assertRaises(ValueError):
            grade(dict(status="completed", critical=False, critical_failure=True, record="demo",
                       evidence=2, mechanism=2, revision=2, usefulness=2))
        stats = evaluate([dict(family="x", language="en", relevant=[])], [])
        self.assertEqual((stats["independent_families"], stats["declared_families"]), (0, 1))

    def test_purge_vs_exposure(self):
        p = trials.fixture()
        doc = p["launches"][2]["documents"][0]
        doc.update(known=trials.day(1), published=trials.day(70))
        with self.assertRaises(ValueError):
            trials.freeze(p)
        doc.update(known=trials.day(150))
        pin = trials.freeze(p)
        self.assertEqual(pin["purged"], {"2": ["q"]})
        report = trials.score(p, pin["digest"], trials.results(), trials.day(200), exposed=["3"])
        self.assertEqual((report["matched"], report["planned"], report["invalidated_launches"]), (1,4,1))
        self.assertEqual(report["arms"]["simple"]["assessed"], 2)
