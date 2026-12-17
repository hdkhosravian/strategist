"""Run up to three approved deterministic checks using fresh, fixed subprocesses."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

from . import jobs, provider_sim, roles
from .policy import key, require_save, timestamp, unique_pairs

SCHEMA = (
    """CREATE TABLE process_receipts (
        job_id TEXT PRIMARY KEY REFERENCES job_receipts(job_id) ON DELETE CASCADE,
        wave TEXT NOT NULL, pid INTEGER NOT NULL, started TEXT NOT NULL, finished TEXT NOT NULL,
        output_sha256 TEXT NOT NULL
    )""",
    "PRAGMA user_version=14",
)

WORKER = Path(__file__).with_name("local_worker.py").resolve()


def _start(directory):
    return subprocess.Popen([sys.executable, "-ISB", str(WORKER)], cwd=directory,
                            env={"LANG": "C.UTF-8"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, close_fds=True)


def _exchange(child, request):
    try:
        raw = child.communicate(json.dumps(request).encode(), timeout=12)[0]
        if child.returncode == 0:
            return json.loads(raw, object_pairs_hook=unique_pairs)
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
        child.kill()
        child.wait()
    return None


def _finish(store, case_id, wave_id, ticket, output):
    # No public JSON operation accepts a process receipt. Bind the response to
    # the process we started and recheck all permissions under the writer lock.
    db = store.db
    job_id, lease, request, pid, started = ticket
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = timestamp(store.clock().isoformat())
        jobs.refresh(db, now)
        case = store._case(case_id)
        row = jobs._get(db, case, job_id)
        if row["state"] != "dispatching" or row["lease"] != lease:
            return
        try:
            expected = roles.calculate(row["role"], request["payload"])
            if (not started <= now or not isinstance(output, dict)
                    or output.keys() != {"pid", "route", "nonce", "digest", "result"}
                    or output["pid"] != pid or output["route"] != roles.ROUTE
                    or output["nonce"] != request["nonce"] or output["digest"] != row["digest"]
                    or roles.validate(row["role"], output["result"]) != expected):
                raise ValueError("Invalid process reply")
        except (ValueError, TypeError, OverflowError):
            jobs._transition(db, job_id, now, "failed", "invalid_process_reply")
            return
        jobs._deliver(db, row, now, worker=row["worker"], lease=lease, payload=request["payload"])
        receipt = jobs._receipt(db, row)
        if receipt:
            digest = sha256(receipt["response"].encode()).hexdigest()
            db.execute("INSERT INTO process_receipts VALUES(?,?,?,?,?,?)",
                       (job_id, wave_id, pid, started, now, digest))
            jobs._reconcile(db, row, now)


def _stop(child):
    if child.poll() is None:
        child.kill()
    child.wait()


def run(store, *, case_id, if_version, assignments, save_local):
    from .store import _extend
    require_save(save_local)
    key(case_id, "case_id")
    if (type(if_version) is not int or not isinstance(assignments, list)
            or not 1 <= len(assignments) <= jobs.SLOTS):
        raise ValueError("Submit one to three approved local assignments")
    seen = set()
    for item in assignments:
        if (not isinstance(item, dict) or item.keys() != {"job_id", "payload"}
                or key(item["job_id"], "job_id") in seen):
            raise ValueError("Use distinct task handles and their bound inputs")
        seen.add(item["job_id"])
    db, wave_id = store.db, uuid4().hex
    with db:
        db.execute("BEGIN IMMEDIATE")
        case = store._case(case_id)
        if case["version"] != if_version:
            raise ValueError("Stale case version")
        _extend(db, 14, True)
        now = timestamp(store.clock().isoformat())
        jobs.refresh(db, now)
        provider_sim.refresh(db, now)
        tickets = []
        for item in assignments:
            row = jobs._get(db, case, item["job_id"])
            if row["version"] != if_version:
                raise ValueError("Obsolete job")
            jobs._check_input(row, item["payload"])
            worker = uuid4().hex
            lease = jobs._claim(db, row, now, worker=worker).get("lease")
            if not lease:
                continue
            row = jobs._get(db, case, row["id"])
            jobs._dispatch(db, row, now, worker=worker, lease=lease, payload=item["payload"])
            request = dict(role=row["role"], payload=item["payload"], nonce=uuid4().hex)
            tickets.append((row["id"], lease, request))

    # Start all children before giving any of them their private input. Only
    # the parent can reconcile. A crash leaves the ordinary fenced attempts.
    with ExitStack() as stack:
        children = []
        for job_id, lease, request in tickets:
            directory = stack.enter_context(tempfile.TemporaryDirectory())
            started = timestamp(store.clock().isoformat())
            try:
                child = stack.enter_context(_start(directory))
            except OSError:
                _finish(store, case_id, wave_id, (job_id, lease, request, None, started), None)
                continue
            stack.callback(_stop, child)
            children.append((child, (job_id, lease, request, child.pid, started)))
        with ThreadPoolExecutor(max_workers=jobs.SLOTS) as pool:
            replies = [(ticket, pool.submit(_exchange, child, ticket[2])) for child, ticket in children]
            for ticket, future in replies:
                _finish(store, case_id, wave_id, ticket, future.result())

    # Snapshot all outcomes together. Never present a prior receipt as new work.
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = timestamp(store.clock().isoformat())
        jobs.refresh(db, now)
        case = store._case(case_id)
        rows = [jobs.handle(db, case, now, action="status", job_id=item["job_id"])
                for item in assignments]
        return dict(wave=wave_id, jobs=rows, provider_calls=0, independent_review=False)
