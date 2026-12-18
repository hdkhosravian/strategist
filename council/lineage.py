"""Case-local source dependencies. Registration accepts metadata only."""
from .policy import key, mechanism, require_save, timestamp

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


def guard_origin(db, alias):
    """Opaque task identifiers are never evidence of a field observation."""
    if alias.startswith("sim-") and len(alias) in (36, 52):
        raise ValueError("Scenario capabilities are never field evidence")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    for minimum, table in ((4, "jobs"), (5, "simulation_tasks"), (6, "simulation_attempts"),
                           (7, "board_messages")):
        if version >= minimum and db.execute("SELECT 1 FROM " + table + " WHERE id=?",
                                             (alias,)).fetchone():
            raise ValueError("A task or message handle cannot authenticate field evidence")


def guard_retired(db, case_id, alias):
    from .revocations import source_key
    if db.execute("""SELECT 1 FROM protection.revocations WHERE case_id=?
                     AND action IN ('delete-lineage','withdraw-source','quarantine-source') AND target=? LIMIT 1""",
                  (case_id, source_key(case_id, alias))).fetchone():
        raise ValueError("Use a fresh source identifier")


def guard_manual(db, args):
    """Ordinary journal writes cannot replace a tracked source or its support."""
    source = args.get("source")
    if isinstance(source, str) and (args.get("kind") in ("observation", "outcome")
                                   or source.strip().startswith("sim-")):
        guard_origin(db, source.strip())
    if not isinstance(source, str):
        raise ValueError("Expected a text source")
    for field in ("case_id", "note_id", "basis_id"):
        if args.get(field) is not None:
            key(args[field], field)
    guard_retired(db, args.get("case_id"), source.strip())
    if not enabled(db):
        return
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
    if (origin not in ("observed", "synthetic", "derived", "aggregate") or not isinstance(parents, list)
            or bool(parents) != (origin == "derived")):
        raise ValueError("Only a derivation requires one or more parents")
    db = store.db
    guard_retired(db, case_id, alias)
    if origin in ("observed", "aggregate"):
        guard_origin(db, alias)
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
        p["origin"] == "aggregate" or p["state"] in ("quarantined", "withdrawn") for p in inputs)
    state = "quarantined" if blocked else "registered"
    version = store._advance(case_id, if_version, now)
    db.execute("""INSERT INTO memory_sources(case_id,source_id,origin,state,registered)
                  VALUES(?,?,?,?,?)""", (case_id, alias, origin, state, now))
    db.executemany("INSERT INTO memory_edges(case_id,child,parent) VALUES(?,?,?)",
                   [(case_id, alias, p) for p in parents])
    if blocked or origin == "aggregate":
        # Even a restore preceding registration must not turn a simulation into a fresh root.
        from . import revocations
        revocations.remember(db, "quarantine-source", case_id, revocations.source_key(case_id, alias),
                             now, version)
    return dict(source_id=alias, state=state, version=version)


def _metadata(db, case_id, alias=None):
    if not enabled(db):
        return []
    prefix = DESCENDANTS if alias else ""
    restrict = "AND s.source_id IN (SELECT id FROM affected)" if alias else ""
    rows = db.execute(prefix + f"""
        SELECT s.source_id,s.origin,s.state,s.note_id,s.registered,s.withdrawn,e.parent
        FROM memory_sources s LEFT JOIN memory_edges e
          ON e.case_id=s.case_id AND e.child=s.source_id
        WHERE s.case_id=:case {restrict} ORDER BY s.rowid,e.parent""",
        dict(case=case_id, source=alias))
    result = {}
    for row in rows:
        item = dict(row)
        parent = item.pop("parent")
        entry = result.setdefault(item["source_id"], dict(item, parents=[]))
        if parent:
            entry["parents"].append(parent)
    return list(result.values())


def inventory(db, case):
    return dict(version=case["version"], sources=_metadata(db, case["id"]))


def _trace(db, case_id, alias):
    params = dict(case=case_id, source=alias)
    roots = db.execute("""WITH RECURSIVE ancestors(id) AS (
        SELECT :source UNION
        SELECT e.parent FROM memory_edges e JOIN ancestors a ON e.child=a.id WHERE e.case_id=:case
    ) SELECT source_id FROM memory_sources WHERE case_id=:case AND origin!='derived'
      AND source_id IN (SELECT id FROM ancestors) ORDER BY source_id""", params)
    return dict(roots=[r[0] for r in roots], affected=_metadata(db, case_id, alias))


def _parents(db, case_id, alias, now, end, share):
    rows = db.execute("""SELECT p.source_id,p.note_id,p.state,r.recorded,r.valid_until,r.share_until
        FROM memory_edges e JOIN memory_sources p ON p.case_id=e.case_id AND p.source_id=e.parent
        LEFT JOIN revisions r ON r.note_id=p.note_id
        WHERE e.case_id=? AND e.child=?""", (case_id, alias))
    parents = {}
    for p in rows:
        if (p["state"] != "admitted" or not p["recorded"] or p["recorded"] > now
                or (p["valid_until"] and (not end or end > p["valid_until"]))
                or (share and (not p["share_until"] or share > p["share_until"]))):
            raise ValueError("Check parent admission, expiry and sharing limits")
        parents[p["source_id"]] = p["note_id"]
    return parents


def _admit(store, row, now, *, if_version, save_local, confirm, kind, body, mechanism,
           share_until=None, valid_until=None, basis=None, exception=None):
    require_save(save_local)
    if (confirm != "admit-local" or row["state"] != "registered" or now < row["registered"]):
        raise ValueError("Only a reviewed, eligible source can enter the journal")
    allowed = {"observed": ("observation", "outcome", "dissent", "counterexample"),
               "derived": ("belief", "dissent", "recommendation", "lesson")}
    if kind not in allowed.get(row["origin"], ()):
        raise ValueError("Note kind incompatible with source origin")
    end = timestamp(valid_until) if valid_until is not None else None
    share = timestamp(share_until) if share_until is not None else None
    if end and (end <= now or (share and share > end)):
        raise ValueError("Use a current validity window that covers sharing")
    case_id, alias = row["case_id"], row["source_id"]
    parents = _parents(store.db, case_id, alias, now, end, share)
    basis_id = None
    if kind == "lesson":
        basis_id = parents.get(key(basis, "basis"))
        if not basis_id:
            raise ValueError("Cite an immediate parent as the lesson basis")
    elif basis is not None:
        raise ValueError("Only lessons can cite a basis")
    # Use the journal's kind, scope, revision and expiry checks. Ordinary
    # record/revise requests cannot modify this binding once it is installed.
    result = store._record("record", now, case_id=case_id, if_version=if_version, save_local=True,
                           source=alias, kind=kind, body=body, mechanism=mechanism,
                           valid_until=end, share_until=share, basis_id=basis_id, exception=exception)
    store.db.execute("""UPDATE memory_sources SET state='admitted',note_id=?
                        WHERE case_id=? AND source_id=?""", (result["note_id"], case_id, alias))
    return dict(result, state="admitted")


def _withdraw(store, row, now, *, if_version, save_local, confirm):
    require_save(save_local)
    if confirm != "withdraw-source" or row["state"] not in ("registered", "admitted"):
        raise ValueError("Confirm withdrawal of a current source")
    case_id, alias = row["case_id"], row["source_id"]
    version = store._advance(case_id, if_version, now)
    withdraw_tree(store.db, case_id, alias, now)
    return dict(version=version, **_trace(store.db, case_id, alias))


def withdraw_tree(db, case_id, alias, now):
    db.execute(DESCENDANTS + """
        UPDATE memory_sources SET state='withdrawn',withdrawn=:now
        WHERE case_id=:case AND source_id IN (SELECT id FROM affected)
              AND state IN ('registered','admitted')""", dict(case=case_id, source=alias, now=now))


def _forget(store, row, now, *, if_version, save_local, confirm):
    require_save(save_local)
    if confirm != "delete-lineage":
        raise ValueError("Trace first and confirm deletion of the entire dependent set")
    case_id, alias = row["case_id"], row["source_id"]
    version = store._advance(case_id, if_version, now)
    removed = erase_tree(store.db, case_id, alias)
    return dict(version=version, deleted_sources=removed, scope="active local journal only")


def erase_tree(db, case_id, alias):
    affected = _trace(db, case_id, alias)["affected"]
    # Materialize before deletion so cascading edges cannot hide further descendants.
    db.executemany("DELETE FROM notes WHERE case_id=? AND id=?",
                   [(case_id, r["note_id"]) for r in affected if r["note_id"]])
    db.executemany("DELETE FROM memory_sources WHERE case_id=? AND source_id=?",
                   [(case_id, r["source_id"]) for r in affected])
    return len(affected)


def forget_leaf(db, case_id, note_id):
    if not enabled(db):
        return
    row = db.execute("SELECT source_id FROM memory_sources WHERE case_id=? AND note_id=?",
                     (case_id, note_id)).fetchone()
    if row:
        if db.execute("SELECT 1 FROM memory_edges WHERE case_id=? AND parent=?",
                      (case_id, row[0])).fetchone():
            raise ValueError("Trace dependencies before deleting this source and its descendants")
        db.execute("DELETE FROM memory_sources WHERE case_id=? AND note_id=?", (case_id, note_id))
        return row[0]


def handle(store, case, now, *, action, source_id, **args):
    alias = key(source_id, "source_id")
    case_id = case["id"]
    if action == "register":
        if now < case["created"]:
            raise ValueError("Clock precedes the case")
        return _register(store, case_id, alias, now, **args)
    row = _source(store.db, case_id, alias)
    if action == "admit":
        if mechanism(args.get("mechanism")) == "execution":
            raise ValueError("Use reviewed execution records")
        return _admit(store, row, now, **args)
    if action == "withdraw":
        return _withdraw(store, row, now, **args)
    if action == "forget":
        return _forget(store, row, now, **args)
    if action == "trace" and not args:
        return _trace(store.db, case_id, alias)
    raise ValueError("Invalid source action")


def excluded_descendants(db, scope, purpose):
    """Do not reuse paraphrases after an objective change or expose execution data."""
    return {r[0] for r in db.execute("""WITH RECURSIVE blocked(case_id, alias) AS (
        SELECT s.case_id,s.source_id FROM memory_sources s JOIN cases c ON c.id=s.case_id
        JOIN notes n ON n.id=s.note_id JOIN revisions r ON r.note_id=n.id
        WHERE c.scope=? AND c.purpose=? AND (n.mechanism='execution' OR
          EXISTS (SELECT 1 FROM protection.revocations m WHERE m.case_id=n.case_id
            AND m.action='suspend-question' AND m.target=n.id) OR
          (n.kind='recommendation' AND EXISTS (SELECT 1 FROM protection.revocations m
           WHERE m.case_id=n.case_id AND m.action='close-roundtable' AND m.version>r.version)))
        UNION SELECT e.case_id,e.child FROM memory_edges e JOIN blocked b
          ON e.case_id=b.case_id AND e.parent=b.alias)
        SELECT s.note_id FROM memory_sources s JOIN blocked b
        ON b.case_id=s.case_id AND b.alias=s.source_id""", (scope, purpose))}
