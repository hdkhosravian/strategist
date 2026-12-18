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


def new_review(now, *, kind, source, due, lock, expires, attempts, confirm, scope=None, interval_seconds=0):
    due, lock, expires = map(timestamp, (due, lock, expires))
    require(confirm == "local-review" and kind in ("deadline", "feed"))
    require(due < lock and now < expires and due < expires)
    require(type(attempts) is int and 1 <= attempts <= 128)
    require(type(interval_seconds) is int and 0 <= interval_seconds <= 86400 * 365)
    if scope is not None:
        require(kind == "feed" and isinstance(scope, dict)
                and set(scope) == {"goods", "port", "transaction"})
        for value in scope.values():
            key(value, "scope")
    return dict(scope=scope, interval_seconds=interval_seconds, kind=kind, source=key(source, "source"), due=due, lock=lock, expires=expires,
                remaining=attempts, receipts=[], origins={}, state="authorized", audience="owner")


def notice(row, now, *, source, origin, stage, occurred, published, known, value,
           effective=None, scope=None):
    require(source == row["source"] and type(value) is int and abs(value) <= 10**12)
    require(stage in ("announcement", "implementation", "enforcement", "transaction",
                      "execution", "settlement"))
    occurred, published, known = map(timestamp, (occurred, published, known))
    require(occurred <= known <= now and published <= known)
    require(scope == row.get("scope"))
    effective = occurred if effective is None else timestamp(effective)
    require(stage == "announcement" or effective <= now)
    # A grant covers a single proposition per stage. An origin alias does
    # not create a new proposition or override a simultaneous contradiction.
    authority = digest(key(origin, "origin").casefold())
    family = digest([row["source"], scope, stage])
    fact = digest([occurred, effective, value])
    previous = row["origins"].get(family)
    if previous:
        if published < previous["published"]:
            return "superseded"
        if published == previous["published"] and (previous.get("conflict") or fact != previous["fact"]):
            previous.update(conflict=True, disputed=fact, conflicting_origin=authority)
            row["review_state"] = "conflict"
            return "conflict"
        if fact == previous["fact"] and not previous.get("conflict"):
            previous.update(published=published, known=max(known, previous["known"]))
            return "duplicate"
    row["origins"][family] = dict(published=published, known=known, fact=fact, occurred=occurred,
                                  stage=stage, effective=effective, authority=authority)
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
    if "attempted" in row:
        elapsed = datetime.fromisoformat(now) - datetime.fromisoformat(row["attempted"])
        require(elapsed.total_seconds() >= row.get("interval_seconds", 0))
    row.update(remaining=row["remaining"] - 1, attempted=now, outage=not available)
    if not row["remaining"]:
        row["state"] = "exhausted"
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
    row["review_state"] = "pending"
    receipt = dict(result=result, receipt=len(row["receipts"]) + 1, reviewed=now,
                   planned=row["due"], delivery="local-only", action_authorized=False)
    row["receipts"].append(receipt)
    return receipt


def present(row, receipt, now):
    if row["kind"] == "deadline" and now >= row["lock"]:
        receipt["result"] = "remedy"
    result = receipt["result"]
    delta = datetime.fromisoformat(row["lock"]) - datetime.fromisoformat(now)
    receipt.update(presented=now, late=now > row["due"], seconds_left=max(0, delta.total_seconds()))
    labels = {"remedy": "بررسی راه جبران", "reminder": "یادآوری",
              "notice": "اطلاعیه", "revision": "اصلاحیه"}
    receipt["message"] = (f"{labels[result]}، ثانیه باقی‌مانده {receipt['seconds_left']}"
                          if row["language"] == "fa" else f"{result}, seconds left {receipt['seconds_left']}")


def expire(row):
    receipts = [r for r in row.get("receipts", []) if "message" in r]
    disposition = row.get("disposition", dict(presented=len(receipts),
        acknowledged=sum("acknowledged" in r for r in receipts)))
    return dict(state="expired", expires=row["expires"], history=[], disposition=disposition)


def safety(store, case, now):
    from .. import mandate, decision
    db, cid = store.db, case["id"]
    weekly = None
    if decision.protected(db, cid) or db.execute(
            "SELECT 1 FROM weekly_limits WHERE case_id=?", (cid,)).fetchone():
        weekly = decision.handle(db, case, now, action="status", if_version=case["version"])
        require(weekly["state"] == "within_limit")
    # This one-turn participation screen cannot optimize retention or cost.
    require(not mandate._current(db, case))
    view = store._view("view", now, case_id=cid)
    require(not view.get("corrections_missing") and
            not any(n["kind"] == "constraint" for n in view["notes"]))
    from hashlib import sha256
    profile = {}
    home = store.home
    paths = [home / name for name in ("config.yaml", "SOUL.md", ".strategy-council-home")]
    paths.extend(sorted((home / "skills/strategy-council").rglob("*")))
    for path in paths:
        require(not path.is_symlink())
        if path.is_file():
            require(path.stat().st_nlink == 1 and path.stat().st_size <= 2**20)
            profile[str(path.relative_to(home))] = sha256(path.read_bytes()).hexdigest()
    return digest([cid, case["purpose"], case["version"], weekly, profile])


def handle(store, case, now, *, action, if_version, ref, save_local, **args):
    try:
        return operate(store, case, now, action, if_version, ref, save_local, args)
    except (KeyError, TypeError, RecursionError, OverflowError) as error:
        raise ValueError("Check local review fields") from error


def operate(store, case, now, action, if_version, ref, save_local, args):
    from . import lineage
    require_save(save_local)
    require(key(action, "action") in {
        "authorize", "status", "ack", "check", "cancel", "withdraw", "invalidate", "score",
        "register_warnings", "diagnose", "propose_change", "freeze", "evaluate", "approve",
        "open", "decide", "replay", "audit", "audit_outputs", "audit_terms", "rollback", "ballot", "grade"})
    if action in ("cancel", "withdraw", "rollback", "status"):
        require(not args)
    require(type(if_version) is int and if_version == case["version"] and now >= case["created"])
    db, cid = store.db, case["id"]
    identity = digest([cid, key(ref, "ref")])
    if action in ("diagnose", "decide", "replay"):
        from .trial import content, validate
        lineage.guard(db, cid, {"example": content(validate(args["packet"]))})
    record = db.execute("SELECT * FROM improvements WHERE identity=? AND case_id=?",
                        (identity, cid)).fetchone()
    fence = db.execute("""SELECT action FROM protection.revocations WHERE case_id=?
        AND action LIKE 'improvement-fence%' AND target=? ORDER BY serial DESC LIMIT 1""",
                       (cid, identity)).fetchone()
    if not record:
        if fence and action == "withdraw" and not args:
            lineage.retire(db, cid, identity, now, if_version)
            revocations.remember(db, "improvement-fence", cid, identity, now, if_version)
            return dict(result="revoked")
        require(not fence)
        if action == "register_warnings":
            from .warnings import register
            row = register(now, identity, **args)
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
        lineage.bind(db, cid, identity, row, now, if_version)
        if action not in ("cancel", "withdraw", "invalidate", "rollback") and now < row["expires"]:
            lineage.guard(db, cid, row)
        if action in ("cancel", "withdraw") and not args:
            if action == "withdraw":
                lineage.retire(db, cid, identity, now, if_version)
            row = dict(state="revoked", expires=row["expires"], history=[])
            result = dict(result="revoked")
        elif row["state"] == "revoked":
            raise ValueError("Revoked")
        elif now >= row["expires"] or row["state"] == "expired":
            row = expire(row)
            result = dict(result="expired")
        elif action == "status" and not args:
            if row["state"] != "invalidated":
                lineage.guard(db, cid, row)
            if row["kind"] == "trial":
                return {k: row[k] for k in ("kind", "state", "created", "updated", "history",
                        "expires", "candidate", "registration", "incident", "reason",
                        "invalidated") if k in row}
            return row
        elif row["kind"] == "warnings":
            from .warnings import step
            result = step(row, action, args)
        elif row["kind"] == "trial":
            from .trial import step
            if action == "freeze":
                row["safety"] = safety(store, case, now)
            if action in ("approve", "open", "decide", "replay", "evaluate"):
                require(safety(store, case, now) == row["safety"])
            result = step(row, action, args)
        else:
            result = review(row, now, action, args)
    if row["state"] == "invalidated":
        lineage.retire(db, cid, identity, now, if_version, contamination=True)
        row = dict(kind=row["kind"], state="invalidated", expires=row["expires"],
                   history=row["history"], invalidated=row["plan"]["planned"])
    else:
        lineage.guard(db, cid, row)
        lineage.bind(db, cid, identity, row, now, if_version)
    end = store.observe("improvement", action)
    if action in ("cancel", "withdraw", "rollback", "invalidate"):
        end = max(now, end)
    require(end >= now)
    if end >= row["expires"] and row["state"] != "revoked":
        row = expire(row)
        result = dict(result="expired")
        if action == "status":
            result["disposition"] = row["disposition"]
    elif action == "check" and "receipt" in result:
        present(row, result, end)
    elif action == "ack":
        if not any(r.get("conflict") for r in row["origins"].values()):
            if all("acknowledged" in r for r in row["receipts"]):
                row["review_state"] = "acknowledged"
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


def review_counts(db, case, now):
    """Expose only the current decision's outstanding local review states."""
    counts = {}
    for identity, payload in db.execute(
            "SELECT identity,payload FROM improvements WHERE case_id=? AND version=?",
            (case["id"], case["version"])):
        row = json.loads(payload)
        if row.get("kind") not in ("feed", "deadline") or not row["updated"] <= now < row["expires"]:
            continue
        fence = db.execute("""SELECT action FROM protection.revocations WHERE case_id=?
            AND action LIKE 'improvement-fence%' AND target=? ORDER BY serial DESC LIMIT 1""",
            (case["id"], identity)).fetchone()
        require(fence and fence[0] == "improvement-fence/" + digest([identity, case["version"], row]))
        state = "unknown" if row.get("outage") else row.get("review_state")
        if state:
            counts[state] = counts.get(state, 0) + 1
    return counts
