import unittest
from pathlib import Path
import shutil
import tempfile
from datetime import datetime, timezone

from council.store import ledger
from council.simulation.customers import study, weighted
from review.test_scenario import plan
from review.test_finance import at


def audience(n=7):
    return dict(
        members=["subject" + str(i) for i in range(n)],
        consent="aggregate-only",
        expires_at=at(10),
        eligible=20,
        nonbuyers=4,
        generated=500,
        renewed=n,
        budget=80,
        approval_limit=65,
        price=55,
        switching=[0, 20],
        veto=False,
        access=True,
        approval_days=3,
        unit="rial",
        basis="renewals",
    )


def sample():
    return dict(
        target="churn",
        population="clients",
        origin="synthetic",
        cutoff=at(4),
        through=at(15),
        strata={"a": 60, "b": 40},
        groups=[
            dict(
                stratum=k,
                split=s,
                known=at(day),
                at=at(day),
                family=k + s,
                population="clients",
                sampled=10,
                events=events,
                weight=w,
                selection="random",
            )
            for k, w, events in (("a", 6, 2), ("b", 4, 5))
            for s, day in (("past", 2), ("future", 8))
        ],
    )


class Customers(unittest.TestCase):
    def test_s073_s077_s079(self):
        result = study(audience())
        self.assertEqual((result["interviews"], result["synthetic_choices"]), (7, 500))
        self.assertIsNone(result["national_rate"])
        self.assertEqual(result["churn_bounds"], ["0", "0.65"])
        self.assertEqual([x["switches"] for x in result["sensitivity"]], [500, 0])
        self.assertEqual([p["changed"] for p in result["pairs"]], [False] * 4 + [True])
        self.assertTrue(
            all(x["switches"] == 0 for x in study(dict(audience(), veto=True))["sensitivity"])
        )
        self.assertEqual(study(audience(3))["state"], "withheld")
        with self.assertRaises(ValueError):
            study(dict(audience(), quote="PRIVATE"))

    def test_weighted_purchase_and_cancellations(self):
        for target in ("purchase", "churn"):
            args = dict(sample(), target=target)
            result = weighted(args)
            self.assertEqual(result["future_rate"], "0.32")
            self.assertEqual(result["n_future"], 20)
            self.assertEqual(result["origin"], "synthetic")
            result = weighted(dict(args, groups=args["groups"][:-1]))
            self.assertIsNone(result["future_rate"])
            self.assertTrue(result["missing"])
        for change in (
            dict(weight=0),
            dict(weight=5),
            dict(population="else"),
            dict(family="afuture"),
            dict(known=at(5)),
            dict(selection="renewed"),
        ):
            args = sample()
            args["groups"][0].update(change)
            with self.assertRaises(ValueError):
                weighted(args)

    def test_s075_private_withdrawal_and_protected_restore(self):
        with tempfile.TemporaryDirectory() as home:

            def call(**args):
                with ledger(home, clock=lambda: datetime(2026, 1, 1, tzinfo=timezone.utc)) as s:
                    return s.execute(args)

            case = call(
                op="create",
                question="Buy?",
                scope="s",
                purpose="switch",
                language="en",
                save_local=True,
            )
            data = audience()
            args = dict(case_id=case["case_id"])
            for i, alias in enumerate(data["members"]):
                call(
                    **args,
                    op="lineage",
                    action="register",
                    source_id=alias,
                    if_version=i + 1,
                    save_local=True,
                    parents=[],
                    origin="aggregate",
                )
            p = plan()
            p["customers"] = data

            def prepare(version):
                return call(
                    **args,
                    op="scenario",
                    action="prepare",
                    if_version=version,
                    plan=p,
                    save_local=True,
                    expires_at=at(4),
                    confirm="explore-local",
                )["scenario_id"]

            ref = prepare(8)
            run = dict(args, op="scenario", plan=p, if_version=8, scenario_id=ref)
            report = call(**run, action="run", if_turn=0)
            self.assertNotIn("subject", str(report))
            self.assertEqual(report["customers"]["interviews"], 7)
            path = Path(home) / "private/council.sqlite3"
            backup = shutil.copyfile(path, Path(home) / "backup")
            call(
                **args,
                op="lineage",
                action="withdraw",
                source_id="subject0",
                if_version=8,
                save_local=True,
                confirm="withdraw-source",
            )
            for restored in (False, True):
                if restored:
                    shutil.copyfile(backup, path)
                with self.assertRaises(ValueError):
                    call(**run, action="replay")
                with self.assertRaises(ValueError):
                    prepare(9)
                self.assertEqual(call(**args, op="recall")["notes"], [])
            data["members"].pop(0)
            data["renewed"] = 6
            ref = prepare(9)
            fresh = call(**dict(run, if_version=9, scenario_id=ref), action="run", if_turn=0)
            self.assertEqual(fresh["customers"]["interviews"], 6)

    def test_limit_sensitivity_before_expanding_segments(self):
        for changes in (
            dict(switching=list(range(129))),
            dict(types=[dict(size=5, budget=1)] * 100),
        ):
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                study(dict(audience(), **changes))
        with self.assertRaises(ValueError):
            weighted(
                dict(sample(), strata={**sample()["strata"], **{str(i): 50 for i in range(65)}})
            )
