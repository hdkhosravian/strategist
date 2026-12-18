"""Fresh-process synthetic checks. All fixtures are exposed development data."""
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile

from examples.improvement import compare, fixtures, propose, warnings
from examples.scenario import example
from review.phase4 import ROOT, JAN, END, Journal, interrupt_upgrade, upgrade, require
from review.phase5 import extend, prepare

BASE = "71119a438bd78ca4019700786bfddf59063e469f"
CHECKPOINT = "4dd0c0d0a12cf25845d530645ab69847e9813e07"
GRANT = dict(action="authorize", kind="deadline", source="port", due=JAN,
             lock="2026-01-06T10:00Z", expires=END, attempts=20, confirm="local-review")


def migrate(j, case, checkpoint=False):
    completed = {}
    version = extend(j, case, interrupt=False, completed=completed)
    waiting, partial, cancelled = [prepare(j, case, version, example(JAN)) for _ in range(3)]
    packets = j.send(**partial, action="inspect")["packets"]
    j.send(**partial, action="simulate_step", if_turn=0, packets=packets)
    j.send(**cancelled, action="cancel", if_turn=0)
    expiring = prepare(j, case, version, example(JAN))
    j.now = END
    j.send(**expiring, action="inspect", reject=True)
    j.now = JAN
    j.check(17)
    if not checkpoint:
        interrupt_upgrade(j, 18)
    args = dict(op="improvement", case_id=case, if_version=version, ref="deadline", save_local=True)
    j.send(**args, **GRANT)
    if checkpoint:
        j.send(**args, action="check", available=True)
        j.send(**args, action="ack", receipt=1)
        aggregate = j.send(op="create", language="en", scope="demo", purpose="sale",
                           question="Aggregate?", save_local=True)["case_id"]
        source = dict(op="lineage", case_id=aggregate, save_local=True)
        j.send(**source, action="register", source_id="root", origin="aggregate", parents=[],
               if_version=1)
        j.send(**source, action="register", source_id="linked", origin="derived", parents=["root"],
               if_version=2)
        j.check(18)
        j.path = ROOT
    for _ in range(2):
        j.check(18)
        status = j.send(**args, action="status")
        if checkpoint:
            require(status["state"] == "completed" and status["receipts"][0]["acknowledged"])
            with closing(sqlite3.connect(j.database)) as db:
                require(db.execute("SELECT state FROM memory_sources WHERE case_id=? AND source_id='linked'",
                                   (aggregate,)).fetchone() == ("quarantined",))
            j.send(**source, action="admit", kind="observation", source_id="linked", body="PRIVATE",
                   mechanism="settlement", if_version=3, confirm="admit-local", reject=True)
        else:
            require(status["state"] == "authorized")
        require(j.send(**completed, action="replay")["turn"] == 4)
        require(j.send(**waiting, action="inspect")["turn"] == 0)
        require(j.send(**partial, action="inspect")["turn"] == 1)
        j.send(**cancelled, action="inspect", reject=True)
        j.send(**expiring, action="inspect", reject=True)
    if checkpoint:
        j.send(op="forget", case_id=aggregate, if_version=3, confirm="delete-case")
    return version


def rehearse(root, language):
    j = Journal(ROOT, root / language)
    config = j.home / "config.yaml"
    config.write_text("# owner edit")
    ref = j.send(op="create", language=language, question="مذاکره؟" if language == "fa" else "Deal?",
                 scope="demo", purpose="sale", save_local=True)["case_id"]

    def send(**fields):
        return j.send(**dict(dict(op="improvement", case_id=ref, ref="trial", if_version=1,
                                  save_local=True), **fields))

    plan = send(ref="warnings", action="register_warnings", observations=warnings(),
                confirm="synthetic-only", expires=END)
    metrics = send(ref="warnings", action="score", registration=plan["registration"],
                   observations=warnings())
    require(metrics["first"]["loss"] == 40 and metrics["second"]["loss"] == 50)
    require(metrics["first_plus_dates"]["loss"] == 0 and metrics["missing"] == 1)
    report = compare(send, END)
    require((report["wins"], report["losses"], report["ties"]) == (2, 0, 2))
    rejected = propose(lambda **kw: send(ref="unsafe", **kw), END, ["credentials", "write"])
    require(rejected["state"] == "rejected")
    require(send(action="open", session="existing")["arm"] == "baseline")
    send(action="approve", receipt=report["receipt"], capability=report["release"], confirm="synthetic-canary")
    require(send(action="open", session="new")["arm"] == "participation")
    packet = fixtures()[0]["packet"]
    # The historical diagnostic is known unsafe and cannot drive an old session.
    require(send(action="decide", session="existing", packet=packet)["state"] == "hold")
    output = send(action="decide", session="new", packet=packet)
    require(not output["eligible"])
    audit = dict(action="audit_outputs", required=["annex"])
    require(send(**audit, language="en", outputs=[["annex"]] * 4)["state"] == "pilot")
    incident = send(**audit, language="fa", outputs=[["annex"], ["annex"], [], []])
    require(incident["state"] == "rolled-back" and incident["pattern"] == "procedure-associated")
    send(action="decide", session="new", packet=packet, reject=True)
    replay = send(action="replay", session="new", packet=packet, output=output["output"])
    require(not replay["original"] and replay["restored"])
    require(send(action="open", session="later")["arm"] == "baseline")
    require(config.read_text() == "# owner edit")
    send(ref="alarm", **GRANT)
    send(ref="feed", **dict(GRANT, kind="feed"))
    require(send(ref="alarm", action="check", available=False)["result"] == "unknown")
    j.now = "2026-01-04T10:00:00+00:00"
    receipt = send(ref="alarm", action="check", available=True)
    require(receipt["late"] and receipt["seconds_left"] == 172800)
    require(send(ref="alarm", action="check", available=True)["result"] == "duplicate")
    send(ref="alarm", action="ack", receipt=1)
    item = dict(ref="feed", action="check", source="port", origin="original", stage="announcement",
                occurred=JAN, known=JAN, published=JAN, value=10, available=True)
    require(send(**item)["result"] == "notice")
    for _ in range(10):
        require(send(**item)["result"] == "duplicate")
    require(send(**dict(item, known=j.now, published=j.now, value=11))["result"] == "revision")
    snapshot = root / "snapshot"
    shutil.copyfile(j.database, snapshot)
    send(action="invalidate", family="reverse")
    require("report" not in send(action="status"))
    send(action="withdraw")
    send(ref="feed", action="cancel")
    shutil.copyfile(snapshot, j.database)
    for name in ("trial", "feed"):
        send(ref=name, action="status", reject=True)
    j.send(op="forget", case_id=ref, if_version=1, confirm="delete-case")
    j.check(18, empty=True)
    with closing(sqlite3.connect(j.database)) as db:
        require(db.execute("SELECT COUNT(*) FROM improvements").fetchone()[0] == 0)
    return dict(pairs=[report[k] for k in ("wins", "losses", "ties")], alarm=receipt["message"],
                rejection=True, rollback=True, restored_grants=0, independent_families=0)


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        results = {lang: rehearse(root, lang) for lang in ("en", "fa")}
        results["migration"] = upgrade(root, base=BASE, extension=migrate, target=18)
        checkpoint = upgrade(root / "schema18", base=CHECKPOINT, target=18,
                             extension=lambda j, case: migrate(j, case, True))
        checkpoint.update(schemas=[18, 18], interrupted_migration="not applicable",
                          receipt="acknowledged", aggregate_child="quarantined")
        results["compatibility"] = checkpoint
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
