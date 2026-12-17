"""Rehearse the Phase 2 to Phase 3 upgrade on disposable synthetic CLI data."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "d5d34186083feec65bf4bd7ae749b73f2a888e20"


def require(condition):
    if not condition:
        raise RuntimeError("Unexpected Phase 3 upgrade result")


def replay(root):
    prior, home = root / "prior", root / "journal"
    archive = subprocess.check_output(["git", "archive", "--format=zip", BASE], cwd=ROOT)
    with ZipFile(BytesIO(archive)) as bundle:
        bundle.extractall(prior)
    def cli(path, **request):
        cmd = [sys.executable, "-B", str(path / "strategist.py"), "--home", str(home)]
        if not request:
            return subprocess.check_output(cmd + ["init"])
        return json.loads(subprocess.check_output(cmd + ["case"], input=json.dumps(request).encode()))

    def schema():
        with closing(sqlite3.connect(home / "private/council.sqlite3")) as db:
            require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
            require(not db.execute("PRAGMA foreign_key_check").fetchall())
            return db.execute("PRAGMA user_version").fetchone()[0]

    cli(prior)
    def create(question):
        return cli(prior, op="create", language="fa", scope="demo", purpose="sale",
                   question=question, save_local=True)["case_id"]

    case, private = create("آیا زمان کافی داریم؟"), create("PRIVATE")
    grant = dict(op="continuity", action="check", case_id=case, topic="household",
                 personal_guarantee=True, save_local=True)
    require(cli(prior, **grant)["status"] == "no_authorized_match")
    weekly = dict(op="weekly", case_id=case, if_version=1)
    cli(prior, **weekly, action="open", confirm="set-weekly-limit", authority="owner",
        minutes={"2026-12-07": 840}, limit_minutes=720, save_local=True)
    permit = cli(prior, op="reader", action="request", case_id=case, if_version=1,
                 url="https://notice.example.ir/public/42", save_local=True)
    sim = dict(op="provider_sim", run_id="pilot")
    cli(prior, **sim, action="start", call_limit=2, credit_limit=40, seconds=1200,
        confirm="simulate-only", save_local=True)
    route = dict(route="sim-retry", digest="b"*64)
    task = cli(prior, **sim, action="reserve", case_id=case, if_version=1, task="review",
               save_local=True, **route)["task"]["id"]
    held = dict(sim, case_id=case, task_id=task)
    attempt = cli(prior, **held, **route, action="dispatch", scenario="retried",
                  confirm="simulate-dispatch")["attempt"]["id"]
    require(schema() == 12)

    ids = []
    for i, (cost, retained) in enumerate(((50, 8), (80, 9))):
        item = cli(ROOT, op="record", case_id=private, if_version=i+1, save_local=True,
                   source="PRIVATE", kind="observation", mechanism="option",
                   body=json.dumps(dict(cost_rial=cost, retained=retained, cohort=10)))
        ids.append(item["note_id"])
    expiry = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    preview = dict(op="mandate", case_id=private, if_version=3, recipients=2, identifying=False,
                   note_ids=ids, expires_at=expiry, objective="retention")
    digest = cli(ROOT, **preview, action="preview")["digest"]
    shared = cli(ROOT, **preview, action="change", digest=digest, confirm="share-local",
                 save_local=True, mode="roundtable")
    packet = cli(ROOT, op="mandate", action="release", token=shared["tokens"][0],
                 case_id=private, if_version=4)
    require("PRIVATE" not in str(packet) and packet["language"] == "fa" and schema() == 13)
    panel = dict(op="panel", panel="payment", case_id=case, if_version=1, save_local=True,
                 constraints=dict(buyer="A", runway=80), records=[
                     dict(id="memo", family="sales", buyer="A", days=60, kind="summary"),
                     dict(id="copy", family="sales", buyer="A", days=60, kind="summary"),
                     dict(id="signed", family="legal", buyer="A", days=90, kind="amendment")])
    pending = cli(ROOT, **panel)
    require(schema() == 14 and pending["state"] == "incomplete" and "decision" not in pending)
    require([j["state"] for j in pending["jobs"]] == ["completed", "completed", "queued"])
    require(cli(ROOT, **held, action="status")["budget"]["reserved_credits"] == 40)
    cli(ROOT, **held, action="publish", attempt_id=attempt)
    for _ in range(2):
        require(cli(ROOT, **held, action="reconcile")["budget"]["spent_credits"] == 40)
    result = cli(ROOT, **panel)
    require(result["blockers"] == ["weekly", "payment"] and result["decision"]["gap_days"] == 10)
    require([x["id"] for x in result["audit"][:2]] == [j["id"] for j in pending["jobs"][:2]])
    require(len({x["receipt"]["wave"] for x in result["audit"][:3]}) == 2)
    examples = [dict(family=f"lot-{i}", eligible=False, input=dict(transport=True, certificate=False,
                arrival=f"2026-12-0{i}T00:00Z", through=None)) for i in (1, 2)]
    cli(ROOT, op="specialist", action="draft", case_id=case, if_version=1, gap="cold-chain",
        save_local=True, expires_at=expiry, examples=examples)
    require(schema() == 15)
    require(cli(ROOT, **grant)["status"] == "no_authorized_match")
    require(cli(ROOT, **weekly, action="status")["state"] == "rejected")
    check = cli(ROOT, op="reader", action="status", case_id=case, reader_id=permit["reader_id"])
    require(check["expires_at"] == permit["expires_at"] and check["state"] == "active")
    cli(ROOT, op="forget", case_id=case, if_version=1, confirm="delete-case")
    cli(ROOT, op="forget", case_id=private, if_version=4, confirm="delete-case")
    require(schema() == 15)
    with closing(sqlite3.connect(home / "private/council.sqlite3")) as db:
        for table in ("cases", "process_receipts", "roundtable_items", "roundtable_slots",
                      "mandates", "jobs", "pilots", "simulation_tasks", "reader_requests"):
            require(db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0] == 0)
    return dict(base=BASE, schemas=[12, 13, 14, 15], reserved_credits=40, settled_credits=40,
                gap_days=10, blockers=result["blockers"], process_receipts=len(result["audit"]),
                live_calls=0, independent_review=False, cleanup="verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(replay(Path(folder)), indent=2))
