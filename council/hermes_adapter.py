"""Offline provider double for PR 06. No Hermes imports, network, or inference.

The provider's synthetic status register is separate from controller intent.
Only a published, identity-matched terminal record can settle a dispatch.
"""
from uuid import uuid4

from .policy import key

REVIEWED = "sim-reviewed"
ROUTES = {"sim-single": (1, 30), "sim-retry": (2, 20), REVIEWED: (1, 30)}
SCENARIOS = {"delivered": 1, "retried": 2, "missing": 0, "charged_no_reply": 1}

SCHEMA = (
    """CREATE TABLE simulation_attempts (
        id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES simulation_tasks(id) ON DELETE CASCADE,
        previous TEXT NOT NULL, scenario TEXT NOT NULL, sent TEXT NOT NULL,
        acknowledged TEXT, settled TEXT, UNIQUE(task_id,previous)
    )""",
    """CREATE TABLE simulation_receipts (
        attempt_id TEXT PRIMARY KEY REFERENCES simulation_attempts(id) ON DELETE CASCADE,
        task_id TEXT NOT NULL, route TEXT NOT NULL, digest TEXT NOT NULL, observed TEXT NOT NULL,
        outcome TEXT NOT NULL, calls INTEGER NOT NULL, credits INTEGER NOT NULL
    )""",
    """CREATE TABLE simulation_forfeits (
        run_id TEXT PRIMARY KEY REFERENCES simulation_runs(id),
        calls INTEGER NOT NULL, credits INTEGER NOT NULL
    )""",
    "PRAGMA user_version=6",
)


def latest(db, task):
    if db.execute("PRAGMA user_version").fetchone()[0] < 6:
        return None
    return db.execute("""SELECT * FROM simulation_attempts WHERE task_id=?
        ORDER BY rowid DESC LIMIT 1""", (task["id"],)).fetchone()


def _usage(task, scenario):
    bound, price = ROUTES[task["route"]]
    if scenario not in SCENARIOS or SCENARIOS[scenario] > bound:
        raise ValueError("Unsupported fixture for this route")
    if (task["max_calls"], task["max_credits"]) != (bound, bound * price):
        raise ValueError("Route quote changed")
    calls = SCENARIOS[scenario]
    return calls, calls * price


def dispatch(db, task, now, *, route, digest, confirm, scenario, retry_of=None):
    if (confirm != "simulate-dispatch" or route != task["route"] or digest != task["digest"]
            or now < task["created"] or task["state"] != "reserved"):
        raise ValueError("Require active reservation, bound route, digest and confirmation")
    _usage(task, scenario)
    prior = latest(db, task)
    if prior:
        if (retry_of != prior["id"] or not prior["settled"] or prior["scenario"] != "missing"
                or now < prior["settled"]):
            raise ValueError("Retry requires the last confirmed missing attempt")
    elif retry_of is not None:
        raise ValueError("Unexpected retry")
    if db.execute("PRAGMA user_version").fetchone()[0] == 5:
        for statement in SCHEMA:
            db.execute(statement)
    db.execute("""INSERT INTO simulation_attempts(id,task_id,previous,scenario,sent)
                  VALUES(?,?,?,?,?)""", (uuid4().hex, task["id"], retry_of or "", scenario, now))
    db.execute("UPDATE simulation_tasks SET state='unknown',reason=NULL WHERE id=?", (task["id"],))


def observe(db, task, now, *, attempt_id, acknowledgement=False):
    """Advance the test double, even after cancellation. No new dispatch or task data."""
    attempt = latest(db, task)
    if (not attempt or attempt["id"] != key(attempt_id, "attempt_id")
            or now < (attempt["acknowledged"] or attempt["sent"]) or task["state"] != "unknown"):
        raise ValueError("Inactive simulated attempt")
    if db.execute("SELECT 1 FROM simulation_receipts WHERE attempt_id=? AND observed>?",
                  (attempt_id, now)).fetchone():
        raise ValueError("Clock precedes observed receipt")
    if acknowledgement:
        if attempt["acknowledged"]:
            return "duplicate"
        db.execute("""UPDATE simulation_attempts SET acknowledged=?
                      WHERE id=?""", (now, attempt_id))
        return "recorded"
    if db.execute("SELECT 1 FROM simulation_receipts WHERE attempt_id=?", (attempt_id,)).fetchone():
        return "duplicate"
    outcome = attempt["scenario"]
    calls, credits = _usage(task, outcome)
    db.execute("""INSERT INTO simulation_receipts
        (attempt_id,task_id,route,digest,observed,outcome,calls,credits)
        VALUES(?,?,?,?,?,?,?,?)""",
        (attempt_id, task["id"], task["route"], task["digest"], now, outcome, calls, credits))
    return "recorded"


def lookup(db, task, now, *, settled=False):
    attempt = latest(db, task)
    if not attempt or (attempt["settled"] is not None) != settled:
        raise ValueError("Missing attempt or unexpected settlement state")
    receipt = db.execute("SELECT * FROM simulation_receipts WHERE attempt_id=?",
                         (attempt["id"],)).fetchone()
    if any(t and t > now for t in (attempt["sent"], attempt["acknowledged"], attempt["settled"])):
        raise ValueError("Clock precedes simulated attempt history")
    if not receipt:
        return None
    if ((receipt["task_id"], receipt["route"], receipt["digest"], receipt["outcome"])
            != (task["id"], task["route"], task["digest"], attempt["scenario"])
            or not attempt["sent"] <= receipt["observed"] <= now
            or (receipt["calls"], receipt["credits"]) != _usage(task, attempt["scenario"])):
        raise ValueError("Unverified simulated receipt. Reservation retained")
    return receipt


def child_fixture(entry, route):
    """Normalize one pinned Hermes child entry for an offline comparison only.

    Never convert model output into a billing record, status lookup or authorization.
    The actual child builder can mark an invalid or truncated summary completed.
    """
    required = {"task_index", "model", "route", "status", "exit_reason", "truncated",
                "schema_valid", "api_calls", "summary", "tool_trace"}
    optional = {"tokens", "duration_seconds", "cost_usd", "cost_status",
                "_child_role", "_child_cost_usd", "schema_retries"}
    if (not isinstance(entry, dict) or not required <= entry.keys() <= required | optional
            or type(entry["task_index"]) is not int or entry["task_index"] != 0
            or entry["tool_trace"] != [] or entry["model"] != "fixture-v1"
            or entry["route"] != dict(backend="fixture", label=route, provider="simulated",
                                      model="fixture-v1", reasoning_effort=None, service_tier="normal")
            or type(entry.get("schema_retries", 0)) is not int
            or entry.get("schema_retries", 0) not in (0, 1)
            or type(entry["api_calls"]) is not int
            or entry["api_calls"] <= entry.get("schema_retries", 0)):
        return {}
    result = {k: entry[k] for k in ("status", "exit_reason", "truncated", "schema_valid",
                                    "api_calls", "summary")}
    result["route"] = dict(label=route, provider="simulated", model="fixture-v1")
    return result
