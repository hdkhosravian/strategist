"""One owner's offline provider rehearsal. All writes use the journal writer lock."""
from hashlib import sha256
import json
import re
from uuid import uuid4

from . import hermes_adapter as adapter
from . import brief, jobs, replies
from .policy import key, require_save

SCHEMA = (
    """CREATE TABLE simulation_runs (
        id TEXT PRIMARY KEY, started TEXT NOT NULL, deadline TEXT NOT NULL,
        call_limit INTEGER NOT NULL, credit_limit INTEGER NOT NULL,
        spent_calls INTEGER NOT NULL DEFAULT 0, spent_credits INTEGER NOT NULL DEFAULT 0,
        state TEXT NOT NULL
    )""",
    """CREATE TABLE simulation_tasks (
        id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES simulation_runs(id),
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, task TEXT NOT NULL, route TEXT NOT NULL,
        digest TEXT NOT NULL, max_calls INTEGER NOT NULL, max_credits INTEGER NOT NULL,
        state TEXT NOT NULL, reason TEXT, created TEXT NOT NULL,
        UNIQUE(run_id,case_id,version,task)
    )""",
    "CREATE INDEX simulation_states ON simulation_tasks(state,run_id)",
    "PRAGMA user_version=5",
)


def refresh(db, now):
    expired = db.execute("UPDATE simulation_runs SET state='expired' WHERE state='open' AND deadline<=?", (now,))
    if expired.rowcount:
        from .revocations import remember
        remember(db, "provider-boundary", None, None, now, None)
    db.execute("""UPDATE simulation_tasks SET reason='stale',
        state=CASE WHEN state='unknown' THEN state ELSE 'quarantined' END
        WHERE state IN ('unknown','simulated') AND reason IS NULL
        AND version!=(SELECT version FROM cases WHERE id=case_id)""")
    db.execute("""UPDATE simulation_tasks SET reason=(SELECT state FROM simulation_runs WHERE id=run_id)
        WHERE state='unknown' AND reason IS NULL AND
        run_id IN (SELECT id FROM simulation_runs WHERE state!='open')""")
    db.execute("""UPDATE simulation_tasks SET state='cancelled',reason='stale'
        WHERE state IN ('queued','reserved') AND version!=(SELECT version FROM cases WHERE id=case_id)""")
    db.execute("""UPDATE simulation_tasks SET state='cancelled',
        reason=(SELECT state FROM simulation_runs WHERE id=run_id)
        WHERE state IN ('queued','reserved') AND
        run_id IN (SELECT id FROM simulation_runs WHERE state!='open')""")


def _run(db, run_id):
    run = db.execute("SELECT * FROM simulation_runs WHERE id=?", (key(run_id, "run_id"),)).fetchone()
    if not run:
        raise ValueError("Unknown simulation run")
    return run


def _budget(db, run):
    calls, credits = db.execute("""SELECT coalesce(sum(max_calls),0),coalesce(sum(max_credits),0)
        FROM simulation_tasks WHERE run_id=? AND state IN ('reserved','unknown')""", (run["id"],)).fetchone()
    lost_calls, lost_credits = 0, 0
    if db.execute("PRAGMA user_version").fetchone()[0] >= 6:
        lost_calls, lost_credits = db.execute(
            "SELECT calls,credits FROM simulation_forfeits WHERE run_id=?", (run["id"],)
        ).fetchone() or (0, 0)
    return dict(run, reserved_calls=calls, reserved_credits=credits,
                forfeited_calls=lost_calls, forfeited_credits=lost_credits,
                available_calls=run["call_limit"] - run["spent_calls"] - calls - lost_calls,
                available_credits=run["credit_limit"] - run["spent_credits"] - credits - lost_credits)


def _start(db, now, run_id, *, call_limit, credit_limit, seconds, confirm, save_local=False):
    require_save(save_local)
    key(run_id, "run_id")
    if confirm != "simulate-only":
        raise ValueError("Confirm simulate-only")
    for value, maximum in ((call_limit, 12), (credit_limit, 10**9), (seconds, 1200)):
        if type(value) is not int or not 1 <= value <= maximum:
            raise ValueError("Provide bounded positive integer limits")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version == 3:
        for statement in jobs.SCHEMA:
            db.execute(statement)
    if version < 5:
        for statement in SCHEMA:
            db.execute(statement)
    previous = db.execute("SELECT * FROM simulation_runs WHERE id=?", (run_id,)).fetchone()
    if previous:
        if (previous["call_limit"], previous["credit_limit"], previous["deadline"]) != (
                call_limit, credit_limit, jobs._after(previous["started"], seconds)):
            raise ValueError("A repeated start cannot change limits")
        return
    if (db.execute("SELECT 1 FROM simulation_runs WHERE state='open'").fetchone()
            or db.execute("SELECT 1 FROM simulation_tasks WHERE state='unknown'").fetchone()):
        raise ValueError("Close the current run and resolve outstanding dispatches first")
    db.execute("""INSERT INTO simulation_runs(id,started,deadline,call_limit,credit_limit,state)
        VALUES(?,?,?,?,?,'open')""", (run_id, now, jobs._after(now, seconds), call_limit, credit_limit))


def _reserve(db, run, now, *, case_id, if_version, task, route, digest, save_local=False):
    require_save(save_local)
    key(task, "task")
    if key(route, "route") not in adapter.ROUTES:
        raise ValueError("Unknown or unmetered route. Cannot guarantee a ceiling")
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Supply the SHA-256 digest of a synthetic brief")
    case = db.execute("SELECT version FROM cases WHERE id=?", (key(case_id, "case_id"),)).fetchone()
    if not case or type(if_version) is not int or if_version != case["version"]:
        raise ValueError("Unknown case or stale version")
    if run["state"] != "open" or now < run["started"]:
        raise ValueError("Run is not active")
    row = db.execute("""SELECT * FROM simulation_tasks
        WHERE run_id=? AND case_id=? AND version=? AND task=?""",
        (run["id"], case_id, if_version, task)).fetchone()
    if row:
        if row["route"] != route or row["digest"] != digest:
            raise ValueError("Attempt to change a bound simulation task")
        task_id = row["id"]
        if row["state"] != "queued":
            return task_id
    else:
        task_id = uuid4().hex
        calls, price = adapter.ROUTES[route]
        db.execute("""INSERT INTO simulation_tasks
            (id,run_id,case_id,version,task,route,digest,max_calls,max_credits,state,created)
            VALUES(?,?,?,?,?,?,?,?,?,'queued',?)""",
            (task_id, run["id"], case_id, if_version, task, route, digest, calls, calls * price, now))
    budget = _budget(db, run)
    calls, price = adapter.ROUTES[route]
    if calls > budget["available_calls"] or calls * price > budget["available_credits"]:
        reason = "budget"
    elif jobs.at_capacity(db):
        reason = "capacity"
    else:
        reason = None
    db.execute("UPDATE simulation_tasks SET state=?,reason=? WHERE id=?",
               ("queued" if reason else "reserved", reason, task_id))
    return task_id


def _task(db, run_id, *, case_id, task_id):
    row = db.execute("SELECT * FROM simulation_tasks WHERE run_id=? AND case_id=? AND id=?",
                     (run_id, key(case_id, "case_id"), key(task_id, "task_id"))).fetchone()
    if not row:
        raise ValueError("Unknown simulation task")
    return row


def forget(db, case_id):
    # Deletion fences this offline fixture permanently. Burn the full bound,
    # without retaining an alias, digest or unverified billing assertion.
    db.execute("""INSERT INTO simulation_forfeits(run_id,calls,credits)
        SELECT run_id,sum(max_calls),sum(max_credits) FROM simulation_tasks
        WHERE case_id=? AND state='unknown' GROUP BY run_id
        ON CONFLICT(run_id) DO UPDATE SET calls=calls+excluded.calls,credits=credits+excluded.credits""",
        (case_id,))


def _settle(db, row, now):
    if row["state"] != "unknown":
        return
    receipt = adapter.lookup(db, row, now)
    if receipt is None:
        return
    db.execute("""UPDATE simulation_runs SET spent_calls=spent_calls+?,spent_credits=spent_credits+?
                  WHERE id=?""", (receipt["calls"], receipt["credits"], row["run_id"]))
    db.execute("UPDATE simulation_attempts SET settled=? WHERE id=?", (now, receipt["attempt_id"]))
    if row["reason"]:
        state, reason = "quarantined", row["reason"]
    elif receipt["outcome"] == "missing":
        state, reason = "queued", "confirmed_missing"
    elif receipt["outcome"] == "charged_no_reply":
        state, reason = "incomplete", "charged_no_reply"
    else:
        state, reason = "simulated", None
    db.execute("UPDATE simulation_tasks SET state=?,reason=? WHERE id=?", (state, reason, row["id"]))


def _preview(store, run_id, now, *, case_id, task, selection):
    """Rebuild from the current journal snapshot under the same writer lock."""
    key(task, "task")
    if not isinstance(selection, dict) or selection.keys() - {
            "question", "note_ids", "expires_at", "mechanisms"}:
        raise ValueError("Provide the original review selection")
    view = store._view("recall", now, case_id=case_id, mechanisms=selection.get("mechanisms"))
    preview = brief.project(view, question=selection.get("question"), note_ids=selection.get("note_ids"),
                            expires_at=selection.get("expires_at"), provider=adapter.REVIEWED,
                            model="reviewer")
    # Domain separation prevents a review rehearsal authorizing a real advise request.
    binding = ["provider_sim", run_id, task, preview["digest"]]
    digest = sha256(json.dumps(binding).encode("ascii")).hexdigest()
    return dict(preview, simulation=True, run_id=run_id, task=task, digest=digest)


def _verify_selection(store, row, now, selection):
    current = _preview(store, row["run_id"], now, case_id=row["case_id"],
                       task=row["task"], selection=selection)
    if current["digest"] != row["digest"]:
        raise ValueError("Selection changed. Review again")


def _operate(store, run_id, now, action, *, case_id, task_id, selection=None, **args):
    db = store.db
    row = _task(db, run_id, case_id=case_id, task_id=task_id)
    reviewed = row["route"] == adapter.REVIEWED
    if selection is not None and (not reviewed or action not in ("dispatch", "reconcile")):
        raise ValueError("Unexpected selection")
    if action == "dispatch":
        if reviewed:
            try:
                _verify_selection(store, row, now, selection)
            except brief.UnavailableSelection as exc:
                if (row["state"] != "reserved" or args.get("confirm") != "simulate-dispatch"
                        or args.get("route") != row["route"] or args.get("digest") != row["digest"]):
                    raise
                # Commit the refusal before reporting it. A backward clock
                # adjustment must not revive this pre-dispatch reservation.
                db.execute("""UPDATE simulation_tasks SET state='cancelled',reason='permission_changed'
                              WHERE id=?""", (task_id,))
                return jobs.RefusedJob(str(exc))
        adapter.dispatch(db, row, now, **args)
    elif action in ("ack", "publish"):
        return task_id, adapter.observe(db, row, now, acknowledgement=action == "ack", **args)
    elif args or action not in ("status", "reconcile", "cancel"):
        raise ValueError("Invalid simulation task request")
    elif action == "reconcile":
        if reviewed and row["state"] == "unknown" and not row["reason"]:
            try:
                _verify_selection(store, row, now, selection)
            except ValueError:
                db.execute("UPDATE simulation_tasks SET reason='permission_changed' WHERE id=?", (task_id,))
                row = _task(db, run_id, case_id=case_id, task_id=task_id)
        _settle(db, row, now)
    elif action == "cancel":
        if row["state"] in ("queued", "reserved"):
            db.execute("UPDATE simulation_tasks SET state='cancelled',reason='cancelled' WHERE id=?",
                       (task_id,))
        elif row["state"] == "unknown" and not row["reason"]:
            db.execute("UPDATE simulation_tasks SET reason='cancelled' WHERE id=?", (task_id,))
    return task_id


def pending(db, case_id):
    """Recover handles after a crash, including blocked work on a closed run."""
    items = []
    if db.execute("PRAGMA user_version").fetchone()[0] >= 5:
        rows = db.execute("""SELECT id,run_id,version,state,reason FROM simulation_tasks
            WHERE case_id=? AND state IN ('queued','reserved','unknown') ORDER BY rowid""",
            (case_id,))
        for row in rows:
            item = dict(row)
            item["task_id"] = item.pop("id")
            attempt = adapter.latest(db, row)
            if attempt:
                item["attempt_id" if row["state"] == "unknown" else "retry_of"] = attempt["id"]
            items.append(item)
    return {"simulation": True, "pending": items}


def _inspect(db, run_id, now, *, case_id, task_id, cash, reply, envelope="reduced"):
    row = _task(db, run_id, case_id=case_id, task_id=task_id)
    if envelope == "hermes-v1.0.4":
        reply = adapter.child_fixture(reply, row["route"])
    elif envelope != "reduced":
        raise ValueError("Unknown reply envelope")
    return replies.inspect(db, row, now, cash=cash, reply=reply)


def handle(store, now, *, action, run_id, **args):
    db = store.db
    task_id = check = None
    if action == "start":
        _start(db, now, run_id, **args)
    else:
        if db.execute("PRAGMA user_version").fetchone()[0] < 5:
            raise ValueError("Start a simulation first")
        run = _run(db, run_id)
        if action == "preview":
            if run["state"] != "open" or now < run["started"]:
                raise ValueError("Run is not active")
            return _preview(store, run_id, now, **args)
        if action == "reserve":
            task_id = _reserve(db, run, now, **args)
        elif action == "check_reply":
            check = _inspect(db, run_id, now, **args)
            task_id = args["task_id"]
        elif action == "stop" and not args:
            db.execute("UPDATE simulation_runs SET state='stopped' WHERE id=? AND state='open'", (run_id,))
            refresh(db, now)
        elif action != "status" or args:
            task_id = _operate(store, run_id, now, action, **args)
            if action in ("ack", "publish"):
                task_id, observation = task_id
            if isinstance(task_id, jobs.RefusedJob):
                from .revocations import remember
                remember(db, "provider-boundary", None, None, now, None)
                return task_id
    if action in ("dispatch", "stop", "cancel", "reconcile"):
        from .revocations import remember
        remember(db, "provider-boundary", None, None, now, None)
    result = {"simulation": True, "budget": _budget(db, _run(db, run_id))}
    if action in ("ack", "publish"):
        result["observation"] = observation
    if check:
        result["check"] = check
    if task_id:
        row = _task(db, run_id, case_id=args["case_id"], task_id=task_id)
        result["task"] = dict(row)
        result["independent_review"] = "missing"
        attempt = adapter.latest(db, row)
        if attempt:
            result["attempt"] = {field: attempt[field] for field in
                                 ("id", "previous", "sent", "acknowledged", "settled")}
    return result
