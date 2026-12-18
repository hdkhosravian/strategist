"""One offline decision through fresh application processes. All inputs are invented."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def example(cutoff):
    base = datetime.fromisoformat(cutoff)

    def at(day):
        return (base + timedelta(days=day)).isoformat()

    def option(n, margin, cost, launch, partner):
        return dict(
            orders=[n] * 4,
            capacity=n,
            margin=margin,
            cost=cost,
            launch=launch,
            partner=partner,
            exclusive=3,
            churn=12,
        )

    def world(shock):
        market = dict(
            stock=90,
            policy="equal",
            actors={
                "p1": dict(orders=[50] * 4, capacity=50, role="competitor", copy_lag=1),
                "p2": dict(orders=[50] * 4, capacity=50, role="buyer"),
            },
            events=[dict(turn=t, arrivals=90) for t in (2, 3, 4)],
        )
        flows = [
            dict(id="payroll", kind="payment", amount=60, at=at(8)),
            dict(
                id="invoice", kind="collection", amount=22, due=at(3), at=at(5), dependency="route"
            ),
            dict(id="parts", kind="replacement", amount=1, at=at(6), dependency="route"),
            dict(
                id="line",
                kind="reserve",
                amount=25,
                independent=True,
                committed=True,
                included=False,
                at=at(7),
            ),
        ]
        cash = dict(flows=flows)
        if shock:
            cash["shock"] = dict(
                at=at(4),
                until=at(10),
                dependency="route",
                channel="route",
                delay_hours=144,
                surcharge=4,
            )
        notice = dict(
            authority="agency",
            goods="parts",
            announced=at(1),
            effective=at(3),
            implemented=dict(east=at(3), west=at(9)),
            until=at(31),
            exempt_cleared=False,
        )
        lots = [
            dict(
                id=k,
                port=k,
                goods="parts",
                shipped=at(1),
                cleared=at(2),
                transaction=at(5),
                units=15,
            )
            for k in ("east", "west")
        ]
        return dict(market=market, cash=cash, notice=notice, lots=lots)

    return dict(
        cutoff=cutoff,
        dates=[at(i) for i in (2, 5, 8, 12)],
        unit="rial",
        ratio=10,
        opening=40,
        floor=0,
        loss_limit=10,
        objective="contribution",
        baseline="channel",
        fallback="channel",
        options=dict(channel=option(30, 8, 0, 2, 1), feature=option(50, 9, 4, 1, 2)),
        worlds=dict(control=world(False), disruption=world(True)),
        signals=[],
        unknowns=["collection"],
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        cmd = [
            sys.executable,
            "-B",
            str(ROOT / "strategist.py"),
            "--home",
            str(Path(temp) / "home"),
        ]
        subprocess.run(cmd + ["init"], check=True, stdout=subprocess.DEVNULL)

        def send(**args):
            return json.loads(
                subprocess.check_output(cmd + ["case"], input=json.dumps(args).encode())
            )

        case = send(
            op="create",
            question="Which comes first?",
            language="en",
            scope="test",
            purpose="launch",
            save_local=True,
        )
        request = dict(
            op="scenario", case_id=case["case_id"], if_version=1, plan=example(case["recorded"])
        )
        prep = send(
            **request,
            action="prepare",
            confirm="explore-local",
            save_local=True,
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        )
        request["scenario_id"] = prep["scenario_id"]
        packets = send(**request, action="inspect")["packets"]
        step = send(**request, action="simulate_step", if_turn=0, packets=packets)
        report = send(**request, action="run", if_turn=step["turn"])
        if report != send(**request, action="replay"):
            raise RuntimeError("Replay mismatch")
        print(json.dumps(dict(level=report["level"], **report["comparison"]), indent=2))
