"""Append-only checks of one declared weekly schedule per case revision."""
from datetime import date
from hashlib import sha256
import json
from secrets import compare_digest, token_hex

from . import review_board, revocations
from .policy import key, require_save, unique_pairs

SCHEMA = (
    """CREATE TABLE weekly_limits (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, owner_digest TEXT NOT NULL,
        PRIMARY KEY(case_id,version)
    )""",
    """CREATE TABLE weekly_checks (
        case_id TEXT NOT NULL, version INTEGER NOT NULL, revision INTEGER NOT NULL,
        recorded TEXT NOT NULL, action TEXT NOT NULL, snapshot TEXT NOT NULL,
        PRIMARY KEY(case_id,version,revision),
        FOREIGN KEY(case_id,version) REFERENCES weekly_limits(case_id,version) ON DELETE CASCADE
    )""",
    "PRAGMA user_version=8",
)


def _minutes(value):
    if type(value) is not int or not 0 <= value <= 7 * 24 * 60:
        raise ValueError("Supply whole minutes within a seven-day week")
    return value


def _schedule(minutes):
    if not isinstance(minutes, dict) or not minutes:
        raise ValueError("Provide the complete weekly schedule")
    previous = None
    for week in sorted(minutes):
        start = date.fromisoformat(week)
        if (start.isoformat() != week or start.weekday() != 0
                or (previous and (start - previous).days != 7)):
            raise ValueError("Use consecutive Monday dates in YYYY-MM-DD format")
        _minutes(minutes[week])
        previous = start


def _check(minutes, limit, authority, limit_revision, revision):
    return dict(minutes=minutes, limit_minutes=limit, authority=authority,
                limit_revision=limit_revision, checked_at_revision=revision,
                over_minutes=max(0, minutes - limit))


def _anchor(version, revision):
    return sha256(f"weekly/{version}/{revision}".encode()).hexdigest()


def protected(db, case_id):
    return db.execute("""SELECT target FROM protection.revocations WHERE case_id=?
        AND action='weekly-check' ORDER BY serial DESC LIMIT 1""", (case_id,)).fetchone()


def _append(db, scope, revision, now, action, weeks):
    db.execute("""INSERT INTO weekly_checks(case_id,version,revision,recorded,action,snapshot)
                  VALUES(?,?,?,?,?,?)""",
               (*scope, revision, now, action, json.dumps(weeks, sort_keys=True)))
    revocations.remember(db, "weekly-check", scope[0], _anchor(scope[1], revision), now, scope[1])


def _result(row):
    weeks = json.loads(row["snapshot"], object_pairs_hook=unique_pairs)
    violations = [week for week, check in weeks.items() if check["over_minutes"]]
    return dict(case_id=row["case_id"], version=row["version"], revision=row["revision"],
                action=row["action"], recorded=row["recorded"], weeks=weeks,
                state="rejected" if violations else "within_limit", violations=violations)


def _digest(token):
    return sha256(key(token, "owner_token").encode("ascii")).hexdigest()


def _open(db, scope, now, *, minutes, limit_minutes, authority, confirm, save_local):
    require_save(save_local)
    if confirm != "set-weekly-limit":
        raise ValueError("Confirm the owner limit")
    _schedule(minutes)
    _minutes(limit_minutes)
    key(authority, "authority")
    token = token_hex(32)
    db.execute("INSERT INTO weekly_limits(case_id,version,owner_digest) VALUES(?,?,?)",
               (*scope, _digest(token)))
    weeks = {w: _check(m, limit_minutes, authority, 1, 1) for w, m in minutes.items()}
    _append(db, scope, 1, now, "open", weeks)
    return {"owner_token": token}


def _propose(weeks, revision, *, minutes):
    _schedule(minutes)
    if minutes.keys() != weeks.keys():
        raise ValueError("A proposal must preserve every week")
    for week, old in weeks.items():
        if old["minutes"] != minutes[week]:
            weeks[week] = _check(minutes[week], old["limit_minutes"], old["authority"],
                                 old["limit_revision"], revision)


def _amend(db, scope, weeks, revision, *, owner_token, confirm, authority, week, limit_minutes):
    expected = db.execute("""SELECT owner_digest FROM weekly_limits
                             WHERE case_id=? AND version=?""", scope).fetchone()[0]
    if confirm != "amend-one-week" or not compare_digest(expected, _digest(owner_token)):
        raise ValueError("Confirm this one-week amendment with the owner token")
    if week not in weeks or key(authority, "authority") == weeks[week]["authority"]:
        raise ValueError("Supply a scheduled week and a changed authority reference")
    weeks[week] = _check(weeks[week]["minutes"], _minutes(limit_minutes),
                         authority, revision, revision)


def _screen(db, case, now, schedule, *, board_id):
    # Read both checks under one journal lock. Never trust a pasted verdict.
    board = review_board.handle(db, case, now, board_id=board_id, action="status")
    payment = board.get("decision", {"state": board["state"]})
    blockers = []
    if schedule["violations"]:
        blockers.append("weekly")
    if payment["state"] != "within_runway":
        blockers.append("payment")
    return dict(simulation=True, independent_review=False, board_id=board_id,
                board_version=board["version"], payment=payment, schedule=schedule,
                blockers=blockers, checked_at=now)


def _resume(db, scope, now, prior, *, from_version, if_revision, save_local, minutes):
    require_save(save_local)
    if (not prior or type(from_version) is not int or type(if_revision) is not int
            or prior["version"] != from_version or prior["revision"] != if_revision
            or now < prior["recorded"]):
        raise ValueError("Confirm the most recent prior schedule")
    weeks = _result(prior)["weeks"]
    revision = if_revision + 1
    _propose(weeks, revision, minutes=minutes)
    db.execute("""INSERT INTO weekly_limits(case_id,version,owner_digest)
                  SELECT case_id,?,owner_digest FROM weekly_limits WHERE case_id=? AND version=?""",
               (scope[1], scope[0], from_version))
    _append(db, scope, revision, now, "resume", weeks)


def handle(db, case, now, *, action, if_version, **args):
    if type(if_version) is not int or case["version"] != if_version:
        raise ValueError("Review the current case")
    scope = case["id"], if_version

    def latest():
        return db.execute("""SELECT * FROM weekly_checks WHERE case_id=? AND version=?
                             ORDER BY revision DESC LIMIT 1""", scope).fetchone()

    anchor = protected(db, case["id"])
    if anchor:
        last = db.execute("""SELECT version, revision FROM weekly_checks WHERE case_id=?
                             ORDER BY version DESC,revision DESC LIMIT 1""", (case["id"],)).fetchone()
        if not last or _anchor(*last) != anchor[0]:
            raise ValueError("Restore the current weekly schedule before reviewing this case")
    current = latest()
    if not current:
        prior = db.execute("""SELECT * FROM weekly_checks WHERE case_id=?
                              ORDER BY version DESC,revision DESC LIMIT 1""", (scope[0],)).fetchone()
        if action == "resume":
            _resume(db, scope, now, prior, **args)
            return _result(latest())
        if prior and action == "open":
            raise ValueError("Resume the standing limits instead of replacing them")
    if action == "history" and not args:
        rows = db.execute("""SELECT * FROM weekly_checks WHERE case_id=?
                             ORDER BY version,revision""", (scope[0],))
        return dict(revisions=[_result(row) for row in rows])
    if action == "open" and not current:
        extra = _open(db, scope, now, **args)
        return dict(_result(latest()), **extra)
    if current is None or now < current["recorded"]:
        raise ValueError("No current schedule at this time")
    previous = _result(current)
    if action == "status" and not args:
        return previous
    expected = args.pop("if_revision", None)
    if type(expected) is not int or expected != current["revision"]:
        raise ValueError("Read the latest schedule revision")
    if action == "screen":
        return _screen(db, case, now, previous, **args)
    revision = expected + 1
    weeks = previous["weeks"]
    if action == "propose":
        _propose(weeks, revision, **args)
    elif action == "amend":
        _amend(db, scope, weeks, revision, **args)
    else:
        raise ValueError("Invalid schedule operation")
    _append(db, scope, revision, now, action, weeks)
    return _result(latest())
