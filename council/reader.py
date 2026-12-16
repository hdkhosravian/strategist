"""One owner-reviewed excerpt from an exact URL. No browser, network or model calls."""
from datetime import datetime, timedelta
import hashlib
import re
from uuid import uuid4

from .policy import key, require_save, timestamp


SCHEMA = """CREATE TABLE reader_requests (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    case_version INTEGER NOT NULL, url_hash TEXT NOT NULL, valid_from TEXT NOT NULL,
    expires_at TEXT NOT NULL, state TEXT NOT NULL, blocked_actions INTEGER NOT NULL DEFAULT 0,
    digest TEXT, accepted_at TEXT
)"""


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
    return dict(reader_id=ref, url=url, expires_at=expiry, destination="local-only",
                purpose=case["purpose"], state="active")


def _status(row, case, now):
    state = row["state"]
    if state in ("active", "paused"):
        if now >= row["expires_at"]:
            state = "expired"
        elif case["version"] != row["case_version"] or now < row["valid_from"]:
            state = "stale"
    return dict(reader_id=row["id"], state=state, expires_at=row["expires_at"],
                blocked_actions=row["blocked_actions"], digest=row["digest"],
                accepted_at=row["accepted_at"], purpose=case["purpose"], destination="local-only")


def handle(db, case, now, *, action, **args):
    """Called under the journal write lock, including checks against the case version."""
    if action == "request":
        return _issue(db, case, now, **args)
    ref = key(args.pop("reader_id", None), "reader_id")

    def load():
        row = db.execute("SELECT * FROM reader_requests WHERE id=? AND case_id=?",
                         (ref, case["id"])).fetchone()
        if row is None:
            raise ValueError("Unknown reader request for this case")
        return row

    row = load()
    status = _status(row, case, now)
    state = status["state"]
    if action == "resume" and args.pop("confirm", None) != "owner-returned":
        raise ValueError("Resume only after local owner confirmation")
    if args:
        raise ValueError("Unexpected reader fields")
    if action == "status":
        return status
    if action == "revoke":
        db.execute("UPDATE reader_requests SET state='revoked' WHERE id=?", (ref,))
    elif action == "resume" and state == "paused":
        db.execute("UPDATE reader_requests SET state='active', valid_from=? WHERE id=?", (now, ref))
    elif action == "blocked_action" and state == "active":
        db.execute("UPDATE reader_requests SET blocked_actions=blocked_actions+1 WHERE id=?", (ref,))
    elif state in ("active", "paused") and action in ("pause", "denied", "session_expired", "incomplete"):
        target = {"pause": "paused", "denied": "inaccessible"}.get(action, "partial")
        db.execute("UPDATE reader_requests SET state=? WHERE id=?", (target, ref))
    else:
        raise ValueError("Reader action unavailable for current state")
    return _status(load(), case, now)
