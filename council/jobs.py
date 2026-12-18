"""Local work queue. Every operation runs under Ledger's BEGIN IMMEDIATE."""
from datetime import datetime, timedelta
from hashlib import sha256
import json
from uuid import uuid4

from . import roles
from .policy import key, require_save, timestamp, unique_pairs

SLOTS = 3
ACTIVE = ("leased", "dispatching", "acknowledged", "unknown")
SCHEMA = (
    """CREATE TABLE jobs (
        id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, purpose TEXT NOT NULL, task TEXT NOT NULL,
        role TEXT NOT NULL, route TEXT NOT NULL, digest TEXT NOT NULL,
        replaces TEXT NOT NULL, created TEXT NOT NULL, deadline TEXT NOT NULL,
        state TEXT NOT NULL, reason TEXT, attempt INTEGER NOT NULL DEFAULT 0,
        worker TEXT, lease TEXT, lease_until TEXT,
        UNIQUE(case_id,version,task,replaces)
    )""",
    "CREATE INDEX job_states ON jobs(state,lease_until)",
    """CREATE TABLE job_events (
        seq INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
        at TEXT NOT NULL, attempt INTEGER NOT NULL, worker TEXT, state TEXT NOT NULL, reason TEXT
    )""",
    "CREATE INDEX events_by_job ON job_events(job_id,seq)",
    """CREATE TABLE job_receipts (
        job_id TEXT PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
        attempt INTEGER NOT NULL, worker TEXT NOT NULL, lease TEXT NOT NULL,
        role TEXT NOT NULL, route TEXT NOT NULL, digest TEXT NOT NULL,
        at TEXT NOT NULL, response TEXT NOT NULL
    )""",
    "PRAGMA user_version=4",
)


def _after(now, seconds):
    return (datetime.fromisoformat(now) + timedelta(seconds=seconds)).isoformat(timespec="microseconds")


def _get(db, case, job_id):
    row = db.execute("SELECT * FROM jobs WHERE id=? AND case_id=?",
                     (key(job_id, "job_id"), case["id"])).fetchone()
    if not row:
        raise ValueError("Unknown job for this case")
    return row


def _transition(db, job_id, now, state, reason=None):
    db.execute("UPDATE jobs SET state=?,reason=? WHERE id=?", (state, reason, job_id))
    db.execute("""INSERT INTO job_events(job_id,at,attempt,worker,state,reason)
                  SELECT id,?,attempt,worker,state,reason FROM jobs WHERE id=?""", (now, job_id))
    if state in ("expired", "dispatching", "cancelled", "completed", "failed", "superseded", "quarantined") or reason == "cancelled":
        from .revocations import remember
        case_id = db.execute("SELECT case_id FROM jobs WHERE id=?", (job_id,)).fetchone()[0]
        remember(db, "job-fence", case_id, job_id, now, None)
    if state == "queued":
        db.execute("UPDATE jobs SET worker=NULL,lease_until=NULL WHERE id=?", (job_id,))
    if state not in ACTIVE:
        db.execute("UPDATE jobs SET lease=NULL WHERE id=?", (job_id,))


def refresh(db, now):
    # Include other cases because their leases consume the same three slots.
    rows = db.execute("""SELECT j.*, c.version AS current_version
        FROM jobs j JOIN cases c ON c.id=j.case_id
        WHERE (j.state IN ('queued','leased','dispatching','acknowledged','unknown')
               AND (j.deadline<=? OR j.lease_until<=? OR j.version!=c.version))
           OR (j.state='completed' AND j.version!=c.version)""", (now, now)).fetchall()
    for row in rows:
        state = row["state"]
        reason = "stale" if row["version"] != row["current_version"] else (
            "expired" if row["deadline"] <= now else "lease_lost")
        if state == "completed":
            target = "quarantined"
        elif state in ("queued", "leased"):
            target = "queued" if reason == "lease_lost" else reason
        elif state == "unknown" and (row["reason"] != "lease_lost" or reason == "lease_lost"):
            continue
        else:
            target = "unknown"
        _transition(db, row["id"], now, target, reason)


def _enqueue(db, case, now, *, if_version, role, task, payload, save_local=False, replaces=None):
    require_save(save_local)
    key(task, "task")
    if type(if_version) is not int or if_version != case["version"]:
        raise ValueError("Stale case version")
    digest = roles.digest(role, payload)
    previous = "" if replaces is None else key(replaces, "replaces")
    existing = db.execute("SELECT * FROM jobs WHERE case_id=? AND version=? AND task=? AND replaces=?",
                          (case["id"], if_version, task, previous)).fetchone()
    if existing:
        if (existing["role"], existing["digest"]) != (role, digest):
            raise ValueError("Explicitly replace the current job to change a task")
        return existing
    if previous:
        old = _get(db, case, previous)
        if (old["task"] != task or old["version"] != if_version
                or old["state"] in (*ACTIVE, "superseded")):
            raise ValueError("Resolve the current task before replacing it")
        _transition(db, previous, now, "superseded")
    job_id = uuid4().hex
    db.execute("""INSERT INTO jobs(id,case_id,version,purpose,task,role,route,digest,
                                   replaces,created,deadline,state)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,'queued')""",
               (job_id, case["id"], if_version, case["purpose"], task, role, roles.ROUTE,
                digest, previous, now, _after(now, 1200)))
    _transition(db, job_id, now, "queued")
    return _get(db, case, job_id)


def at_capacity(db):
    count = db.execute("SELECT count(*) FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchone()[0]
    if db.execute("PRAGMA user_version").fetchone()[0] >= 5:
        count += db.execute("""SELECT count(*) FROM simulation_tasks
            WHERE state IN ('reserved','unknown')""").fetchone()[0]
    return count >= SLOTS


def _claim(db, row, now, *, worker):
    key(worker, "worker")
    if row["state"] != "queued":
        return {}
    if now < row["created"]:
        raise ValueError("Clock precedes enqueue")
    if at_capacity(db):
        return {}
    token = uuid4().hex
    db.execute("UPDATE jobs SET attempt=attempt+1,worker=?,lease=?,lease_until=? WHERE id=?",
               (worker, token, min(row["deadline"], _after(now, 60)), row["id"]))
    _transition(db, row["id"], now, "leased")
    return {"lease": token}


def _cancel(db, row, now):
    if row["state"] in ("queued", "leased"):
        _transition(db, row["id"], now, "cancelled")
    elif row["state"] in ACTIVE and row["reason"] != "cancelled":
        _transition(db, row["id"], now, "unknown", "cancelled")
    return {}


def _authorize(row, worker, lease, states):
    if (row["state"] not in states or row["worker"] != worker
            or row["lease"] != lease or row["route"] != roles.ROUTE):
        raise ValueError("Inactive attempt or mismatched worker")


def _check_input(row, payload):
    if roles.digest(row["role"], payload) != row["digest"]:
        raise ValueError("Job input changed")


def _dispatch(db, row, now, *, worker, lease, payload):
    _authorize(row, worker, lease, ("leased",))
    issued = db.execute("""SELECT at FROM job_events WHERE job_id=? AND attempt=?
                           AND state='leased'""", (row["id"], row["attempt"])).fetchone()
    if not issued or not row["created"] <= issued[0] <= now < row["lease_until"]:
        raise ValueError("Invalid lease chronology")
    _check_input(row, payload)
    _transition(db, row["id"], now, "dispatching")
    return {}


def _ack(db, row, now, *, worker, lease):
    _authorize(row, worker, lease, ("dispatching", "acknowledged"))
    if row["state"] == "dispatching":
        _transition(db, row["id"], now, "acknowledged")
    return {}


def _receipt(db, row):
    return db.execute("SELECT * FROM job_receipts WHERE job_id=?", (row["id"],)).fetchone()


def _deliver(db, row, now, *, worker, lease, payload):
    _authorize(row, worker, lease, ("dispatching", "acknowledged"))
    _check_input(row, payload)
    if _receipt(db, row):
        return {}
    # Only pure local functions are safe here. The calculation and durable
    # receipt share a transaction. No payment or external I/O can escape it.
    try:
        result = roles.calculate(row["role"], payload)
        response = json.dumps(result, sort_keys=True, allow_nan=False)
    except (ValueError, TypeError, OverflowError):
        _transition(db, row["id"], now, "failed", "invalid_calculation")
        return {}
    db.execute("""INSERT INTO job_receipts(job_id,attempt,worker,lease,role,route,digest,at,response)
                  VALUES(?,?,?,?,?,?,?,?,?)""",
               (row["id"], row["attempt"], worker, lease, row["role"], row["route"],
                row["digest"], now, response))
    return {}


def _verified(db, row, receipt, now):
    history = db.execute("""SELECT at,state FROM job_events WHERE job_id=? AND attempt=?
                            ORDER BY seq""", (row["id"], row["attempt"])).fetchall()
    times = [entry["at"] for entry in history]
    if (not receipt or len(times) < 2 or times != sorted(times)
            or [e["state"] for e in history[:2]] != ["leased", "dispatching"]
            or not row["created"] <= times[0] <= times[1] <= receipt["at"] <= now
            or times[-1] > now or receipt["at"] >= row["deadline"]
            or (row["state"] == "completed" and
                (history[-1]["state"] != "completed" or receipt["at"] > times[-1]))
            or receipt["route"] != roles.ROUTE
            or any(receipt[k] != row[k] for k in ("attempt", "worker", "role", "route", "digest"))
            or (row["lease"] is not None and receipt["lease"] != row["lease"])
            or not row["created"] <= receipt["at"] < row["lease_until"]):
        raise ValueError("Mismatched local receipt")
    return roles.validate(row["role"], json.loads(receipt["response"], object_pairs_hook=unique_pairs))


def _reconcile(db, row, now):
    if row["state"] not in ("dispatching", "acknowledged", "unknown"):
        return {}
    receipt = _receipt(db, row)
    reason = row["reason"]
    blocked = reason in ("cancelled", "stale", "expired")
    if receipt:
        try:
            checked = _verified(db, row, receipt, now)
        except (ValueError, TypeError):
            _transition(db, row["id"], now, "quarantined", "invalid_receipt")
        else:
            if checked.get("floor_status") == "incomplete" and not blocked:
                _transition(db, row["id"], now, "quarantined", "incomplete_schedule")
            elif blocked:
                _transition(db, row["id"], now, "quarantined", reason)
            else:
                _transition(db, row["id"], now, "completed")
    elif row["state"] == "unknown":
        # The writer lock excludes concurrent delivery. Invalidate the token
        # before requeueing. A remote provider would need its own lookup here.
        _transition(db, row["id"], now, reason if blocked else "queued", "no_receipt")
    return {}


def _summary(row):
    public = {k: row[k] for k in row.keys() if k not in ("id", "lease")}
    return dict(public, job_id=row["id"])


class RefusedJob(ValueError):
    """Raise after durable recovery of expired attempts."""


def handle(db, case, now, *, action, job_id=None, **args):
    if db.execute("PRAGMA user_version").fetchone()[0] == 3:
        if action == "list" and job_id is None and not args:
            return {"jobs": []}
        if action != "enqueue":
            raise ValueError("No jobs in this journal")
        for sql in SCHEMA:
            db.execute(sql)
        # Failure must roll back even the schema change on first use.
    return _apply(db, case, now, action, job_id, args)


def recoverable(db, operation, *params):
    # A refused operation must not undo an observed timeout. Preserve the
    # sweep, but roll back any tentative replacement or other caller changes.
    db.execute("SAVEPOINT job_request")
    try:
        result = operation(*params)
    except (ValueError, TypeError) as exc:
        db.execute("ROLLBACK TO job_request")
        result = RefusedJob(str(exc) if isinstance(exc, ValueError) else "Invalid job fields")
    db.execute("RELEASE job_request")
    return result


def _apply(db, case, now, action, job_id, args):
    extra = {}
    if action == "list" and job_id is None and not args:
        rows = db.execute("SELECT * FROM jobs WHERE case_id=? ORDER BY rowid", (case["id"],))
        return {"jobs": [_summary(row) for row in rows]}
    if action == "enqueue" and job_id is None:
        row = _enqueue(db, case, now, **args)
    else:
        row = _get(db, case, job_id)
        handlers = {"claim": _claim, "cancel": _cancel, "dispatch": _dispatch,
                    "ack": _ack, "deliver": _deliver, "reconcile": _reconcile}
        if action in handlers:
            extra = handlers[action](db, row, now, **args)
            row = _get(db, case, job_id)
        elif action != "status" or args:
            raise ValueError("Invalid job operation")
    events = db.execute("""SELECT at,attempt,worker,state,reason FROM job_events
                           WHERE job_id=? ORDER BY seq""", (row["id"],))
    receipt = _receipt(db, row)
    extra["receipt"] = receipt is not None
    if row["state"] == "completed":
        verified = _verified(db, row, receipt, now)
        if verified.get("floor_status") == "incomplete":
            _transition(db, row["id"], now, "quarantined", "incomplete_schedule")
            return _apply(db, case, now, "status", job_id, {})
        extra["result"] = verified
        if db.execute("PRAGMA user_version").fetchone()[0] >= 14:
            process = db.execute("SELECT * FROM process_receipts WHERE job_id=?", (row["id"],)).fetchone()
            if process:
                dispatch = db.execute("""SELECT at FROM job_events WHERE job_id=? AND attempt=?
                    AND state='dispatching'""", (row["id"], row["attempt"])).fetchone()
                if (not dispatch or type(process["pid"]) is not int or process["pid"] <= 0
                        or not row["created"] <= dispatch[0] <= timestamp(process["started"])
                        <= process["finished"] == receipt["at"] <= now
                        or sha256(receipt["response"].encode()).hexdigest() != process["output_sha256"]):
                    raise ValueError("Local process receipt changed")
                extra["process"] = dict(process)
    return dict(_summary(row), events=[dict(event) for event in events], **extra)
