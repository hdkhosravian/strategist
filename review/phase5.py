"""Fresh-process synthetic checks. Keep this evaluator away from participants."""

from contextlib import closing
from pathlib import Path
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile

from examples.scenario import example
from review.phase4 import ROOT, JAN, END, Journal, interrupt_upgrade, upgrade, require
from review.simulation_trial import freeze, score
from review.test_simulation_trial import day, fixture, results

BASE = "592ff1f73678f63235a220aac2d8cb67171b8071"


def prepare(j, case, version, plan):
    args = dict(op="scenario", case_id=case, if_version=version, plan=plan)
    response = j.send(
        **args, action="prepare", confirm="explore-local", expires_at=END, save_local=True
    )
    return dict(args, scenario_id=response["scenario_id"])


def extend(j, case, *, interrupt=True, completed=None):
    # All schema 16 writes use the archived 592ff1f launcher.
    common = dict(case_id=case, save_local=True)
    alias = dict(common, op="lineage", source_id="exception")
    j.send(**alias, action="register", origin="observed", parents=[], if_version=4)
    j.send(
        **alias,
        action="admit",
        kind="observation",
        body="Synthetic exemption",
        mechanism="settlement",
        confirm="admit-local",
        if_version=5,
    )
    j.send(
        **common,
        op="settlement",
        action="notice",
        if_version=6,
        group="group",
        source_id="exception",
        effective=JAN,
        until=END,
        calendar={},
        cutoff_hour=10,
        grandfathered=["order"],
        confirm="approve-notice",
    )
    retired = dict(common, op="lineage", source_id="retired")
    j.send(**retired, action="register", origin="synthetic", parents=[], if_version=7)
    j.send(**retired, action="forget", if_version=8, confirm="delete-lineage")
    j.check(16)
    if interrupt:
        interrupt_upgrade(j, 17)
    for _ in range(2):
        check = j.send(op="settlement", action="review", case_id=case)
        require(check["plans"]["order"]["rule"] == "grandfathered")
        j.send(
            **retired, action="register", origin="observed", parents=[], if_version=9, reject=True
        )
        j.check(16)
    args = prepare(j, case, 9, example(JAN))
    j.send(**args, action="run", if_turn=0)
    require(j.send(**args, action="replay")["turn"] == 4)
    if completed is not None:
        completed.update(args)
    return 9


def crash_turn(j, request, after):
    script = """
import sys,json,os
from datetime import datetime
from council.store import ledger
with ledger(sys.argv[1],clock=lambda: datetime.fromisoformat(sys.argv[2])) as s:
    if sys.argv[3]=="before":
        s.db.set_trace_callback(lambda sql: os._exit(74) if sql=="COMMIT" else None)
    s.execute(json.load(sys.stdin))
    os._exit(75)
"""
    r = subprocess.run(
        [sys.executable, "-B", "-c", script, str(j.home), JAN, "after" if after else "before"],
        cwd=ROOT,
        input=json.dumps(request).encode(),
    )
    require(r.returncode == (75 if after else 74))
    j.check(17)


def replay(root, language):
    j = Journal(ROOT, root / language)
    case = j.send(
        op="create",
        question="اول کدام مسیر؟" if language == "fa" else "Which comes first?",
        language=language,
        scope="demo",
        purpose="bid",
        save_local=True,
    )["case_id"]
    plan = example(JAN)
    if language == "fa":
        plan.update(opening="۴۰", floor="۰")
    j.send(
        op="forecast",
        case_id=case,
        action="freeze",
        if_version=1,
        save_local=True,
        population="clients",
        rule="paid",
        origin="synthetic",
        cohort="pending",
        events=[dict(event="a", condition="ship", source="bank", due_at=END, probability="0.7")],
    )
    args = prepare(j, case, 1, plan)
    packets = j.send(**args, action="inspect")["packets"]
    refusal = j.send(**args, action="simulate_step", if_turn=0, packets=packets[:-1])
    require(refusal["rejected"] and not refusal["committed"])
    for after in (False, True):
        crash_turn(j, dict(args, action="simulate_step", if_turn=0, packets=packets[::-1]), after)
        require(j.send(**args, action="inspect")["turn"] == int(after))
    j.send(**args, action="simulate_step", if_turn=0, packets=packets, reject=True)
    initial = j.send(**args, action="run", if_turn=1)
    require(initial == j.send(**args, action="replay") == j.send(**args, action="replay"))
    leaders = initial["comparison"]["leaders"]
    require(leaders == dict(control=["feature"], disruption=["channel"]))
    stressed = initial["paths"]["disruption"]["feature"]
    require(stressed["finance"]["shortfall"] == 4 and stressed["copy_turn"] == 2)
    require(stressed["turns"][0]["delivered"] == 90)
    require([lot["state"] for lot in stressed["lots"]] == ["blocked", "delayed"])
    alias = dict(op="lineage", case_id=case, save_local=True, source_id="exception")
    j.send(**alias, action="register", origin="observed", parents=[], if_version=1)
    j.send(
        **alias,
        action="admit",
        kind="observation",
        mechanism="scenario",
        body="۱" if language == "fa" else "1",
        if_version=2,
        confirm="admit-local",
    )
    signal = dict(
        source_id="exception",
        entity="p0",
        kind="exception",
        verified=True,
        event=JAN,
        known=JAN,
        visibility="private",
        slots=["p0"],
        release=2,
        origin="office",
        locator="annex",
        authority="agency",
        goods="parts",
        port="east",
    )
    approved = prepare(j, case, 3, dict(plan, signals=[signal]))
    revised = j.send(**approved, action="run", if_turn=0)
    branch = revised["paths"]["disruption"]["feature"]
    require("s0" not in branch["turns"][0]["views"]["p0"]["observations"])
    require("s0" in branch["turns"][1]["views"]["p0"]["observations"])
    require("s0" not in branch["turns"][1]["views"]["p1"]["observations"])
    require(branch["turns"][1]["arrivals"] - stressed["turns"][1]["arrivals"] == 15)
    require(revised["comparison"]["choices"] == ["channel"])
    backup = shutil.copyfile(j.database, root / (language + ".backup"))
    j.send(**alias, action="withdraw", if_version=3, confirm="withdraw-source")
    for restored in (False, True):
        if restored:
            shutil.copyfile(backup, j.database)
        j.send(**approved, action="replay", reject=True)
        require(j.send(op="recall", case_id=case)["notes"] == [])
        require(
            j.send(op="forecast", action="report", case_id=case, cohort="pending")["states"][
                "pending"
            ]
            == 1
        )
        j.send(
            op="record",
            case_id=case,
            if_version=4,
            save_local=True,
            kind="outcome",
            mechanism="sales",
            body="PRIVATE",
            source=args["scenario_id"],
            reject=True,
        )
    fresh = prepare(j, case, 4, plan)
    require(j.send(**fresh, action="run", if_turn=0)["paths"] == initial["paths"])
    with closing(sqlite3.connect(j.database)) as db:
        require(db.execute("SELECT COUNT(*) FROM scenario_turns").fetchone()[0] == 12)
    deletion = j.send(op="forget", case_id=case, if_version=4, confirm="delete-case")
    require(deletion["inventory"]["removed"]["scenario_turns"] == 12)
    j.check(17, empty=True)
    return dict(
        language=language,
        leaders=leaders,
        exception_units=15,
        feature_gap=4,
        withdrawal="blocked",
        restored_replay="blocked",
        forecast="pending",
        turns_erased=12,
    )


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        migration = upgrade(root, base=BASE, extension=extend)
        runs = [replay(root, lang) for lang in ("en", "fa")]
        registry = fixture()
        pin = freeze(registry)["digest"]
        trial = score(registry, pin, results(), day(200))
        print(json.dumps(dict(migration=migration, runs=runs, trial=trial, live_calls=0), indent=2))


if __name__ == "__main__":
    main()
