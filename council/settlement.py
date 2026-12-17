"""Dated contract screens. One explicit UTC business calendar per approved notice."""
from datetime import datetime, timedelta
import json

from . import cash, revocations
from .policy import key, require_save, timestamp, unique_pairs

SCHEMA = (
    """CREATE TABLE settlement_entries (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, recorded TEXT NOT NULL, kind TEXT NOT NULL,
        evidence TEXT UNIQUE REFERENCES notes(id) ON DELETE SET NULL,
        details TEXT, PRIMARY KEY(case_id,version)
    )""",
    """CREATE TRIGGER erase_settlement AFTER UPDATE OF evidence ON settlement_entries
       WHEN NEW.evidence IS NULL BEGIN
       UPDATE settlement_entries SET details=NULL WHERE case_id=NEW.case_id AND version=NEW.version;
       END""",
    "PRAGMA user_version=16",
)


def _entries(db, case_id):
    anchor = db.execute("""SELECT version FROM protection.revocations WHERE case_id=?
        AND action='settlement-check' ORDER BY serial DESC LIMIT 1""", (case_id,)).fetchone()
    rows = []
    if db.execute("PRAGMA user_version").fetchone()[0] >= 16:
        rows = db.execute("SELECT * FROM settlement_entries WHERE case_id=? ORDER BY version",
                          (case_id,)).fetchall()
    if anchor and (not rows or anchor[0] != rows[-1]["version"]):
        raise ValueError("Restore current settlement records before use")
    return rows


def _plan(*, contract, accepted_at, payable_at, unit, opening, floor, incoming, payment,
          rials_per_toman, confirm):
    accepted, payable = timestamp(accepted_at), timestamp(payable_at)
    if (confirm != "review-contract" or unit not in ("rial", "toman") or payable <= accepted
            or any(type(v) is not int for v in (opening, floor, incoming, payment, rials_per_toman))
            or floor < 0 or min(incoming, payment, rials_per_toman) <= 0):
        raise ValueError("Check contract amounts, units, acceptance and payment")
    return dict(contract=key(contract, "contract"), accepted=accepted, payable=payable, unit=unit,
                opening=opening, floor=floor, incoming=incoming, payment=payment, ratio=rials_per_toman)


def _notice(*, effective, until, calendar, cutoff_hour, grandfathered, confirm):
    start, end = timestamp(effective), timestamp(until)
    if (confirm != "approve-notice" or start >= end or not isinstance(calendar, dict)
            or type(cutoff_hour) is not int or not 0 <= cutoff_hour < 24):
        raise ValueError("Check approved notice, calendar and UTC cutoff")
    for day, opened in calendar.items():
        timestamp(day + "T00:00Z")
        if type(opened) is not bool:
            raise ValueError("Declare each business day open or closed")
    if grandfathered is not None and (not isinstance(grandfathered, list) or
            len({key(v, "contract") for v in grandfathered}) != len(grandfathered)):
        raise ValueError("List distinct exceptions or declare scope unknown")
    return dict(effective=start, until=end, calendar=calendar, cutoff=cutoff_hour,
                grandfathered=grandfathered)


def _due(plan, rule):
    current = datetime.fromisoformat(plan["accepted"])
    if not rule:
        return "24h", current + timedelta(hours=24)
    if rule["grandfathered"] is None:
        raise ValueError("Unknown exception scope")
    if plan["contract"] in rule["grandfathered"]:
        return "grandfathered", current + timedelta(hours=24)
    # Roll a closed or late acceptance to the next open processing date.
    # Then count three open dates strictly after that processing date.
    count = -1 if current.hour >= rule["cutoff"] else 0
    if not rule["calendar"][current.date().isoformat()]:
        count = -1
    while count < 3:
        current += timedelta(days=1)
        if rule["calendar"][current.date().isoformat()]:
            count += 1
    return "3-business-days", current


def _screen(plan, rules):
    applicable = [r for r in rules if r["group"] == plan["group"]
                  and r["effective"] <= plan["accepted"] < r["until"]]
    try:
        if not plan["available"] or any(not r["available"] for r in applicable):
            return dict(state="hold", reason="evidence_unavailable")
        results = {_due(plan, r) for r in applicable or [None]}
        if len(results) != 1:
            return dict(state="hold", reason="conflicting_notices")
        rule, due = results.pop()
    except (ValueError, KeyError, OverflowError):
        return dict(state="hold", reason="calendar_or_scope_unknown")
    due_at = timestamp(due.isoformat())

    def flow(name, at, amount):
        return dict(id=name, unit=plan["unit"], total=amount,
                    events=[dict(id=name, stage="projected", at=at, amount=amount)])
    report = cash.calculate(dict(op="cash", unit=plan["unit"], rials_per_toman=plan["ratio"],
        opening_at=plan["accepted"], as_of=plan["accepted"], opening=plan["opening"],
        floor=plan["floor"], obligations=[flow("receipt", due_at, plan["incoming"]),
                                          flow("payment", plan["payable"], -plan["payment"])]))
    return dict(state="hold" if report["shortfall"] else "within_floor", rule=rule,
                due_at=due_at, minimum_rial=report["minimum"], shortfall_rial=report["shortfall"],
                contract_version=plan["version"], notice_versions=[r["version"] for r in applicable])


def _active(rows, cutoff, available):
    entries = []
    for row in rows:
        if row["recorded"] > cutoff:
            continue
        if not row["details"]:
            raise ValueError("Deleted settlement dependency. Review remaining contracts separately")
        entries.append(dict(json.loads(row["details"], object_pairs_hook=unique_pairs),
                            kind=row["kind"], version=row["version"], evidence=row["evidence"],
                            available=row["evidence"] in available))
    replaced = {e["replaces"] for e in entries}
    return [e for e in entries if e["version"] not in replaced]


def handle(store, case, now, *, action, **args):
    db, ref = store.db, case["id"]
    rows = _entries(db, ref)
    if rows and rows[-1]["recorded"] > now:
        raise ValueError("Clock precedes settlement records")
    visible = store._view("view", now, case_id=ref)["notes"]
    available = {r["note_id"] for r in visible}
    if action == "review" and not args.keys() - {"known_at"}:
        cutoff = timestamp(args.get("known_at", now))
        if not case["created"] <= cutoff <= now:
            raise ValueError("Invalid knowledge date")
        active = _active(rows, cutoff, available)
        rules = [r for r in active if r["kind"] == "notice"]
        registered = [p for p in active if p["kind"] == "plan"]
        plans = {p["contract"]: _screen(p, rules) for p in registered if p["available"]}
        withheld = len(registered) - len(plans)
        return dict(plans=plans, withheld_plans=withheld, known_at=cutoff,
                    review_required=bool(withheld or any(p["state"] == "hold" for p in plans.values())),
                    decision_authorized=False, projection_only=True)
    require_save(args.pop("save_local", None))
    alias = key(args.pop("source_id", None), "source_id")
    group = key(args.pop("group", None), "group")
    note = db.execute("""SELECT note_id FROM memory_sources WHERE case_id=? AND source_id=?
        AND origin='observed' AND state='admitted'""", (ref, alias)).fetchone()
    if not note or not any(r["note_id"] == note[0] and r["kind"] == "observation"
                           and r["mechanism"] == "settlement" for r in visible):
        raise ValueError("Require admitted local settlement evidence")
    version = store._advance(ref, args.pop("if_version", None), now)
    prior = args.pop("replaces", None)
    if action not in ("notice", "plan") or any(r["evidence"] == note[0] for r in rows):
        raise ValueError("Use fresh contract or notice evidence")
    data = (_notice if action == "notice" else _plan)(**args)
    active = _active(rows, now, available)
    target = None
    if prior is not None:
        target = next((e for e in active if e["source"] == key(prior, "replaces")), None)
        if (not target or target["kind"] != action or target["group"] != group
                or target.get("contract") != data.get("contract")):
            raise ValueError("Correct only a current entry in the same scope")
    elif action == "plan" and any(e.get("contract") == data["contract"] for e in active):
        raise ValueError("Explicitly replace the existing plan")
    data.update(group=group, source=alias, replaces=target and target["version"])
    db.execute("INSERT INTO settlement_entries VALUES(?,?,?,?,?,?)",
               (ref, version, now, action, note[0], json.dumps(data)))
    revocations.remember(db, "settlement-check", ref, None, now, version)
    return dict(version=version, review_required=True)


def suspended(db, now, scope, purpose, recipient):
    """Conservatively suspend generic lessons and descendants before ranking."""
    affected = set()
    for (case,) in db.execute("""SELECT DISTINCT case_id FROM protection.revocations
            JOIN cases ON cases.id=case_id WHERE action='settlement-check'
            AND cases.scope=? AND cases.purpose=?""", (scope, purpose)):
        try:
            rows = _entries(db, case)
            active = _active(rows, now, set())
            notices = [r for r in active if r["kind"] == "notice"]
            if (not any(r["recorded"] > now for r in rows)
                    and not any(r["effective"] <= now < r["until"] or any(
                        p["kind"] == "plan" and p["group"] == r["group"]
                        and now <= p["payable"] and r["effective"] <= p["accepted"] < r["until"]
                        for p in active)
                        for r in notices)):
                continue
        except ValueError:
            pass
        affected.add(case)
    # A recipient's terms also govern imported advice. Never apply private
    # recipient notices to the originating case or other recipients.
    if recipient in affected:
        affected = {r[0] for r in db.execute(
            "SELECT id FROM cases WHERE scope=? AND purpose=?", (scope, purpose))}
    blocked = set()
    for case in affected:
        if db.execute("PRAGMA user_version").fetchone()[0] < 10:
            blocked.update(r[0] for r in db.execute("""SELECT id FROM notes WHERE case_id=?
                AND mechanism='settlement' AND kind IN ('lesson','recommendation','belief')""", (case,)))
            continue
        blocked.update(r[0] for r in db.execute("""WITH RECURSIVE blocked(id) AS (
            SELECT id FROM notes WHERE case_id=? AND mechanism='settlement'
            AND kind IN ('lesson','recommendation','belief')
            UNION SELECT child.note_id FROM blocked b JOIN memory_sources p ON p.note_id=b.id
            JOIN memory_edges e ON e.case_id=p.case_id AND e.parent=p.source_id
            JOIN memory_sources child ON child.case_id=e.case_id AND child.source_id=e.child)
            SELECT id FROM blocked""", (case,)))
    return blocked
