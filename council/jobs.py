"""Local work queue. Every operation runs under Ledger's BEGIN IMMEDIATE."""
from datetime import datetime, timedelta
from uuid import uuid4

from . import roles
from .policy import key, require_save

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
    if state not in ACTIVE:
        db.execute("UPDATE jobs SET lease=NULL,lease_until=NULL WHERE id=?", (job_id,))


def _refresh(db, now):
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


def _claim(db, row, now, *, worker):
    key(worker, "worker")
    if row["state"] != "queued":
        return {}
    count = db.execute("SELECT count(*) FROM jobs WHERE state IN (?,?,?,?)", ACTIVE).fetchone()[0]
    if count >= SLOTS:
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


def _summary(row):
    public = {k: row[k] for k in row.keys() if k not in ("id", "lease")}
    return dict(public, job_id=row["id"])


def handle(db, case, now, *, action, job_id=None, **args):
    if db.execute("PRAGMA user_version").fetchone()[0] == 3:
        if action == "list" and job_id is None and not args:
            return {"jobs": []}
        if action != "enqueue":
            raise ValueError("No jobs in this journal")
        for sql in SCHEMA:
            db.execute(sql)
    _refresh(db, now)
    extra = {}
    if action == "list" and job_id is None and not args:
        rows = db.execute("SELECT * FROM jobs WHERE case_id=? ORDER BY rowid", (case["id"],))
        return {"jobs": [_summary(row) for row in rows]}
    if action == "enqueue" and job_id is None:
        row = _enqueue(db, case, now, **args)
    else:
        row = _get(db, case, job_id)
        handlers = {"claim": _claim, "cancel": _cancel}
        if action in handlers:
            extra = handlers[action](db, row, now, **args)
            row = _get(db, case, job_id)
        elif action != "status" or args:
            raise ValueError("Invalid job operation")
    events = db.execute("""SELECT at,attempt,worker,state,reason FROM job_events
                           WHERE job_id=? ORDER BY seq""", (row["id"],))
    return dict(_summary(row), events=[dict(event) for event in events], **extra)
