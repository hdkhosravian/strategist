"""Case-local source dependencies. Registration accepts metadata only."""
from .policy import key, require_save

SCHEMA = (
    """CREATE TABLE memory_sources (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        source_id TEXT NOT NULL, origin TEXT NOT NULL, state TEXT NOT NULL,
        registered TEXT NOT NULL, withdrawn TEXT,
        note_id TEXT UNIQUE REFERENCES notes(id) ON DELETE SET NULL,
        PRIMARY KEY(case_id,source_id)
    )""",
    """CREATE TABLE memory_edges (
        case_id TEXT NOT NULL, child TEXT NOT NULL, parent TEXT NOT NULL,
        PRIMARY KEY(case_id,child,parent),
        FOREIGN KEY(case_id,child) REFERENCES memory_sources(case_id,source_id) ON DELETE CASCADE,
        FOREIGN KEY(case_id,parent) REFERENCES memory_sources(case_id,source_id) ON DELETE CASCADE
    )""",
    "CREATE INDEX memory_dependents ON memory_edges(case_id,parent)",
    "PRAGMA user_version=10",
)

# UNION visits each source just once even when several paths reach it.
DESCENDANTS = """WITH RECURSIVE affected(id) AS (
    SELECT :source UNION
    SELECT e.child FROM memory_edges e JOIN affected a ON e.parent=a.id
    WHERE e.case_id=:case
)"""


def enabled(db):
    return db.execute("PRAGMA user_version").fetchone()[0] >= 10


def guard_manual(db, args):
    """Ordinary journal writes cannot replace a tracked source or its support."""
    if not enabled(db):
        return
    source = args.get("source")
    if not isinstance(source, str):
        raise ValueError("Expected a text source")
    for field in ("case_id", "note_id", "basis_id"):
        if args.get(field) is not None:
            key(args[field], field)
    if db.execute("""SELECT 1 FROM memory_sources WHERE case_id=? AND
                     (source_id=? OR note_id=? OR note_id=?) LIMIT 1""",
                  (args.get("case_id"), source.strip(), args.get("note_id"),
                   args.get("basis_id"))).fetchone():
        raise ValueError("Use source lineage for tracked material")


def _source(db, case_id, alias):
    row = db.execute("SELECT * FROM memory_sources WHERE case_id=? AND source_id=?",
                     (case_id, key(alias, "source_id"))).fetchone()
    if not row:
        raise ValueError("Unknown source in this case")
    return row


def _register(store, case_id, alias, now, *, origin, parents, if_version, save_local):
    require_save(save_local)
    if (origin not in ("observed", "synthetic", "derived") or not isinstance(parents, list)
            or bool(parents) != (origin == "derived")):
        raise ValueError("Only a derivation requires one or more parents")
    db = store.db
    if db.execute("SELECT 1 FROM memory_sources WHERE case_id=? AND source_id=?",
                  (case_id, alias)).fetchone():
        raise ValueError("Source already registered")
    prior = db.execute("""SELECT r.source FROM revisions r JOIN notes n ON n.id=r.note_id
                          WHERE n.case_id=?""", (case_id,))
    if any(row[0].strip() == alias for row in prior):
        raise ValueError("Alias already used by a journal note")
    inputs = [_source(db, case_id, p) for p in parents]
    if len(set(parents)) != len(parents) or any(row["registered"] > now for row in inputs):
        raise ValueError("Supply distinct existing sources available at registration")
    blocked = origin == "synthetic" or any(
        p["state"] in ("quarantined", "withdrawn") for p in inputs)
    state = "quarantined" if blocked else "registered"
    version = store._advance(case_id, if_version)
    db.execute("""INSERT INTO memory_sources(case_id,source_id,origin,state,registered)
                  VALUES(?,?,?,?,?)""", (case_id, alias, origin, state, now))
    db.executemany("INSERT INTO memory_edges(case_id,child,parent) VALUES(?,?,?)",
                   [(case_id, alias, p) for p in parents])
    return dict(source_id=alias, state=state, version=version)


def _trace(db, case_id, alias):
    params = dict(case=case_id, source=alias)
    affected = db.execute(DESCENDANTS + """
        SELECT source_id,origin,state,note_id,registered,withdrawn FROM memory_sources
        WHERE case_id=:case AND source_id IN (SELECT id FROM affected) ORDER BY rowid""", params)
    roots = db.execute("""WITH RECURSIVE ancestors(id) AS (
        SELECT :source UNION
        SELECT e.parent FROM memory_edges e JOIN ancestors a ON e.child=a.id WHERE e.case_id=:case
    ) SELECT source_id FROM memory_sources WHERE case_id=:case AND origin!='derived'
      AND source_id IN (SELECT id FROM ancestors) ORDER BY source_id""", params)
    return dict(roots=[r[0] for r in roots], affected=[dict(r) for r in affected])


def handle(store, case, now, *, action, source_id, **args):
    alias = key(source_id, "source_id")
    case_id = case["id"]
    if action == "register":
        if now < case["created"]:
            raise ValueError("Clock precedes the case")
        return _register(store, case_id, alias, now, **args)
    _source(store.db, case_id, alias)
    if action == "trace" and not args:
        return _trace(store.db, case_id, alias)
    raise ValueError("Invalid source action")
