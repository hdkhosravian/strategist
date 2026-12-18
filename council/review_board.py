"""One-owner payment-term rehearsal. No model or shared transcript."""
from hashlib import sha256
import json
from secrets import token_hex
from uuid import uuid4

from . import claims, jobs, revocations
from .policy import key, require_save

SCHEMA = (
    """CREATE TABLE boards (
        id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, created TEXT NOT NULL, deadline TEXT NOT NULL,
        closed TEXT, buyer TEXT NOT NULL, runway INTEGER NOT NULL, sources TEXT NOT NULL
    )""",
    """CREATE TABLE reviewers (
        board TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
        slot TEXT NOT NULL, digest TEXT UNIQUE NOT NULL, PRIMARY KEY(board,slot)
    )""",
    """CREATE TABLE board_messages (
        id TEXT PRIMARY KEY, board TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
        sender TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, source TEXT NOT NULL,
        at TEXT NOT NULL, UNIQUE(board,sender,kind,target),
        FOREIGN KEY(board,sender) REFERENCES reviewers(board,slot)
    )""",
    "PRAGMA user_version=7",
)


def _days(value):
    if type(value) is not int or not 0 <= value <= 36500:
        raise ValueError("Expected whole days between 0 and 36500")
    return value


def _digest(token):
    return sha256(key(token, "token").encode("ascii")).hexdigest()


def start(db, case, now, *, if_version, save_local, sources, buyer, runway):
    require_save(save_local)
    if type(if_version) is not int or if_version != case["version"] or now < case["created"]:
        raise ValueError("Review the current case")
    if not isinstance(sources, list) or not sources:
        raise ValueError("Supply the shared source register")
    register = {}
    for item in sources:
        if (not isinstance(item, dict) or item.keys() != {"id", "kind", "buyer", "family", "days"}
                or item["kind"] not in ("summary", "amendment")
                or key(item["id"], "id") in register):
            raise ValueError("Supply unique, scoped payment records")
        key(item["family"], "family")
        if item["buyer"] is not None:
            key(item["buyer"], "buyer")
        _days(item["days"])
        register[item["id"]] = item
    board_id = uuid4().hex
    deadline = jobs._after(now, 1200)
    db.execute("""INSERT INTO boards(id,case_id,version,created,deadline,buyer,runway,sources)
                  VALUES(?,?,?,?,?,?,?,?)""",
               (board_id, case["id"], if_version, now, deadline, key(buyer, "buyer"),
                _days(runway), json.dumps(register)))
    tokens = [token_hex(32) for _ in range(3)]
    db.executemany("INSERT INTO reviewers(board,slot,digest) VALUES(?,?,?)",
                   [(board_id, uuid4().hex, _digest(token)) for token in tokens])
    return dict(board_id=board_id, version=if_version, deadline=deadline, tokens=tokens,
                simulation=True, independent_review=False)


def _messages(db, board):
    return [dict(row) for row in db.execute("""SELECT id,sender,kind,target,source,at
        FROM board_messages WHERE board=? ORDER BY rowid""", (board["id"],))]


def _send(db, board, now, action, *, token, source, target=""):
    author = db.execute("SELECT slot FROM reviewers WHERE board=? AND digest=?",
                        (board["id"], _digest(token))).fetchone()
    if not author or key(source, "source") not in json.loads(board["sources"]):
        raise ValueError("Invalid reviewer or evidence")
    claims.check_target(_messages(db, board), json.loads(board["sources"]),
                        author[0], action, target, source)
    db.execute("""INSERT INTO board_messages(id,board,sender,kind,target,source,at)
                  VALUES(?,?,?,?,?,?,?)""",
               (uuid4().hex, board["id"], author[0], action, target, source, now))


def handle(db, case, now, *, board_id, action, clock_fault=False, **args):
    board = db.execute("SELECT * FROM boards WHERE id=? AND case_id=?",
                       (key(board_id, "board_id"), case["id"])).fetchone()
    if not board:
        raise ValueError("Unknown board for this case")
    state = board["closed"]
    if not state and (clock_fault or case["version"] != board["version"] or now < board["created"]):
        state = "stale"
    if not state and db.execute(
            "SELECT 1 FROM board_messages WHERE board=? AND at>? LIMIT 1", (board_id, now)
    ).fetchone():
        state = "stale"
    if not state and now >= board["deadline"]:
        state = "expired"
    result = dict(board_id=board_id, version=board["version"], deadline=board["deadline"],
                  simulation=True, independent_review=False)
    if state:
        if not board["closed"]:
            revocations.remember(db, "board-fence", case["id"], board_id, now, case["version"])
        db.execute("UPDATE boards SET closed=? WHERE id=?", (state, board_id))
        if action != "status" or args:
            return jobs.RefusedJob("Board closed")
        return dict(result, state=state)
    if action != "status":
        _send(db, board, now, action, **args)
        revocations.remember(db, "board-fence", case["id"], board_id, now, case["version"])
    elif args:
        raise ValueError("Unexpected status fields")
    messages = _messages(db, board)
    if len(messages) < 3:
        return dict(result, state="sealed")
    register = json.loads(board["sources"])
    return dict(result, state="revealed", claims=messages[:3], exchange=messages[3:],
                sources=register, buyer=board["buyer"],
                decision=claims.resolve(register, board["buyer"], board["runway"], messages))
