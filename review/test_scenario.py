from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import tempfile
import unittest

from council.store import ledger
from review.test_market import option, market, actor
from review.test_finance import at, book, sale, fill


def plan():
    return dict(
        cutoff=at(1),
        dates=[at(2), at(5), at(8), at(12)],
        unit="rial",
        ratio=10,
        opening=40,
        floor=0,
        loss_limit=100,
        objective="contribution",
        baseline="hold",
        fallback="hold",
        options=dict(hold=option(), cut=option(margin=6, orders=[75] * 4, visible_cut=True)),
        worlds=dict(control=dict(market=market(stock=500), cash=book(asset=sale(fill())))),
        signals=[],
        unknowns=["capacity"],
    )


class Scenario(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.case = self.create()
        self.version = 1
        self.plan = plan()

    def create(self):
        return self.call(
            op="create",
            language="fa",
            question="قیمت؟",
            scope="demo",
            purpose="bid",
            save_local=True,
        )["case_id"]

    def call(self, **args):
        with ledger(self.home, clock=lambda: self.now) as store:
            return store.execute(args)

    def send(self, action, **args):
        fields = dict(
            op="scenario", action=action, case_id=self.case, if_version=self.version, plan=self.plan
        )
        if action == "prepare":
            fields.update(confirm="explore-local", expires_at=at(3), save_local=True)
        else:
            fields.update(scenario_id=self.ref)
        return self.call(**dict(fields, **args))

    def prepare(self):
        response = self.send("prepare")
        self.ref = response["scenario_id"]
        return response

    def test_receipts_projection_and_concurrent_commit(self):
        self.prepare()
        pending = self.send("inspect")["packets"]
        for field, value in (
            ("role", "supplier"),
            ("quantity", 999),
            ("turn", 0),
            ("citations", ["hidden"]),
        ):
            changes = deepcopy(pending)
            changes[0]["move"][field] = value
            result = self.send("simulate_step", if_turn=0, packets=changes)
            self.assertTrue(result["rejected"])
            self.assertEqual(result["turn"], 0)
        changed = deepcopy(pending)
        changed[0]["token"] = pending[1]["token"]
        for bad in (changed, pending[:-1], pending + [pending[0]]):
            self.assertTrue(self.send("simulate_step", if_turn=0, packets=bad)["rejected"])

        def submit(_):
            try:
                return self.send("simulate_step", if_turn=0, packets=pending[::-1])
            except ValueError:
                return None

        with ThreadPoolExecutor(2) as pool:
            result = [r for r in pool.map(submit, range(2)) if r]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["turn"], 1)
        run = self.send("run", if_turn=1)
        self.assertEqual(run, self.send("replay"))
        self.assertEqual(run, self.send("replay"))
        self.assertEqual(run["turn"], 4)
        self.assertFalse(run["decision_authorized"])
        self.assertEqual(self.send("compare")["comparison"], run["comparison"])
        self.assertEqual(self.call(op="recall", case_id=self.case)["notes"], [])
        with ledger(self.home) as store:
            self.assertEqual(
                store.db.execute("SELECT COUNT(*) FROM scenario_turns").fetchone()[0], 4
            )
            self.assertNotIn("competitor", "".join(store.db.iterdump()))
        with self.assertRaises(ValueError):
            self.call(
                op="record",
                case_id=self.case,
                kind="observation",
                mechanism="sale",
                body="PRIVATE",
                source=self.ref,
                if_version=1,
                save_local=True,
            )

    def test_current_version_scope_and_expiry(self):
        self.prepare()
        for fields in (
            dict(case_id=self.create()),
            dict(if_version=True),
            dict(plan=dict(self.plan, opening=125)),
        ):
            with self.assertRaises(ValueError):
                self.send("inspect", **fields)
        self.now += timedelta(days=2)
        with self.assertRaises(ValueError):
            self.send("inspect")
        self.now -= timedelta(days=2)
        with self.assertRaises(ValueError):
            self.send("run", if_turn=0)

    def test_mode_change_cancellation_and_restore(self):
        self.prepare()
        path = self.home / "private/council.sqlite3"
        backup = shutil.copyfile(path, self.home / "backup")
        self.send("cancel", if_turn=0)
        for restored in (False, True):
            if restored:
                shutil.copyfile(backup, path)
            with self.assertRaises(ValueError):
                self.send("run", if_turn=0)
        self.prepare()
        self.call(
            op="mandate",
            case_id=self.case,
            action="change",
            if_version=1,
            save_local=True,
            objective="cost",
            confirm="set-objective",
        )
        with self.assertRaises(ValueError):
            self.send("inspect", if_version=2)

    def test_budget_and_invalid_clock(self):
        for row in (
            dict(dates=[at(2), at(2)]),
            dict(cutoff=at(3)),
            dict(unit="USD"),
            dict(worlds={str(i): self.plan["worlds"]["control"] for i in range(100)}),
        ):
            with self.assertRaises(ValueError):
                self.send("prepare", plan=dict(self.plan, **row))

    def test_weekly_veto_before_publication(self):
        self.prepare()
        self.call(
            op="weekly",
            case_id=self.case,
            action="open",
            if_version=1,
            minutes={"2026-01-05": 840},
            limit_minutes=720,
            authority="owner",
            confirm="set-weekly-limit",
            save_local=True,
        )
        with self.assertRaises(ValueError):
            self.send("run", if_turn=0)

    def test_registered_source_and_private_role(self):
        for action, args in (
            ("register", dict(origin="observed", parents=[])),
            (
                "admit",
                dict(body="۲۰", kind="observation", mechanism="scenario", confirm="admit-local"),
            ),
        ):
            info = self.call(
                op="lineage",
                case_id=self.case,
                action=action,
                if_version=self.version,
                source_id="private",
                save_local=True,
                **args,
            )
            self.version = info["version"]
        self.plan["signals"] = [
            dict(
                source_id="private",
                origin="quarter",
                entity="p0",
                verified=True,
                event=at(1),
                known=at(1),
                visibility="private",
                slots=["p0"],
                kind="delivery",
                locator="q1",
            )
        ]
        self.prepare()
        for packet in self.send("inspect")["packets"]:
            self.assertEqual("s0" in packet["view"]["observations"], packet["view"]["slot"] == "p0")
            self.assertNotIn("quarter", str(packet))
        self.call(
            op="lineage",
            case_id=self.case,
            action="withdraw",
            source_id="private",
            save_local=True,
            if_version=self.version,
            confirm="withdraw-source",
        )
        with self.assertRaises(ValueError):
            self.send("run", if_turn=0, if_version=self.version + 1)

    def test_expiry_between_computation_and_publication(self):
        self.prepare()
        with ledger(
            self.home, clock=iter([self.now, self.now + timedelta(days=3)]).__next__
        ) as store:
            with self.assertRaises(ValueError):
                store.execute(
                    dict(
                        op="scenario",
                        action="run",
                        scenario_id=self.ref,
                        case_id=self.case,
                        if_version=1,
                        plan=self.plan,
                        if_turn=0,
                    )
                )
            self.assertFalse(store.db.execute("SELECT * FROM scenario_turns").fetchall())
        with self.assertRaises(ValueError):
            self.send("inspect")

    def test_pricing_reconstruction_and_exact_threshold(self):
        from itertools import product
        from io import BytesIO
        from zipfile import ZipFile
        import json
        from review import benchmark

        data = benchmark.verified_archive(benchmark.KIT, benchmark.read_manifest())

        def world(match, late, accessible, backup):
            flows = book()["flows"] + [
                dict(id="old", kind="collection", at=at(9 if late else 5), amount=22)
            ]
            if backup:
                flows.append(
                    dict(
                        id="line",
                        kind="reserve",
                        at=at(6),
                        amount=backup,
                        independent=True,
                        committed=True,
                        included=False,
                    )
                )
            return dict(
                market=market(
                    stock=200, actors={"p1": actor(0, orders=[0], match=match, demand_if_match=100)}
                ),
                cash=book(
                    flows=flows,
                    asset=sale(fill(volume=25, access="open" if accessible else "halt")),
                ),
            )

        states = list(product([False, True], [False, True], [False, True], [0, 25]))
        self.plan.update(
            dates=[at(8)],
            options=dict(
                hold=option(orders=[100]),
                cut=option(orders=[140], capacity=140, margin=6, visible_cut=True),
            ),
            worlds={str(i): world(*s) for i, s in enumerate(states)},
        )
        self.prepare()
        result = self.send("run", if_turn=0)
        rows = []
        for cut in (False, True):
            for i, (match, late, liquid, buffer) in enumerate(states):
                branch = result["paths"][str(i)]["cut" if cut else "hold"]
                rows.append(
                    dict(
                        cut=cut,
                        match_if_cut=match,
                        receivable_late=late,
                        liquid_by_payroll=liquid,
                        independent_buffer=buffer,
                        contribution=branch["contribution"],
                        cash_after_payroll=branch["finance"]["closing"],
                        shortfall=branch["finance"]["shortfall"],
                    )
                )
        with ZipFile(BytesIO(data)) as archive:
            self.assertEqual(rows, json.loads(archive.read("strategist-eval/replay.json"))["rows"])
        self.assertTrue(result["comparison"]["wait"])
        self.plan["worlds"] = {str(i): world(bool(i), False, True, 0) for i in range(2)}
        self.prepare()
        compare = self.send("run", if_turn=0)["comparison"]
        self.assertEqual(compare["threshold"]["break_even"], "1/6")
        self.assertEqual(
            [compare["by_action"][a]["worst_regret"] for a in ("hold", "cut")], [40, 200]
        )

    def test_restore_cannot_revive_run_after_new_constraint(self):
        self.prepare()
        self.send("run", if_turn=0)
        path = self.home / "private/council.sqlite3"
        backup = shutil.copyfile(path, self.home / "backup")
        self.call(
            op="record",
            case_id=self.case,
            kind="constraint",
            mechanism="hours",
            body="PRIVATE",
            source="owner",
            if_version=1,
            save_local=True,
        )
        shutil.copyfile(backup, path)
        with self.assertRaises(ValueError):
            self.send("replay")

    def test_released_shift_affects_next_turn_only(self):
        for action, args in (
            ("register", dict(origin="observed", parents=[])),
            (
                "admit",
                dict(body="۸۰", kind="observation", mechanism="scenario", confirm="admit-local"),
            ),
        ):
            info = self.call(
                op="lineage",
                case_id=self.case,
                action=action,
                if_version=self.version,
                source_id="confirmation",
                save_local=True,
                **args,
            )
            self.version = info["version"]
        self.plan["signals"] = [
            dict(
                source_id="confirmation",
                origin="factory",
                entity="p1",
                verified=True,
                event=at(1),
                known=at(1),
                visibility="private",
                slots=["p1"],
                kind="shift",
                locator="q2",
                release=2,
            )
        ]
        self.plan["worlds"]["control"]["market"]["actors"]["p1"]["capacity"] = 20
        self.prepare()
        turns = self.send("run", if_turn=0)["paths"]["control"]["hold"]["turns"]
        self.assertEqual([x["views"]["p1"]["capacity"] for x in turns], [20, 20, 80, 80])
        self.assertNotIn("s0", turns[0]["views"]["p1"]["observations"])
        self.assertNotIn("s0", turns[2]["views"]["p2"]["observations"])
        self.plan["signals"][0]["known"] = at(2)
        with self.assertRaises(ValueError):
            self.prepare()

    def test_invalid_claim_and_early_copy(self):
        self.prepare()
        packets = self.send("inspect")["packets"]
        for change in (dict(action="copy"), dict(quantity=9999), dict(turn=-1)):
            replaced = deepcopy(packets)
            replaced[0]["move"].update(change)
            self.assertTrue(self.send("simulate_step", if_turn=0, packets=replaced)["rejected"])
        self.assertEqual(self.send("inspect")["turn"], 0)

    def test_handles_cannot_support_recall_or_field_forecast(self):
        self.prepare()
        packet = self.send("inspect")["packets"][0]
        for alias in (self.ref, packet["token"]):
            with self.assertRaises(ValueError):
                self.call(
                    op="record",
                    case_id=self.case,
                    kind="recommendation",
                    body="PRIVATE",
                    mechanism="price",
                    if_version=1,
                    save_local=True,
                    source=alias,
                )
            with self.assertRaises(ValueError):
                self.call(
                    op="forecast",
                    case_id=self.case,
                    action="freeze",
                    if_version=1,
                    save_local=True,
                    population="customers",
                    rule="paid",
                    origin="observed",
                    cohort="sale",
                    events=[
                        dict(
                            event="a",
                            condition="sell",
                            source=alias,
                            due_at=at(10),
                            probability="0.5",
                        )
                    ],
                )
        self.assertEqual(self.call(op="recall", case_id=self.case)["notes"], [])

    def test_zero_debt_floor_and_deadline(self):
        self.plan["worlds"]["control"]["cash"] = book(
            flows=[dict(id="pay", kind="payment", at=at(13), amount=500)]
        )
        with self.assertRaises(ValueError):
            self.prepare()

    def test_persian_units_dates_and_institutional_hold(self):
        for unit in ("ريال", "ریال", "ری‌ال"):
            self.plan.update(
                unit=unit, opening="۴۰", dates=[at(2), at(5), at(8), "۲۰۲۶-۰۱-۱۲T۰۳:۳۰+۰۳:۳۰"]
            )
            self.prepare()
            result = self.send("run", if_turn=0)
            self.assertEqual(result["paths"]["control"]["cut"]["finance"]["closing"], 15)
        self.plan["unit"] = "تو‌مان"
        self.plan["worlds"]["control"]["cash"] = book(asset=sale(fill(access="unknown")))
        self.prepare()
        result = self.send("run", if_turn=0)
        self.assertEqual(result["comparison"]["by_action"]["hold"]["peak_gap_rial"], 200)
        self.assertEqual(result["comparison"]["question"]["topic"], "implementation")

    def test_observed_dependency_expiry_survives_clock_rollback(self):
        for action, args in (
            ("register", dict(origin="observed", parents=[])),
            (
                "admit",
                dict(
                    body="8",
                    kind="observation",
                    mechanism="scenario",
                    valid_until=at(2),
                    confirm="admit-local",
                ),
            ),
        ):
            info = self.call(
                op="lineage",
                case_id=self.case,
                action=action,
                if_version=self.version,
                source_id="consent",
                save_local=True,
                **args,
            )
            self.version = info["version"]
        self.plan["signals"] = [
            dict(
                source_id="consent",
                origin="factory",
                entity="p1",
                verified=True,
                event=at(1),
                known=at(1),
                visibility="public",
                slots=["p0", "p1", "p2"],
                kind="order",
                locator="q2",
            )
        ]
        self.prepare()
        self.now += timedelta(days=1)
        with self.assertRaises(ValueError):
            self.send("inspect")
        self.now -= timedelta(days=1)
        with self.assertRaises(ValueError):
            self.send("inspect")

    def test_bound_nested_work_before_simulation(self):
        self.plan["worlds"]["control"]["cash"]["flows"] = [
            dict(id="c" + str(i), kind="collection", amount=1, at=at(2)) for i in range(513)
        ]
        with self.assertRaises(ValueError):
            self.prepare()

    def test_settlement_dependency_expiry_stops_replay_after_clock_rollback(self):
        for action, args in (
            ("register", dict(origin="observed", parents=[])),
            (
                "admit",
                dict(
                    body="exception",
                    kind="observation",
                    mechanism="settlement",
                    valid_until=at(2),
                    confirm="admit-local",
                ),
            ),
        ):
            self.version = self.call(
                op="lineage",
                case_id=self.case,
                action=action,
                if_version=self.version,
                source_id="terms",
                save_local=True,
                **args,
            )["version"]
        self.version = self.call(
            op="settlement",
            case_id=self.case,
            action="notice",
            if_version=self.version,
            source_id="terms",
            save_local=True,
            group="trade",
            effective=at(1),
            until=at(12),
            calendar={},
            cutoff_hour=15,
            grandfathered=["sale"],
            confirm="approve-notice",
        )["version"]
        self.prepare()
        self.send("run", if_turn=0)
        self.now += timedelta(days=1)
        with self.assertRaises(ValueError):
            self.send("replay")
        self.now -= timedelta(days=1)
        with self.assertRaises(ValueError):
            self.send("replay")
