"""Case-local offline reviews and bounded synthetic experiments."""
from datetime import datetime
import json

from .. import revocations
from ..policy import key, require_save
from ..simulation.market import timestamp
from ..simulation.journal import digest

SCHEMA = (
    """CREATE TABLE improvements (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        identity TEXT PRIMARY KEY, version INTEGER NOT NULL, payload TEXT NOT NULL
    )""",
    "PRAGMA user_version=18",
)


def require(ok):
    if not ok:
        raise ValueError("Invalid or unavailable local improvement operation")


def new_review(now, *, kind, source, due, lock, expires, attempts, confirm):
    due, lock, expires = map(timestamp, (due, lock, expires))
    require(confirm == "local-review" and kind in ("deadline", "feed"))
    require(due < lock and now < expires and due < expires)
    require(type(attempts) is int and 1 <= attempts <= 128)
    return dict(kind=kind, source=key(source, "source"), due=due, lock=lock, expires=expires,
                remaining=attempts, receipts=[], origins={}, state="authorized", audience="owner")


def notice(row, now, *, source, origin, stage, occurred, published, known, value):
    require(source == row["source"] and type(value) is int and abs(value) <= 10**12)
    require(stage in ("announcement", "implementation", "enforcement", "transaction",
                      "execution", "settlement"))
    occurred, published, known = map(timestamp, (occurred, published, known))
    require(published <= known <= now)
    family = digest([key(origin, "origin"), stage])
    fact = digest([occurred, value])
    previous = row["origins"].get(family)
    if previous:
        if published < previous["published"]:
            return "superseded"
        if fact == previous["fact"]:
            previous.update(published=published, known=max(known, previous["known"]))
            return "duplicate"
        if published == previous["published"]:
            return "conflict"
    row["origins"][family] = dict(published=published, known=known, fact=fact, occurred=occurred)
    return "revision" if previous else "notice"


def review(row, now, action, args):
    if action == "ack":
        number = args.pop("receipt")
        require(not args and type(number) is int and 1 <= number <= len(row["receipts"]))
        item = row["receipts"][number - 1]
        item.setdefault("acknowledged", now)
        return item
    require(action == "check")
    if row["state"] == "completed":
        return dict(result="duplicate")
    require(row["state"] == "authorized" and row["remaining"] and now >= row["due"])
    available = args.pop("available")
    require(type(available) is bool and (not args or available and row["kind"] == "feed"))
    row.update(remaining=row["remaining"] - 1, attempted=now, outage=not available)
    if not available:
        return dict(result="unknown")
    if row["kind"] == "feed":
        result = notice(row, now, **args)
        if result != "conflict":
            row["successful"] = now
        if result in ("conflict", "duplicate", "superseded"):
            return dict(result=result)
    else:
        row["state"] = "completed"
        result = "remedy" if now >= row["lock"] else "reminder"
    row["successful"] = now
    delta = datetime.fromisoformat(row["lock"]) - datetime.fromisoformat(now)
    receipt = dict(result=result, receipt=len(row["receipts"]) + 1, reviewed=now,
                   planned=row["due"], late=now > row["due"], seconds_left=max(0, delta.total_seconds()),
                   delivery="local-only", action_authorized=False)
    labels = {"remedy": "بررسی راه جبران", "reminder": "یادآوری",
              "notice": "اطلاعیه", "revision": "اصلاحیه"}
    receipt["message"] = (f"{labels[result]}، ثانیه باقی‌مانده {receipt['seconds_left']}"
                          if row["language"] == "fa" else f"{result}, seconds left {receipt['seconds_left']}")
    row["receipts"].append(receipt)
    return receipt


def dependencies(cid, row):
    """Only case-salted commitments to normalized fixtures and declared relationships."""
    plan = row.get("plan", {})
    keys = set(plan.get("dependencies", ())) | set(plan.get("families", ()))
    if "example" in row:
        keys.add(row["example"])
    return {digest([cid, value]) for value in keys}


def retire(db, cid, row, now, version):
    blocked = dependencies(cid, row)
    if not blocked:
        return
    for target in sorted(blocked):
        revocations.remember(db, "improvement-withdrawal", cid, target, now, version)
    records = db.execute("SELECT identity,payload FROM improvements WHERE case_id=?", (cid,))
    for identity, payload in list(records):
        if dependencies(cid, json.loads(payload)) & blocked:
            db.execute("DELETE FROM improvements WHERE identity=?", (identity,))
            revocations.remember(db, "improvement-fence", cid, identity, now, version)


def check_dependencies(db, cid, row):
    refs = dependencies(cid, row)
    if refs:
        retired = db.execute("""SELECT target FROM protection.revocations WHERE case_id=?
            AND action='improvement-withdrawal'""", (cid,))
        require(not any(target in refs for target, in retired))


def handle(store, case, now, *, action, if_version, ref, save_local, **args):
    try:
        return operate(store, case, now, action, if_version, ref, save_local, args)
    except (KeyError, TypeError, RecursionError, OverflowError) as error:
        raise ValueError("Check local review fields") from error


def operate(store, case, now, action, if_version, ref, save_local, args):
    require_save(save_local)
    key(action, "action")
    require(type(if_version) is int and if_version == case["version"] and now >= case["created"])
    db, cid = store.db, case["id"]
    identity = digest([cid, key(ref, "ref")])
    if action in ("diagnose", "decide", "replay"):
        from .trial import content, validate
        check_dependencies(db, cid, {"example": content(validate(args["packet"]))})
    record = db.execute("SELECT * FROM improvements WHERE identity=? AND case_id=?",
                        (identity, cid)).fetchone()
    fence = db.execute("""SELECT action FROM protection.revocations WHERE case_id=?
        AND action LIKE 'improvement-fence%' AND target=? ORDER BY serial DESC LIMIT 1""",
                       (cid, identity)).fetchone()
    if not record:
        require(not fence)
        if action == "register_warnings":
            from .warnings import register
            row = register(now, **args)
        elif action == "diagnose":
            from .trial import diagnose
            row = diagnose(now, identity, **args)
        else:
            require(action == "authorize")
            row = new_review(now, **args)
        row.update(language=case["language"], created=now, purpose=case["purpose"], history=[])
        result = dict(state=row["state"])
        if row["kind"] == "warnings":
            result["registration"] = row["registration"]
    else:
        row = json.loads(record["payload"])
        require(fence and fence[0] == "improvement-fence/" + digest([identity, if_version, row]))
        require(record["version"] == if_version and now >= row["updated"])
        if action in ("cancel", "withdraw") and not args:
            if action == "withdraw":
                retire(db, cid, row, now, if_version)
            row = dict(state="revoked", expires=row["expires"], history=[])
            result = dict(result="revoked")
        elif row["state"] == "revoked":
            raise ValueError("Revoked")
        elif now >= row["expires"] or row["state"] == "expired":
            row = dict(state="expired", expires=row["expires"], history=[])
            result = dict(result="expired")
        elif action == "status" and not args:
            check_dependencies(db, cid, row)
            return row
        elif row["kind"] == "warnings":
            from .warnings import step
            result = step(row, action, args)
        elif row["kind"] == "trial":
            from .trial import step
            result = step(row, action, args)
        else:
            result = review(row, now, action, args)
    check_dependencies(db, cid, row)
    end = timestamp(store.clock().isoformat())
    if action in ("cancel", "withdraw", "rollback", "invalidate"):
        end = max(now, end)
    require(end >= now)
    if end >= row["expires"] and row["state"] != "revoked":
        row = dict(state="expired", expires=row["expires"], history=[])
        result = dict(result="expired")
    # Always leave room for rollback, withdrawal and expiry even after repeated reads.
    if len(row["history"]) >= 512:
        require(action in ("rollback", "invalidate", "audit", "audit_outputs", "cancel", "withdraw"))
        row["history"] = row["history"][-511:]
    row["history"].append([now, action, row["state"]])
    row["updated"] = end
    db.execute("INSERT OR REPLACE INTO improvements VALUES(?,?,?,?)",
               (cid, identity, if_version, json.dumps(row, allow_nan=False)))
    seal = "improvement-fence/" + digest([identity, if_version, row])
    revocations.remember(db, seal, cid, identity, now, if_version)
    return result
