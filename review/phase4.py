"""Rehearse a real launcher upgrade and two synthetic six-month decisions offline."""

from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "a1570d193c181eb93c698b58c72a0fa06079200c"
JAN = "2026-01-01T10:00:00+00:00"
FEB = "2026-02-01T10:00:00+00:00"
JUL = "2026-07-01T10:00:00+00:00"
END = "2027-01-01T00:00Z"
# The clock exists only in this test process. Production has no clock override.
DRIVER = """
import sys, runpy
from datetime import datetime
from functools import partial
sys.path.insert(0, sys.argv.pop(1))
from council import cli
instant = datetime.fromisoformat(sys.argv.pop(1))
cli.ledger = partial(cli.ledger, clock=lambda: instant)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def require(condition):
    if not condition:
        raise RuntimeError("Unexpected experience replay result")


class Journal:
    def __init__(self, path, home):
        self.path, self.home, self.now = path, home, JAN
        subprocess.run(
            [sys.executable, "-B", str(path / "strategist.py"), "--home", str(home), "init"],
            stdout=subprocess.DEVNULL,
            check=True,
        )

    def send(self, *, reject=False, **request):
        cmd = [
            sys.executable,
            "-IB",
            "-c",
            DRIVER,
            str(self.path),
            self.now,
            str(self.path / "strategist.py"),
            "--home",
            str(self.home),
            "case",
        ]
        result = subprocess.run(cmd, input=json.dumps(request).encode(), capture_output=True)
        if reject:
            require(
                result.returncode == 1
                and not result.stdout
                and b"Traceback" not in result.stderr
                and b"PRIVATE" not in result.stderr
            )
            return
        if result.returncode:
            raise RuntimeError(
                "Synthetic CLI failed in " + request["op"] + "/" + request.get("action", "")
            )
        return json.loads(result.stdout)

    @property
    def database(self):
        return self.home / "private" / "council.sqlite3"

    def check(self, version, empty=False):
        with closing(sqlite3.connect(self.database)) as db:
            require(db.execute("PRAGMA user_version").fetchone()[0] == version)
            require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
            require(not db.execute("PRAGMA foreign_key_check").fetchall())
            if empty:
                for table in (
                    "cases",
                    "notes",
                    "revisions",
                    "memory_sources",
                    "memory_edges",
                    "forecasts",
                    "forecast_records",
                    "forecast_cohorts",
                    "settlement_entries",
                    "weekly_checks",
                    "board_messages",
                    "boards",
                    "simulation_tasks",
                    "pilots",
                    "projection_access",
                ):
                    require(db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0] == 0)


def interrupt_upgrade(j, target):
    j.path = ROOT
    # Crash inside the real migration transaction before PRAGMA user_version.
    crash = """import os,sys
from council.store import ledger,_extend
with ledger(sys.argv[1]) as s:
    s.db.execute('BEGIN IMMEDIATE')
    s.db.set_trace_callback(lambda sql: os._exit(73) if 'user_version='+sys.argv[2] in sql else None)
    _extend(s.db,int(sys.argv[2]),True)
"""
    require(
        subprocess.run(
            [sys.executable, "-B", "-c", crash, str(j.home), str(target)], cwd=ROOT
        ).returncode
        == 73
    )
    j.check(target - 1)


def upgrade(root, *, base=BASE, extension=None, target=17):
    prior = root / "prior"
    data = subprocess.check_output(["git", "archive", "--format=zip", base], cwd=ROOT)
    with ZipFile(BytesIO(data)) as archive:
        archive.extractall(prior)
    j = Journal(prior, root / "upgrade")
    send = j.send
    ref = send(
        op="create",
        language="fa",
        question="زمان پرداخت؟",
        scope="demo",
        purpose="sale",
        save_local=True,
    )["case_id"]

    def write(version, op, action, **args):
        return send(op=op, case_id=ref, action=action, if_version=version, save_local=True, **args)

    for i, alias in enumerate(("terms", "revoked", "check")):
        parents = ["terms"] if i == 2 else []
        write(
            1 + i * 2,
            "lineage",
            "register",
            source_id=alias,
            parents=parents,
            origin="derived" if parents else "observed",
        )
        extra = dict(basis="terms", exception="تغییر مقررات", valid_until=END) if parents else {}
        write(
            2 + i * 2,
            "lineage",
            "admit",
            source_id=alias,
            kind="lesson" if parents else "observation",
            mechanism="settlement",
            body="PRIVATE" if i == 1 else "پرداخت ۲۴ ساعته",
            confirm="admit-local",
            **extra,
        )
    write(7, "lineage", "withdraw", source_id="revoked", confirm="withdraw-source")
    write(
        8,
        "forecast",
        "freeze",
        origin="synthetic",
        population="sales",
        rule="paid",
        cohort="pending",
        events=[dict(event="a", condition="ship", source="bank", due_at=END, probability="0.7")],
    )
    grant = dict(
        op="continuity",
        action="check",
        case_id=ref,
        topic="household",
        personal_guarantee=True,
        save_local=True,
    )
    require(send(**grant)["status"] == "no_authorized_match")
    board = write(
        8,
        "board",
        "open",
        buyer="A",
        runway=80,
        sources=[dict(id="memo", kind="summary", buyer="A", days=60, family="memo")],
    )
    send(
        op="board",
        action="submit",
        case_id=ref,
        board_id=board["board_id"],
        token=board["tokens"][0],
        source="memo",
    )
    write(
        8,
        "weekly",
        "open",
        confirm="set-weekly-limit",
        authority="signed",
        minutes={"2026-01-05": 840},
        limit_minutes=720,
    )
    samples = [
        dict(
            family=f"lot-{i}",
            eligible=False,
            input=dict(
                transport=True, certificate=False, through=None, arrival=f"2026-02-0{i}T00:00Z"
            ),
        )
        for i in (1, 2)
    ]
    write(8, "specialist", "draft", gap="cold-chain", expires_at=END, examples=samples)
    sim = dict(op="provider_sim", run_id="offline")
    send(
        **sim,
        action="start",
        seconds=1200,
        call_limit=2,
        credit_limit=40,
        confirm="simulate-only",
        save_local=True,
    )
    route = dict(route="sim-retry", digest="b" * 64)
    task = write(8, "provider_sim", "reserve", run_id="offline", task="test", **route)["task"]["id"]
    held = dict(sim, case_id=ref, task_id=task)
    attempt = send(
        **held, action="dispatch", scenario="retried", confirm="simulate-dispatch", **route
    )["attempt"]["id"]
    j.check(15)
    if not extension:
        interrupt_upgrade(j, 16)
    # A separate case opts into the schema without editing the sealed case.
    other = send(
        op="create", language="en", question="Terms?", scope="demo", purpose="sale", save_local=True
    )["case_id"]
    args = dict(op="lineage", case_id=other, save_local=True, source_id="sale")
    send(**args, action="register", origin="observed", parents=[], if_version=1)
    send(
        **args,
        action="admit",
        body="Contract",
        kind="observation",
        mechanism="settlement",
        confirm="admit-local",
        if_version=2,
    )
    send(
        op="settlement",
        action="plan",
        case_id=other,
        if_version=3,
        save_local=True,
        source_id="sale",
        group="group",
        contract="order",
        accepted_at=FEB,
        payable_at="2026-02-03T00:00Z",
        opening=1,
        incoming=3,
        payment=2,
        floor=0,
        unit="rial",
        rials_per_toman=10,
        confirm="review-contract",
    )
    schema = target if extension else 16
    other_version = extension(j, other) if extension else 4
    for _ in range(2):
        j.check(schema)
        notes = send(op="view", case_id=ref)["notes"]
        require(len(notes) == 2 and "PRIVATE" not in str(notes) and "provisional" in str(notes))
        require(send(**grant)["status"] == "no_authorized_match")
        require(
            send(op="board", action="status", case_id=ref, board_id=board["board_id"])["state"]
            == "sealed"
        )
        require(
            send(op="weekly", action="status", case_id=ref, if_version=8)["state"] == "rejected"
        )
        require(
            send(op="forecast", action="report", case_id=ref, cohort="pending")["states"]["pending"]
            == 1
        )
        require(send(**held, action="status")["budget"]["reserved_credits"] == 40)
        require(
            send(op="settlement", action="review", case_id=other)["plans"]["order"][
                "shortfall_rial"
            ]
            == 0
        )
    send(**held, action="publish", attempt_id=attempt)
    for _ in range(2):
        require(send(**held, action="reconcile")["budget"]["spent_credits"] == 40)
    for case, version in ((ref, 8), (other, other_version)):
        deleted = send(op="forget", case_id=case, if_version=version, confirm="delete-case")
        require(not any(deleted["inventory"]["remaining_in_case"].values()))
    j.check(schema, empty=True)
    return dict(
        base=base,
        schemas=[schema - 1, schema],
        interrupted_migration="rolled_back",
        reserved=40,
        spent_once=40,
        weekly="rejected",
        board="sealed",
        cleanup="verified",
    )


def replay(root, lang):
    j = Journal(ROOT, root / lang)
    send = j.send

    def local(en, fa):
        return fa if lang == "fa" else en

    def create():
        return send(
            op="create",
            language=lang,
            question=local("Switch suppliers?", "تأمین‌کننده را عوض کنیم؟"),
            scope="demo",
            purpose="supply",
            save_local=True,
        )["case_id"]

    ref, target = create(), create()
    version = 1

    def write(op, action, **args):
        nonlocal version
        result = send(
            op=op, case_id=ref, if_version=version, action=action, save_local=True, **args
        )
        if op != "forecast":
            version = result["version"]
        return result

    def note(alias, kind, body, parents=(), shared=False):
        write(
            "lineage",
            "register",
            source_id=alias,
            parents=list(parents),
            origin="derived" if parents else "observed",
        )
        extra = dict(valid_until=END, share_until=END) if shared else {}
        return write(
            "lineage",
            "admit",
            source_id=alias,
            kind=kind,
            body=body,
            mechanism="supplier-switch",
            confirm="admit-local",
            **extra,
        )["note_id"]

    write("mandate", "change", objective="cost", confirm="set-objective")
    note("terms", "observation", local("Delivery in 14 days", "تحویل در ۱۴ روز"))
    note(
        "minority", "dissent", local("Check certificate expiry", "تاریخ انقضای گواهی را بررسی کنید")
    )
    note(
        "council", "recommendation", local("Keep supplier A", "با تأمین‌کنندهٔ اول بمانید"), ["terms"]
    )
    write(
        "forecast",
        "freeze",
        cohort="delivery",
        rule="on-time",
        population="orders",
        origin="synthetic",
        events=[
            dict(event=event, condition=event, source="delivery-log", due_at=JUL, probability="0.8")
            for event in ("stay", "switch")
        ],
    )
    j.now = FEB
    for event in ("stay", "switch"):
        write(
            "forecast",
            "act",
            cohort="delivery",
            event=event,
            chosen="switch",
            actual="switch",
            source="order",
            at=FEB,
            if_revision=0,
        )
    j.now = JUL
    for event in ("stay", "switch"):
        write(
            "forecast",
            "resolve",
            cohort="delivery",
            event=event,
            occurred=False,
            at=JUL,
            source="delivery-log",
            if_revision=1,
        )

    def review(at):
        return send(op="experience", action="debrief", case_id=ref, cohort="delivery", known_at=at)

    require(all(r["status"]["state"] == "pending" for r in review(JAN)["reviews"]))
    require(all(r["action"]["actual"] == "switch" for r in review(FEB)["reviews"]))
    final = review(JUL)
    wrong, actual = final["reviews"]
    require(
        wrong["status"]["state"] == "inapplicable"
        and wrong["status"]["loss"] is None
        and wrong["observation"]["occurred"] is False
        and actual["status"]["loss"] == "0.64"
        and actual["council_credit"] is None
    )
    require(
        any(n["kind"] == "dissent" and n["provenance"] == "observed" for n in final["at_freeze"])
    )
    outcome = local("Delay with expired certificate", "تأخیر با گواهی منقضی‌شده")
    note("first", "outcome", outcome, shared=True)
    note("exception", "counterexample", local("Verified coverage", "پوشش تأییدشده"), shared=True)

    def candidate(alias, episode):
        write(
            "lineage", "register", source_id=alias, origin="derived", parents=[episode, "exception"]
        )
        return write(
            "experience",
            "candidate",
            source_id=alias,
            episode=episode,
            counterexample="exception",
            mechanism="supplier-switch",
            valid_until=END,
            share_until=END,
            confirm="review-question",
        )["note_id"]

    lesson = candidate("old", "first")
    note("echo", "belief", "PRIVATE", ["old"], shared=True)

    def transfer(note_id, verified=False):
        return send(
            op="experience",
            action="transfer",
            case_id=target,
            if_version=1,
            mechanism="supplier-switch",
            lesson_id=note_id,
            facts=dict(certificate_verified=verified),
        )

    require(transfer(lesson)["arms"]["scoped"]["screen"] == "verify")
    require(transfer(lesson, True)["arms"]["scoped"]["screen"] == "consider")
    preview = dict(
        op="preview",
        case_id=target,
        question="?",
        note_ids=[lesson],
        model="test",
        provider="fixture",
        expires_at=END,
        mechanisms=["supplier-switch"],
    )
    require("PRIVATE" not in send(**preview)["prompt"])
    backup = shutil.copyfile(j.database, root / (lang + "-snapshot"))
    trace = write("lineage", "withdraw", source_id="first", confirm="withdraw-source")
    require({x["source_id"] for x in trace["affected"]} == {"first", "old", "echo"})
    for restored in (False, True):
        if restored:
            shutil.copyfile(backup, j.database)
        require(transfer(lesson)["arms"]["scoped"] is None)
        send(**preview, reject=True)
        recalled = send(op="recall", case_id=target, mechanisms=["supplier-switch"], query=outcome)
        require(outcome not in str(recalled) and "PRIVATE" not in str(recalled))
    version = send(op="view", case_id=ref)["current_version"]
    note("independent", "outcome", outcome, shared=True)
    require(transfer(lesson)["arms"]["episode"] is None)
    fresh = candidate("new", "independent")
    require(transfer(fresh)["question"] and fresh != lesson)
    send(**preview, reject=True)
    for case, v in ((ref, version), (target, 1)):
        send(op="forget", case_id=case, if_version=v, confirm="delete-case")
    j.check(13)
    return dict(
        language=lang,
        months=6,
        actual="switch",
        loss=actual["status"]["loss"],
        alternative=wrong["status"]["state"],
        withdrawn=len(trace["affected"]),
        restored_reuse=False,
        independent_replacement=True,
    )


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        return dict(
            upgrade=upgrade(root),
            decisions=[replay(root, lang) for lang in ("fa", "en")],
            simulated_clock=True,
            live_calls=0,
        )


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
