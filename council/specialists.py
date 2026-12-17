"""Case-local, measured specialist pilots. No install or executable input."""
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from . import jobs, revocations
from .policy import key, require_save, timestamp

SCHEMA = (
    """CREATE TABLE pilots (
        id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, created TEXT NOT NULL, expires TEXT NOT NULL,
        code TEXT NOT NULL, draft TEXT NOT NULL, comparison TEXT, state TEXT NOT NULL
    )""",
    "PRAGMA user_version=15",
)

ROLE = dict(role="cold-chain-v1", inputs=["transport", "certificate", "through", "arrival"],
            tools=["compare-expiry"], delegation=False, network=False, model_calls=0)


def _digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _code():
    return sha256(Path(__file__).read_bytes()).hexdigest()


def _check(sample):
    if (not isinstance(sample, dict) or sample.keys() != set(ROLE["inputs"])
            or type(sample["transport"]) is not bool or type(sample["certificate"]) is not bool):
        raise ValueError("Supply verified transport and certification checks")
    expiry = timestamp(sample["through"]) if sample["through"] is not None else None
    arrival = timestamp(sample["arrival"])
    if bool(expiry) != sample["certificate"]:
        raise ValueError("Check the certificate date")
    ordinary = sample["transport"]
    candidate = bool(ordinary and expiry and arrival < expiry)
    return ordinary, candidate, _digest([ordinary, expiry, arrival])


def _compare(rows, exclude=()):
    if not isinstance(rows, list) or not 2 <= len(rows) <= 100:
        raise ValueError("Use two to one hundred distinct, adjudicated examples")
    seen = set(exclude)
    keys = []
    corrected = harmed = positives = baseline = 0
    for row in rows:
        if (not isinstance(row, dict) or row.keys() != {"family", "input", "eligible"}
                or type(row["eligible"]) is not bool):
            raise ValueError("Supply family, inputs and a separate eligibility key")
        family = _digest(key(row["family"], "family").casefold())
        old, new, fingerprint = _check(row["input"])
        if family in seen or fingerprint in seen:
            raise ValueError("Duplicate or overlapping family or inputs")
        keys.extend([family, fingerprint])
        seen.update((family, fingerprint))
        truth = row["eligible"]
        positives += truth
        baseline += old == truth
        corrected += old != truth and new == truth
        harmed += old == truth and new != truth
    return dict(count=len(rows), ordinary_correct=baseline, corrected=corrected, harmed=harmed,
                specialist_correct=baseline + corrected - harmed, positives=positives,
                fixtures=_digest(rows)), keys


def _draft(db, case, now, *, gap, examples, expires_at, save_local):
    require_save(save_local)
    if gap != "cold-chain":
        raise ValueError("Only cold-chain certification is supported")
    expires = timestamp(expires_at)
    stats, keys = _compare(examples)
    if expires <= now or stats["corrected"] < 2 or stats["harmed"]:
        raise ValueError("Require repeated missed certificates and an active pilot period")
    if db.execute("""SELECT 1 FROM pilots WHERE case_id=? AND version=? AND expires>?
                     AND state!='retired'""", (case["id"], case["version"], now)).fetchone():
        raise ValueError("Retire the current pilot first")
    ref = uuid4().hex
    draft = json.dumps(dict(stats=stats, keys=keys))
    db.execute("INSERT INTO pilots VALUES(?,?,?,?,?,?,?,NULL,'draft')",
               (ref, case["id"], case["version"], now, expires, _code(), draft))
    return dict(pilot_id=ref, state="draft", role=ROLE.copy(), failures=stats)


def _operate(db, case, now, action, *, pilot_id, **args):
    row = db.execute("SELECT * FROM pilots WHERE id=? AND case_id=?",
                     (key(pilot_id, "pilot_id"), case["id"])).fetchone()
    if not row:
        raise ValueError("Unknown pilot")
    current = (row["version"] == case["version"] and row["created"] <= now < row["expires"]
               and row["code"] == _code() and row["state"] != "retired")
    if row["state"] != "retired" and now >= row["expires"]:
        db.execute("UPDATE pilots SET state='retired' WHERE id=?", (pilot_id,))
        revocations.remember(db, "retire-pilot", case["id"], pilot_id, now, case["version"])
        if action == "status" and not args:
            return dict(state="retired", current=False, expires=row["expires"])
        return jobs.RefusedJob("Pilot expired")
    if action == "status" and not args:
        return dict(state=row["state"], current=current, role=ROLE.copy(), expires=row["expires"],
                    comparison=json.loads(row["comparison"]) if row["comparison"] else None)
    if action == "retire" and args == {"confirm": "retire-pilot"}:
        db.execute("UPDATE pilots SET state='retired' WHERE id=?", (pilot_id,))
        revocations.remember(db, "retire-pilot", case["id"], pilot_id, now, case["version"])
        return dict(state="retired")
    if not current:
        raise ValueError("Pilot stale, expired or retired")
    if action == "evaluate" and row["state"] == "draft" and args.keys() == {"examples"}:
        stats, _ = _compare(args["examples"], json.loads(row["draft"])["keys"])
        gain = stats["corrected"] and not stats["harmed"] and 0 < stats["positives"] < stats["count"]
        state = "review" if gain else "rejected"
        stats["digest"] = _digest([pilot_id, row["code"], row["version"], row["expires"], stats])
        db.execute("UPDATE pilots SET state=?,comparison=? WHERE id=?",
                   (state, json.dumps(stats), pilot_id))
        return dict(state=state, comparison=stats)
    if action == "promote" and row["state"] == "review":
        if args == dict(confirm="approve-local-pilot", digest=json.loads(row["comparison"])["digest"]):
            db.execute("UPDATE pilots SET state='pilot' WHERE id=?", (pilot_id,))
            return dict(state="pilot")
    if action == "check" and row["state"] == "pilot" and args.keys() == {"sample"}:
        ordinary, candidate, _ = _check(args["sample"])
        return dict(ordinary=ordinary, certificate_screen=candidate, source_verified=False,
                    decision_authorized=False)
    raise ValueError("Invalid pilot transition or approval")


def handle(db, case, now, *, action, if_version, **args):
    if type(if_version) is not int or case["version"] != if_version:
        raise ValueError("Review the current case")
    if action == "draft":
        if args == {"gap": "unit-only"}:
            return dict(state="use_calculator", pilot_created=False)
        if args.get("gap") == "unit-only":
            raise ValueError("Supply the gap only")
        return _draft(db, case, now, **args)
    return _operate(db, case, now, action, **args)
