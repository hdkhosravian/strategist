"""Owner-authorized, purpose-specific local checks. Never widen ordinary recall."""
from hashlib import sha256
import json
import sqlite3
from uuid import uuid4

from . import lineage, revocations
from .policy import key, require_save, timestamp, unique_pairs

SCHEMA = (
    """CREATE TABLE projections (
        id TEXT PRIMARY KEY, note_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        revision INTEGER NOT NULL, recipient TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, issued TEXT NOT NULL, expires TEXT NOT NULL,
        starts TEXT, ends TEXT, public_id TEXT,
        UNIQUE(note_id,revision,recipient,topic)
    )""",
    """CREATE TABLE projection_access (
        recipient TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        checked TEXT NOT NULL, topic TEXT NOT NULL, released INTEGER NOT NULL
    )""",
    """CREATE TABLE term_exports (
        approval TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        note_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        issued TEXT NOT NULL, expires TEXT NOT NULL, destination TEXT NOT NULL,
        digest TEXT NOT NULL, byte_count INTEGER NOT NULL, version INTEGER NOT NULL
    )""",
    "PRAGMA user_version=12",
)

OMITTED = ["source_case", "source_note", "private_source", "unselected_notes", "question"]


def _window(window):
    if not isinstance(window, dict) or window.keys() != {"start", "end"}:
        raise ValueError("Provide one start and end")
    start, end = timestamp(window["start"]), timestamp(window["end"])
    if start >= end:
        raise ValueError("Expected a positive interval")
    return start, end


def _grant(store, case, now, *, if_version, note_id, recipient, topic, expires_at,
           save_local, confirm, window=None, public_id=None, rule=None):
    require_save(save_local)
    target = store._case(recipient)
    if recipient == case["id"] or confirm != "share-" + topic:
        raise ValueError("Confirm the specific disclosure to a different case")
    if rule != ("household_no_debt" if topic == "household" else None):
        raise ValueError("Confirm the precise household rule, or omit rule for other topics")
    start = end = None
    if topic == "calendar":
        start, end = _window(window)
    elif window is not None or topic not in ("household", "public"):
        raise ValueError("Unknown topic or unexpected calendar data")
    if topic == "public":
        key(public_id, "public_id")
    elif public_id is not None:
        raise ValueError("Unexpected public identifier")
    # Only current, untracked, single-field observations or owner limits qualify.
    # A derived source cannot acquire wider permissions than its parents.
    note = store.db.execute("""SELECT n.kind,r.version,r.valid_until FROM notes n
        JOIN revisions r ON r.note_id=n.id WHERE n.case_id=? AND n.id=? AND n.mechanism!='supplier-terms'
        AND NOT EXISTS (SELECT 1 FROM memory_sources WHERE note_id=n.id)
        AND r.version=(SELECT max(version) FROM revisions WHERE note_id=n.id)
        AND r.recorded<=? AND r.valid_from<=? AND (r.share_until IS NULL OR r.share_until<=?)""",
        (case["id"], key(note_id, "note_id"), now, now, now)).fetchone()
    expiry = timestamp(expires_at)
    if (note_id in revocations.missing_revisions(store.db, case["id"])
            or not note or note["kind"] != ("observation" if topic == "public" else "constraint")
            or now >= expiry or (note["valid_until"] and expiry > note["valid_until"])):
        raise ValueError("Require a current case-only matching note and bounded permission")
    version = store._advance(case["id"], if_version, now)
    grant = uuid4().hex
    try:
        store.db.execute("INSERT INTO projections VALUES(?,?,?,?,?,?,?,?,?,?)",
                         (grant, note_id, note["version"], recipient, topic, now, expiry,
                          start, end, public_id))
    except sqlite3.IntegrityError as exc:
        raise ValueError("Revise the original note before granting again") from exc
    return dict(grant_id=grant, version=version, purpose=target["purpose"], expires_at=expiry)


def _check(store, case, now, *, topic, save_local, **facts):
    require_save(save_local)  # Only the access metadata is retained.
    query = """SELECT p.starts,p.ends,p.public_id,
                      CASE WHEN p.topic='public' THEN r.body END AS field
                 FROM projections p JOIN revisions r
                   ON r.note_id=p.note_id AND r.version=p.revision
                WHERE p.recipient=? AND p.topic=? AND p.issued<=? AND p.expires>?
                  AND r.recorded<=? AND r.valid_from<=? AND (r.valid_until IS NULL OR r.valid_until>?)
                  AND r.version=(SELECT max(version) FROM revisions WHERE note_id=p.note_id)"""
    args = [case["id"], topic, now, now, now, now, now]
    if topic == "public" and facts.keys() == {"public_id"}:
        query += " AND p.public_id=?"
        args.append(key(facts["public_id"], "public_id"))
    elif topic == "calendar" and facts.keys() == {"window", "attendance_required"}:
        start, end = _window(facts["window"])
        query += " AND p.starts<? AND p.ends>?"
        args.extend([end, start])
        if type(facts["attendance_required"]) is not bool:
            raise ValueError("Specify whether attendance is required")
    elif (topic != "household" or facts.keys() != {"personal_guarantee"}
          or not (facts["personal_guarantee"] is None or type(facts["personal_guarantee"]) is bool)):
        raise ValueError("Provide exactly the facts for one supported check")
    rows = store.db.execute(query + " ORDER BY p.rowid", args).fetchall()
    result = dict(status="no_authorized_match", omitted=OMITTED)
    if topic == "public":
        result.update(fields=[row["field"] for row in rows], public_id=facts["public_id"])
        if rows:
            result["status"] = "public_fields"
    elif topic == "household" and rows:
        result["status"] = {None: "check_personal_guarantee", True: "reopen_household_exposure",
                            False: "company_credit_separate"}[facts["personal_guarantee"]]
        result["rule"] = "household_no_debt"
    elif topic == "calendar":
        if rows:
            result["status"] = "conflict" if facts["attendance_required"] else "consider_recording"
        messages = {
            "no_authorized_match": ("No approved conflict found. Check availability.",
                                    "تداخلی در اطلاعات مجاز پیدا نشد. زمان را بررسی کنید."),
            "conflict": ("Required attendance conflicts with protected time.",
                         "حضور اجباری با زمان محافظت‌شده تداخل دارد. زمان دیگری بخواهید."),
            "consider_recording": ("Check that the recording is sufficient before enrolling.",
                                    "اگر حضور لازم نیست، پیش از ثبت‌نام کافی بودن فایل ضبط‌شده را بررسی کنید."),
        }
        result["answer"] = messages[result["status"]][case["language"] == "fa"]
    store.db.execute("INSERT INTO projection_access VALUES(?,?,?,?)",
                     (case["id"], now, topic, len(rows)))
    return result


def handle(store, case, now, *, action, **args):
    if action == "grant":
        return _grant(store, case, now, **args)
    if action == "check":
        return _check(store, case, now, **args)
    if action == "revoke":
        return _revoke(store, case, now, **args)
    if action == "permissions" and not args:
        rows = store.db.execute("""SELECT p.id AS grant_id,p.recipient,p.note_id,p.revision,
            p.topic,p.issued,p.expires,p.starts,p.ends,p.public_id FROM projections p
            JOIN notes n ON n.id=p.note_id WHERE n.case_id=? ORDER BY p.rowid""", (case["id"],))
        return dict(permissions=[dict(r) for r in rows])
    if action == "log" and not args:
        rows = store.db.execute("""SELECT checked,topic,released FROM projection_access
                                   WHERE recipient=? ORDER BY rowid""", (case["id"],))
        return dict(access=[dict(row, omitted=OMITTED) for row in rows])
    raise ValueError("Unknown continuity action")


def _revoke(store, case, now, *, if_version, grant_id, confirm, save_local):
    require_save(save_local)
    if confirm != "revoke-grant":
        raise ValueError("Confirm revocation of this grant")
    version = store._advance(case["id"], if_version, now)
    removed = store.db.execute("""DELETE FROM projections WHERE id=?
        AND note_id IN (SELECT id FROM notes WHERE case_id=?)""",
        (key(grant_id, "grant_id"), case["id"]))
    if not removed.rowcount:
        raise ValueError("Unknown grant for this case")
    revocations.remember(store.db, confirm, case["id"], grant_id, now, version)
    return dict(revoked=True, version=version)


def reconcile(store, case, now, *, note_id, base_version, if_version, proposals, save_local):
    """Review two concurrent edits of one integer cap in the same declared unit."""
    require_save(save_local)
    if (type(base_version) is not int or base_version < 1 or base_version > case["version"]
            or not isinstance(proposals, list) or len(proposals) != 2):
        raise ValueError("Supply both proposals and their common case version")
    amounts = {}
    for item in proposals:
        if (not isinstance(item, dict) or item.keys() != {"scope", "limit"}
                or type(item["limit"]) is not int or item["limit"] < 0):
            raise ValueError("Supply a scope and a nonnegative whole-unit limit")
        amounts.setdefault(key(item["scope"], "scope"), set()).add(item["limit"])
    history = store.db.execute("""SELECT n.mechanism,r.* FROM notes n JOIN revisions r
        ON n.id=r.note_id WHERE n.id=? AND n.case_id=? AND n.kind='constraint'
        ORDER BY r.version DESC""", (key(note_id, "note_id"), case["id"])).fetchall()
    base = next((r for r in history if r["version"] <= base_version), None)
    if (note_id in revocations.missing_revisions(store.db, case["id"])
            or not base or not base["body"].isascii() or not base["body"].isdigit()
            or any(r["valid_from"] > now or r["recorded"] > now or r["valid_until"]
                   for r in history if r["version"] >= base["version"])):
        raise ValueError("Use a current standing numeric constraint")
    newer = [r for r in history if r["version"] > base_version]
    if newer and newer[0]["source"] == "budget-review" and not newer[0]["body"].isdigit():
        # A clarified project scope may separate the same two held limits.
        prior = json.loads(newer[0]["body"])
        if (not isinstance(prior, dict) or prior.get("status") != "ask_owner"
                or not isinstance(prior.get("branches"), dict) or len(prior["branches"]) != 1
                or list(prior["branches"].values()) != [sorted(p["limit"] for p in proposals)]
                or len(amounts) != 2 or not prior["branches"].keys() <= amounts.keys()):
            raise ValueError("Clarify both existing branches before changing scope")
        newer = newer[1:]
    if newer and (len(newer) != 1 or newer[0]["body"] not in {str(p["limit"]) for p in proposals}):
        raise ValueError("Reconcile intervening edits first")
    branches = {scope: sorted(values) for scope, values in amounts.items()}
    conflict = any(len(values) > 1 for values in branches.values())
    decision = dict(status="ask_owner" if conflict else "by_scope", branches=branches,
                    protective_limits={scope: min(values) for scope, values in branches.items()})
    if conflict:
        decision["question"] = ("کدام تغییر مجاز است و برای کدام پروژه؟" if case["language"] == "fa"
                                else "Which change is authorized, and for which project?")
    data = dict(case_id=case["id"], if_version=if_version, save_local=True, note_id=note_id,
                mechanism=base["mechanism"], source="budget-review", kind="constraint",
                body=json.dumps(decision, ensure_ascii=False, sort_keys=True))
    lineage.guard_manual(store.db, data)
    return dict(store._record("revise", now, **data), **decision)


def terms(store, case, now, *, action, **args):
    if action == "receipts" and not args:
        rows = store.db.execute("""SELECT issued,expires,destination,digest,byte_count,version
            FROM term_exports WHERE case_id=? ORDER BY rowid""", (case["id"],))
        return dict(receipts=[dict(r, purpose="supplier_review", fields=["days", "trigger"],
                                   boundary="local_export", network_sent=False) for r in rows])
    return _terms(store, case, now, action=action, **args)


def _terms(store, case, now, *, action, note_id, expires_at, destination,
           identifying, digest=None, confirm=None, save_local=False):
    """No provider transport. The local export returns only the approved fields."""
    if identifying is not False or destination != "local-review":
        raise ValueError("Keep identifying terms local. No approved remote route.")
    view = store._view("view", now, case_id=case["id"])
    note = next((r for r in view["notes"] if r["note_id"] == note_id), None)
    expiry = timestamp(expires_at)
    if (not note or note["kind"] != "observation" or note["mechanism"] != "supplier-terms"
            or expiry <= now or (note["valid_until"] and expiry > note["valid_until"])):
        raise ValueError("Require a current supplier-terms observation and a valid expiry")
    try:
        data = json.loads(note["body"], object_pairs_hook=unique_pairs)
        days, trigger = data["days"], data["trigger"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError("Supply structured supplier terms") from exc
    if type(days) is not int or days < 0 or days > 365 or trigger not in ("delivery", "acceptance"):
        raise ValueError("Review the payment period and trigger")
    payload = dict(days=days, trigger=trigger)
    raw = (json.dumps(payload, sort_keys=True, indent=2) + "\n").encode()
    binding = ["terms", case["id"], case["version"], note_id, note["version"],
               destination, expiry, payload]
    expected = sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    if action == "preview" and digest is None and confirm is None:
        return dict(payload=payload, expires_at=expiry, destination=destination,
                    omitted="all other fields and metadata", digest=expected)
    require_save(save_local)
    if action != "export" or digest != expected or confirm != "export-local-terms":
        raise ValueError("Review and confirm this exact local export")
    try:
        store.db.execute("INSERT INTO term_exports VALUES(?,?,?,?,?,?,?,?,?)",
                         (expected, case["id"], note_id, now, expiry, destination,
                          sha256(raw).hexdigest(), len(raw), case["version"]))
    except sqlite3.IntegrityError as exc:
        raise ValueError("Already released. Check the local receipt.") from exc
    revocations.remember(store.db, confirm, case["id"], note_id, now, case["version"])
    return payload
