"""Reproduce S043 and the local half of S091 using a disposable journal."""
from datetime import datetime, timedelta, timezone
from multiprocessing import get_context
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from council.store import ledger


def bid(n):
    return dict(op="information", unit="تومان", prior="0.5", positive_if_strong=1,
                positive_if_weak=0, strong_payoff=80, weak_payoff=-100, test_cost=n, delay_cost=0)


def interrupt(home, now, case, first):
    """Stop one process with three distinct outstanding reservations."""
    with ledger(home, clock=lambda: now) as store:
        for i, job_id in enumerate(first):
            fields = dict(op="job", case_id=case, job_id=job_id, worker=f"slot{i}")
            lease = store.execute(dict(fields, action="claim"))["lease"]
            if i:
                fields["lease"] = lease
                store.execute(dict(fields, action="dispatch", payload=bid(i)))
                store.execute(dict(fields, action="ack"))
            if i == 2:
                store.execute(dict(fields, action="deliver", payload=bid(i)))
        os._exit(73)  # No context-manager cleanup, token handoff or reconciliation.


def check(condition):
    if not condition:
        raise RuntimeError("Unexpected job recovery result")


def replay(home):
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    with ledger(home, clock=lambda: now) as store:
        case = store.execute(dict(op="create", language="fa", scope="demo", purpose="tenders",
                                  question="کدام پیشنهاد را بررسی کنیم؟", save_local=True))["case_id"]

    def job(action, **args):
        with ledger(home, clock=lambda: now) as store:
            return store.execute(dict(op="job", case_id=case, action=action, **args))

    def submit(n, cost, replaces=None):
        return job("enqueue", task=f"lot-{n}", role="decision", payload=bid(cost),
                   replaces=replaces, save_local=True, if_version=1)["job_id"]

    def wave(items):
        assignments = [dict(job_id=job_id, payload=bid(cost)) for job_id, cost in items]
        with ledger(home, clock=lambda: now) as store:
            result = store.execute(dict(op="wave", case_id=case, if_version=1,
                                        assignments=assignments, save_local=True))
        check(len({job["process"]["pid"] for job in result["jobs"]}) == len(items))
        for job_result, (job_id, cost) in zip(result["jobs"], items):
            check(job_result["job_id"] == job_id and job_result["process"]["wave"] == result["wave"])
            check(job_result["result"]["advantage"] == str(40 - cost))

    jobs = [submit(i, i) for i in range(27)]
    child = get_context("spawn").Process(target=interrupt, args=(home, now, case, jobs[:3]))
    child.start()
    child.join(15)
    if child.is_alive():
        child.terminate()
        child.join()
    check(child.exitcode == 73)
    check("lease" not in job("claim", job_id=jobs[3], worker="extra"))
    now += timedelta(seconds=61)
    states = [item["state"] for item in job("list")["jobs"][:3]]
    check(states == ["queued", "unknown", "unknown"])
    check(job("reconcile", job_id=jobs[1])["state"] == "queued")
    check(job("reconcile", job_id=jobs[2])["result"]["advantage"] == "38")
    wave([(jobs[0], 0), (jobs[1], 1)])
    for start in range(3, 27, 3):
        wave([(jobs[i], i) for i in range(start, start + 3)])
    initial = job("list")["jobs"]
    check(len(initial) == 27 and all(item["state"] == "completed" for item in initial))
    check([item["attempt"] for item in initial] == [2, 2] + [1] * 25)
    print("27 lots completed. Two leases renewed, one receipt recovered, fourth slot refused.")

    revised = submit(7, 45, jobs[7])
    wave([(revised, 45)])
    check(job("status", job_id=revised)["result"]["choice"] == "now")
    final = job("list")["jobs"]
    check(final[7]["state"] == "superseded")
    check(all(final[i] == initial[i] for i in range(27) if i != 7))
    with ledger(home) as store:
        check(store.db.execute("SELECT COUNT(*) FROM job_receipts").fetchone()[0] == 28)
        check(store.db.execute("SELECT COUNT(*) FROM process_receipts").fetchone()[0] == 27)
        check(store.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
        check(not store.db.execute("PRAGMA foreign_key_check").fetchall())
    print("One lot revised, 26 unchanged. 28 local receipts. No provider calls.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(folder)
