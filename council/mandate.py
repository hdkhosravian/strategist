"""Owner-only objective history and one-use, closed-field roundtable packets."""
from hashlib import sha256
import json
from secrets import compare_digest, token_hex

from . import jobs, revocations
from .policy import key, require_save, timestamp, unique_pairs

SCHEMA = (
    """CREATE TABLE mandates (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, recorded TEXT NOT NULL, objective TEXT NOT NULL,
        mode TEXT NOT NULL, expires TEXT, digest TEXT, PRIMARY KEY(case_id,version)
    )""",
    """CREATE TABLE roundtable_items (
        case_id TEXT NOT NULL, version INTEGER NOT NULL, position INTEGER NOT NULL,
        note_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        PRIMARY KEY(case_id,version,position),
        FOREIGN KEY(case_id,version) REFERENCES mandates(case_id,version) ON DELETE CASCADE
    )""",
    """CREATE TABLE roundtable_slots (
        case_id TEXT NOT NULL, version INTEGER NOT NULL, slot INTEGER NOT NULL,
        capability TEXT UNIQUE NOT NULL, released TEXT, PRIMARY KEY(case_id,version,slot),
        FOREIGN KEY(case_id,version) REFERENCES mandates(case_id,version) ON DELETE CASCADE
    )""",
    "PRAGMA user_version=13",
)


def _facts(store, case, now, note_ids, expires=None):
    if (not isinstance(note_ids, list) or not 2 <= len(note_ids) <= 4
            or len({key(n, "note_id") for n in note_ids}) != len(note_ids)):
        raise ValueError("Select two to four distinct option observations")
    notes = store._view("view", now, case_id=case["id"])["notes"]
    options = []
    binding = []
    for index, ref in enumerate(note_ids):
        note = next((n for n in notes if n["note_id"] == ref), None)
        if not note or note["kind"] != "observation" or note["mechanism"] != "option":
            raise ValueError("Select current local option observations")
        if expires and note["valid_until"] and expires > note["valid_until"]:
            raise ValueError("Packet expiry exceeds the observation window")
        data = json.loads(note["body"], object_pairs_hook=unique_pairs)
        if (not isinstance(data, dict) or data.keys() != {"cost_rial", "retained", "cohort"}
                or any(type(v) is not int or not 0 <= v < 2**63 for v in data.values())
                or not data["cohort"] or data["retained"] > data["cohort"]
                or (options and options[0]["cohort"] != data["cohort"])):
            raise ValueError("Use comparable cohorts, whole rials and retained counts")
        options.append(dict(data, option="ABCD"[index]))
        binding.append((ref, note["version"]))
    return options, binding


def _current(db, case):
    return db.execute("SELECT * FROM mandates WHERE case_id=? ORDER BY version DESC LIMIT 1",
                      (case["id"],)).fetchone()


def _change(store, case, now, *, objective, confirm, save_local, mode="private",
            expires_at=None, note_ids=None, recipients=None, digest=None, identifying=None):
    require_save(save_local)
    if objective not in ("cost", "retention") or mode not in ("private", "roundtable"):
        raise ValueError("Choose cost or retention and a valid mode")
    tokens = []
    expires = None
    if mode == "private":
        if confirm != "set-objective" or any(x is not None for x in
                (expires_at, note_ids, recipients, digest, identifying)):
            raise ValueError("Confirm private objective without recipients")
    else:
        preview = _preview(store, case, now, objective=objective, expires_at=expires_at,
                           recipients=recipients, note_ids=note_ids, identifying=identifying)
        if confirm != "share-local" or preview["digest"] != digest:
            raise ValueError("Recheck exact packet, scope and audience")
        expires = preview["expires_at"]
        tokens = [token_hex(32) for _ in range(recipients)]
    db, ref = store.db, case["id"]
    version = store._advance(ref, case["version"], now)
    db.execute("INSERT INTO mandates VALUES(?,?,?,?,?,?,?)",
               (ref, version, now, objective, mode, expires, digest))
    if tokens:
        db.executemany("INSERT INTO roundtable_items VALUES(?,?,?,?)",
                       [(ref, version, i, n) for i, n in enumerate(note_ids)])
        db.executemany("INSERT INTO roundtable_slots VALUES(?,?,?,?,NULL)",
                       [(ref, version, i, _hash(t)) for i, t in enumerate(tokens)])
    revocations.remember(db, "close-roundtable", ref, None, now, version)
    return dict(version=version, mode=mode, objective=objective, tokens=tokens,
                prior_decisions="stale", already_released="cannot_recall",
                question=("آیا محدودیت‌های قبلی هنوز معتبرند؟" if case["language"] == "fa"
                          else "Which previous constraints still apply?"))


def _hash(value):
    return sha256(value.encode("ascii")).hexdigest()


def _preview(store, case, now, *, objective, note_ids, expires_at, recipients, identifying):
    expires = timestamp(expires_at)
    if (identifying is not False or objective not in ("cost", "retention")
            or type(recipients) is not int or not 2 <= recipients <= 3 or expires <= now):
        raise ValueError("Review identification risk, audience and expiry first")
    options, binding = _facts(store, case, now, note_ids, expires)
    packet = dict(language=case["language"], objective=objective, options=options)
    data = ["local-roundtable", case["id"], case["version"], expires, recipients, binding, packet]
    return dict(packet=packet, expires_at=expires, recipients=recipients,
                digest=_hash(json.dumps(data, sort_keys=True)), network_sent=False)


def _release(store, case, now, *, token):
    row = _current(store.db, case)
    scope = case["id"], case["version"]
    if not row or row["version"] != case["version"] or row["mode"] != "roundtable":
        raise ValueError("No current roundtable")
    if not row["recorded"] <= now < row["expires"]:
        store._advance(scope[0], scope[1], now)
        return jobs.RefusedJob("Roundtable closed")
    slot = store.db.execute("""SELECT slot FROM roundtable_slots WHERE case_id=? AND version=?
        AND capability=? AND released IS NULL""", (*scope, _hash(key(token, "token")))).fetchone()
    if not slot:
        raise ValueError("Invalid or used recipient")
    items = store.db.execute("""SELECT note_id FROM roundtable_items WHERE case_id=? AND version=?
        ORDER BY position""", scope)
    count = store.db.execute("SELECT count(*) FROM roundtable_slots WHERE case_id=? AND version=?",
                             scope).fetchone()[0]
    # The preview was approved immediately before the mandate advanced the case.
    preview = _preview(store, dict(case, version=case["version"]-1), now, objective=row["objective"],
                       note_ids=[r[0] for r in items], expires_at=row["expires"], recipients=count,
                       identifying=False)
    if not compare_digest(preview["digest"], row["digest"]):
        raise ValueError("Selection changed")
    store.db.execute("""UPDATE roundtable_slots SET released=?
        WHERE case_id=? AND version=? AND slot=?""", (now, *scope, slot[0]))
    revocations.remember(store.db, "close-roundtable", scope[0], None, now, scope[1])
    return preview["packet"]


def _rank(store, case, now, *, note_ids):
    row = _current(store.db, case)
    if not row or row["version"] != case["version"] or now < row["recorded"]:
        raise ValueError("Reconfirm the objective for the current case")
    options, binding = _facts(store, case, now, note_ids)
    def score(item):
        return item["cost_rial"] if row["objective"] == "cost" else -item["retained"]
    from . import decision
    blockers = []
    if decision.protected(store.db, case["id"]) or store.db.execute(
            "SELECT 1 FROM weekly_limits WHERE case_id=?", (case["id"],)).fetchone():
        if decision.handle(store.db, case, now, action="status",
                           if_version=case["version"])["state"] != "within_limit":
            blockers.append("weekly")
    view = store._view("view", now, case_id=case["id"])
    if view.get("corrections_missing") or any(n["kind"] == "constraint" for n in view["notes"]):
        blockers.append("review_constraints")
    best = min(map(score, options))
    return dict(version=case["version"], objective=row["objective"], facts=binding,
                options=options, checked_at=now, blockers=blockers,
                leading=[] if blockers else [o["option"] for o in options if score(o) == best],
                constraint_review_required=True, decision_authorized=False)


def handle(store, case, now, *, action, if_version, **args):
    if type(if_version) is not int or if_version != case["version"]:
        raise ValueError("Review the current case version")
    if action == "history" and not args:
        entries = store.db.execute("""SELECT version,recorded,objective,mode,expires,digest FROM mandates
            WHERE case_id=? ORDER BY version""", (case["id"],))
        receipts = store.db.execute("""SELECT version,slot,released FROM roundtable_slots
            WHERE case_id=? ORDER BY version,slot""", (case["id"],))
        return dict(history=[dict(r) for r in entries], audience=[dict(r) for r in receipts],
                    fields=["language", "objective", "option", "cost_rial", "retained", "cohort"],
                    boundary="local_only", network_sent=False)
    handlers = {"preview": _preview, "change": _change, "release": _release, "rank": _rank}
    if action not in handlers:
        raise ValueError("Invalid mandate action")
    return handlers[action](store, case, now, **args)
