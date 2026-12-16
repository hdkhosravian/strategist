"""One owner-reviewed excerpt from an exact URL. No browser, network or model calls."""
from datetime import datetime, timedelta
import hashlib
import hmac
import json
import re
from uuid import uuid4

from .policy import key, require_save, text, timestamp


SCHEMA = """CREATE TABLE reader_requests (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    case_version INTEGER NOT NULL, url_hash TEXT NOT NULL, valid_from TEXT NOT NULL,
    expires_at TEXT NOT NULL, state TEXT NOT NULL, blocked_actions INTEGER NOT NULL DEFAULT 0,
    digest TEXT, accepted_at TEXT
)"""

REFUSALS = """CREATE TABLE reader_refusals (
    reader_id TEXT PRIMARY KEY REFERENCES reader_requests(id) ON DELETE CASCADE,
    count INTEGER NOT NULL, last_action TEXT NOT NULL, reason TEXT NOT NULL, last_at TEXT NOT NULL
)"""


class ClosedRequest(ValueError):
    """Signal a refusal after persisting the terminal state."""


def _url_hash(url):
    # Only canonical, simple public paths. No credentials, ports, search or fragment.
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    pattern = rf"https://((?:{label}[.])+[a-z]{{2,63}})(/[a-zA-Z0-9._~/-]*)"
    match = re.fullmatch(pattern, url) if isinstance(url, str) else None
    if (not match or "google" in match[1].split(".") or "//" in match[2]
            or any(part in (".", "..") for part in match[2].split("/"))):
        raise ValueError("Provide a plain HTTPS original page without search, credentials or parameters")
    return hashlib.sha256(url.encode()).hexdigest()


def _issue(db, case, now, *, url, if_version, save_local):
    require_save(save_local)
    if type(if_version) is not int or if_version != case["version"]:
        raise ValueError("Review the current case before requesting a page")
    url_hash = _url_hash(url)
    expiry = timestamp((datetime.fromisoformat(now) + timedelta(minutes=10)).isoformat())
    ref = uuid4().hex
    db.execute("""INSERT INTO reader_requests
        (id, case_id, case_version, url_hash, valid_from, expires_at, state)
        VALUES(?,?,?,?,?,?,'active')""", (ref, case["id"], if_version, url_hash, now, expiry))
    return dict(reader_id=ref, case_id=case["id"], url=url, expires_at=expiry, destination="local-only",
                purpose=case["purpose"], state="active")


def _load(db, case, now, ref):
    row = db.execute("SELECT * FROM reader_requests WHERE id=? AND case_id=?",
                     (key(ref, "reader_id"), case["id"])).fetchone()
    if row is None:
        raise ValueError("Unknown reader request for this case")
    state = row["state"]
    if state in ("active", "paused", "accepted"):
        if now >= row["expires_at"]:
            state = "expired"
        elif case["version"] != row["case_version"] or now < (row["accepted_at"] or row["valid_from"]):
            state = "stale"
    if state != row["state"]:
        db.execute("""UPDATE reader_requests SET state=?,
                      digest=CASE WHEN accepted_at IS NOT NULL THEN digest END WHERE id=?""", (state, ref))
        return _load(db, case, now, ref)
    return row


def _status(db, row, case):
    refusal = db.execute("""SELECT count,last_action,reason,last_at FROM reader_refusals
                            WHERE reader_id=?""", (row["id"],)).fetchone()
    return dict(reader_id=row["id"], state=row["state"], expires_at=row["expires_at"],
                refused=dict(refusal, disposition="not_admitted") if refusal else None,
                blocked_actions=row["blocked_actions"], digest=row["digest"],
                accepted_at=row["accepted_at"], purpose=case["purpose"], destination="local-only")


def _refuse(db, row, action, now):
    db.execute("""INSERT INTO reader_refusals(reader_id,count,last_action,reason,last_at)
                  VALUES(?,1,?,?,?) ON CONFLICT(reader_id) DO UPDATE SET
                  count=count+1, last_action=excluded.last_action,
                  reason=excluded.reason, last_at=excluded.last_at""",
               (row["id"], action, row["state"], now))
    return ClosedRequest("Reader request unavailable. No submitted content was admitted.")


def _digest(case, row, now, capture):
    fields = {"url", "title", "issuer", "locator", "excerpt", "captured_at",
              "access", "coverage", "tab_id", "document_id"}
    if not isinstance(capture, dict) or capture.keys() != fields:
        raise ValueError("Missing or unexpected selection fields")
    if _url_hash(capture["url"]) != row["url_hash"]:
        raise ValueError("The page changed. Issue a new request")
    key(capture["document_id"], "document_id")
    if type(capture["tab_id"]) is not int or capture["tab_id"] < 0:
        raise ValueError("Expected a browser tab identifier")
    if capture["coverage"] != "selection" or capture["access"] not in ("public", "member"):
        raise ValueError("Only a labeled selection from the original page is eligible")
    if not row["valid_from"] <= timestamp(capture["captured_at"]) <= now:
        raise ValueError("Capture outside the active review window")
    for field in ("issuer", "locator", "title", "excerpt"):
        if len(text(capture[field], field)) > (8000 if field == "excerpt" else 300):
            raise ValueError("Narrow the selection or shorten its metadata")

    binding = [row["id"], case["id"], case["version"], case["purpose"], row["valid_from"],
               row["expires_at"], "local-only", capture]
    return hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()


def _review(db, case, row, now, action, *, capture, digest=None, confirm=None):
    expected = _digest(case, row, now, capture)
    if action == "preview":
        if digest is not None or confirm is not None:
            raise ValueError("Preview does not accept a confirmation")
        db.execute("UPDATE reader_requests SET digest=? WHERE id=?", (expected, row["id"]))
    else:
        if (confirm != "accept-local" or not isinstance(digest, str)
                or not re.fullmatch(r"[a-f0-9]{64}", digest) or row["digest"] != expected
                or not hmac.compare_digest(digest, expected)):
            raise ValueError("Preview and confirm this exact selection first")
        db.execute("UPDATE reader_requests SET state='accepted', accepted_at=? WHERE id=?",
                   (now, row["id"]))
    # Browser identifiers only bind the review. Do not copy them into the extract.
    return {k: v for k, v in capture.items() if k not in ("tab_id", "document_id")}


def _accepted(db, case, now, ref, capture):
    row = _load(db, case, now, ref)
    if row["state"] != "accepted":
        raise _refuse(db, row, "table", now)
    if not hmac.compare_digest(row["digest"], _digest(case, row, now, capture)):
        raise ValueError("An exact, current and unrevoked local acceptance is required for every page")


def handle(db, case, now, *, action, **args):
    """Called under the journal write lock, including checks against the case version."""
    if action == "request":
        return _issue(db, case, now, **args)
    if action == "table":
        from .tables import review_table
        try:
            return review_table(lambda ref, capture: _accepted(db, case, now, ref, capture), **args)
        except ClosedRequest as refused:
            return refused
    ref = key(args.pop("reader_id", None), "reader_id")

    def load():
        return _load(db, case, now, ref)

    row = load()
    state = row["state"]
    if action in ("preview", "accept") and state != "active":
        return _refuse(db, row, action, now)
    if state in ("expired", "stale") and action not in ("status", "revoke"):
        return ClosedRequest("Reader request expired or stale. Request a fresh review.")
    if action in ("preview", "accept") and state == "active":
        selection = _review(db, case, row, now, action, **args)
        return dict(_status(db, load(), case), selection=selection, verified=False)
    if action == "resume" and args.pop("confirm", None) != "owner-returned":
        raise ValueError("Resume only after local owner confirmation")
    if args:
        raise ValueError("Unexpected reader fields")
    if action == "status":
        return _status(db, row, case)
    if action == "revoke":
        db.execute("""UPDATE reader_requests SET state='revoked',
                      digest=CASE WHEN accepted_at IS NOT NULL THEN digest END WHERE id=?""", (ref,))
    elif action == "resume" and state == "paused":
        db.execute("UPDATE reader_requests SET state='active', valid_from=? WHERE id=?", (now, ref))
    elif action == "blocked_action" and state == "active":
        db.execute("UPDATE reader_requests SET blocked_actions=blocked_actions+1 WHERE id=?", (ref,))
    elif state in ("active", "paused") and action in ("pause", "denied", "session_expired", "incomplete"):
        target = {"pause": "paused", "denied": "inaccessible"}.get(action, "partial")
        db.execute("UPDATE reader_requests SET state=?, digest=NULL WHERE id=?", (target, ref))
    else:
        raise ValueError("Reader action unavailable for current state")
    return _status(db, load(), case)
