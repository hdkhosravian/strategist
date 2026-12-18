"""Single-owner SQLite journal. No automatic import, model access or remote sync."""
from contextlib import contextmanager, closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import stat
import time
from uuid import uuid4

from . import decision, hermes_adapter, jobs, lessons, lineage, outcomes, provider_sim, reader, review_board
from . import continuity, experience, mandate, panel, revocations, settlement, specialists, wave
from . import registry
from .recall import focus
from .simulation import journal as scenarios
from .policy import bounded, encode_result, key, mechanism as normalize, require_save, text, timestamp

KINDS = {"constraint", "preference", "observation", "belief", "forecast", "dissent",
         "recommendation", "action", "outcome", "lesson", "counterexample"}

# Case version is an optimistic lock. Knowledge time is assigned inside the write lock.
SCHEMA = (
    """CREATE TABLE cases (
        id TEXT PRIMARY KEY, scope TEXT NOT NULL, purpose TEXT NOT NULL,
        language TEXT NOT NULL, question TEXT NOT NULL, created TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 1
    )""",
    "CREATE INDEX scopes ON cases(scope, purpose)",
    """CREATE TABLE notes (
        id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, mechanism TEXT NOT NULL,
        basis_id TEXT REFERENCES notes(id) ON DELETE CASCADE
    )""",
    "CREATE INDEX notes_by_case ON notes(case_id, kind, mechanism)",
    """CREATE TABLE revisions (
        note_id TEXT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        version INTEGER NOT NULL, recorded TEXT NOT NULL, valid_from TEXT NOT NULL,
        valid_until TEXT, share_until TEXT, body TEXT NOT NULL, source TEXT NOT NULL,
        exception TEXT, basis_version INTEGER, PRIMARY KEY (note_id, version)
    )""",
    "PRAGMA user_version=1",
)


EXTENSIONS = {4: jobs.SCHEMA, 5: provider_sim.SCHEMA, 6: hermes_adapter.SCHEMA,
              7: review_board.SCHEMA, 8: decision.SCHEMA, 9: outcomes.SCHEMA, 10: lineage.SCHEMA,
              11: lessons.SCHEMA, 12: continuity.SCHEMA, 13: mandate.SCHEMA, 14: wave.SCHEMA,
              15: specialists.SCHEMA, 16: settlement.SCHEMA, 17: scenarios.SCHEMA, 18: registry.SCHEMA}


def _extend(db, target, create):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version < target and not create:
        raise ValueError("No records of this kind in the journal")
    for number in range(version + 1, target + 1):
        for sql in EXTENSIONS[number]:
            db.execute(sql)


def _private(path, directory=False):
    mode = path.lstat().st_mode
    if not (stat.S_ISDIR(mode) if directory else stat.S_ISREG(mode)):
        raise ValueError("Expected a private directory or regular database file, without links")
    if os.name == "posix" and (mode & 0o077 or path.stat().st_uid != os.getuid()):
        raise ValueError("Ledger paths must be owner-only")
    if not directory and path.stat().st_nlink != 1:
        raise ValueError("Refusing a linked ledger file")


@contextmanager
def ledger(home, *, clock=lambda: datetime.now(timezone.utc)):
    """Use a dedicated directory outside the Hermes workspace."""
    _private(Path(home), directory=True)
    folder = Path(home) / "private"
    folder.mkdir(mode=0o700, exist_ok=True)
    _private(folder, directory=True)
    path = folder / "council.sqlite3"
    history = Path(home) / "revocations.sqlite3"
    for file in (path, history):
        try:
            fd = os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        _private(file)
    if path.stat().st_dev != history.stat().st_dev:
        raise ValueError("Keep the journal and revocations on the same local filesystem")
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        revocations.attach(db, history)
        with db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                    raise ValueError("Refusing to initialize an unrelated database")
                for statement in SCHEMA:
                    db.execute(statement)
            if version in (1, 2, 3, *EXTENSIONS):
                # user_version is not an application identifier. Only migrate
                # the original journal definitions, leaving other files alone.
                tables = db.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL")
                actual = {" ".join(row[0].split()) for row in tables}
                expected = {" ".join(sql.split()) for sql in SCHEMA if sql.startswith("CREATE ")}
                if version >= 2:
                    expected.add(" ".join(reader.SCHEMA.split()))
                if version >= 3:
                    expected.add(" ".join(reader.REFUSALS.split()))
                for number, schema in EXTENSIONS.items():
                    if version >= number:
                        expected.update(" ".join(sql.split()) for sql in schema
                                        if sql.startswith("CREATE "))
                cursor = "CREATE TABLE privacy_cursor (token TEXT PRIMARY KEY)"
                if actual - {cursor} != expected:
                    raise ValueError("Refusing to migrate an unrelated or modified database")
            if version in (0, 1):
                db.execute(reader.SCHEMA)
            if version in (0, 1, 2):
                db.execute(reader.REFUSALS)
                db.execute("PRAGMA user_version=3")
            elif version not in (3, *EXTENSIONS):
                raise ValueError("Unsupported ledger schema")
            revocations.recover(db)
            for schema in ("main", "protection"):
                if (db.execute(f"PRAGMA {schema}.integrity_check").fetchone()[0] != "ok"
                        or db.execute(f"PRAGMA {schema}.foreign_key_check").fetchone()):
                    raise ValueError("Invalid journal integrity or foreign keys")
        yield Ledger(db, clock, Path(home))


class Ledger:
    def __init__(self, db, clock, home=None):
        self.home = home
        self.db = db
        self.clock = clock

    def observe(self, op, action=None):
        """Under the writer lock. The latest time survives a main-file restore."""
        now = timestamp(self.clock().isoformat())
        last = self.db.execute("""SELECT recorded FROM protection.revocations
            WHERE action='clock' ORDER BY serial DESC LIMIT 1""").fetchone()
        if last:
            floor = last[0]
        else:
            # Bootstrap existing journals from recorded knowledge, never effective dates.
            floor = self.db.execute("""SELECT max(at) FROM (
                SELECT max(recorded) at FROM revisions UNION ALL SELECT max(created) FROM cases
            )""").fetchone()[0] or now
        if not last or now > floor:
            revocations.remember(self.db, "clock", None, None, max(now, floor), None)
        self.clock_fault = now < floor
        if self.clock_fault:
            # A fault must never prevent revocation or create earlier evidence.
            if op in ("view", "recall"):
                return now
            if (op in ("forget", "inventory") or op == "board" and action != "open"
                    or action in ("cancel", "revoke", "withdraw", "forget", "rollback", "invalidate")
                    or op in ("job", "reader", "provider_sim") and action in ("status", "list", "pending")
                    or op == "provider_sim" and action == "start"):
                return floor
            raise ValueError("Clock rollback. Correct the clock before continuing.")
        return now

    def execute(self, request):
        if not isinstance(request, dict):
            raise ValueError("Expected one JSON request")
        bounded(request)
        args = request.copy()
        op = args.pop("op", None)
        if op in ("wave", "panel"):
            try:
                return (wave if op == "wave" else panel).run(self, **args)
            except TypeError as exc:
                raise ValueError("Invalid wave fields") from exc
        commands = {"create": self._create, "record": self._record, "revise": self._record,
                    "view": self._view, "recall": self._view, "forget": self._forget,
                    "inventory": self._inventory, "reader": self._reader, "job": self._job,
                    "provider_sim": self._provider_sim, "board": self._board,
                    "weekly": self._weekly, "forecast": self._forecast,
                    "lineage": self._lineage, "lesson": self._lesson,
                    "continuity": self._continuity, "budget": self._budget, "terms": self._terms,
                    "mandate": self._mandate, "specialist": self._specialist,
                    "settlement": self._settlement, "experience": self._experience,
                    "scenario": self._scenario, "improvement": self._improvement}
        if not isinstance(op, str) or op not in commands:
            raise ValueError("Unknown case operation")
        if (op == "record" and "note_id" in args) or (op == "revise" and not args.get("note_id")):
            raise ValueError("Use revise with a note_id or record without one")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            began = time.monotonic()
            now = self.observe(op, args.get("action"))
            self.db.execute("SAVEPOINT request")
            try:
                if op in ("record", "revise"):
                    lineage.guard_manual(self.db, args)
                if op in ("job", "provider_sim"):
                    version = self.db.execute("PRAGMA user_version").fetchone()[0]
                    if version >= 4:
                        jobs.refresh(self.db, now)
                    if version >= 5:
                        provider_sim.refresh(self.db, now)
                    result = jobs.recoverable(self.db, commands[op], op, now, args)
                else:
                    result = commands[op](op, now, **args)
                if not isinstance(result, ValueError):
                    encode_result(result)
                    if (time.monotonic() - began > 20 and op != "forget" and args.get("action")
                            not in ("withdraw", "cancel", "revoke", "invalidate", "rollback", "forget")):
                        raise ValueError("Journal request exceeded the publication deadline")
            except (TypeError, ValueError) as exc:
                # A refusal rolls back the operation but not the observed clock.
                latest = self.db.execute("""SELECT recorded FROM protection.revocations
                    WHERE action='clock' ORDER BY serial DESC LIMIT 1""").fetchone()
                self.db.execute("ROLLBACK TO request")
                if latest and latest[0] > now and not self.clock_fault:
                    revocations.remember(self.db, "clock", None, None, latest[0], None)
                result = exc if isinstance(exc, ValueError) else ValueError("Missing or unexpected request fields")
            self.db.execute("RELEASE request")
        if isinstance(result, ValueError):
            raise result
        return result

    def _improvement(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 18, action in ("authorize", "diagnose", "register_warnings"))
        return registry.handle(self, case, now, action=action, **args)

    def _scenario(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 17, action == "prepare")
        return scenarios.handle(self, case, now, action=action, **args)

    def _experience(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        if action in ("observe", "handoffs", "candidate"):
            _extend(self.db, 10, False)
        if action == "debrief":
            _extend(self.db, 9, False)
        return experience.handle(self, case, now, action=action, **args)

    def _settlement(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 16, action in ("plan", "notice"))
        return settlement.handle(self, case, now, action=action, **args)

    def _specialist(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        if action != "draft" or args.get("gap") != "unit-only":
            _extend(self.db, 15, action == "draft")
        return specialists.handle(self.db, case, now, action=action, **args)

    def _mandate(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        if action != "preview":
            _extend(self.db, 13, action == "change")
        return mandate.handle(self, case, now, action=action, **args)

    def _continuity(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 12, action in ("grant", "check") and args.get("save_local") is True)
        return continuity.handle(self, case, now, action=action, **args)

    def _terms(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        if action != "preview":
            _extend(self.db, 12, action == "export" and args.get("save_local") is True)
        return continuity.terms(self, case, now, action=action, **args)

    def _budget(self, op, now, *, case_id, **args):
        return continuity.reconcile(self, self._case(case_id), now, **args)

    def _lesson(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 11, action in ("review", "coverage"))
        return lessons.handle(self, case, now, action=action, **args)

    def _lineage(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        if action == "list" and not args:
            return lineage.inventory(self.db, case)
        _extend(self.db, 10, action == "register")
        if action == "forget":
            before = revocations.counts(self.db, case_id)
            affected = lineage._metadata(self.db, case_id, key(args.get("source_id"), "source_id"))
        result = lineage.handle(self, case, now, action=action, **args)
        if action in ("forget", "withdraw"):
            # A restored journal can predate the entire source graph.
            if action == "withdraw":
                affected = result["affected"]
            for item in affected:
                target = revocations.source_key(case_id, item["source_id"])
                revocations.remember(self.db, args["confirm"], case_id, target, now, result["version"])
            if action == "forget":
                result["inventory"] = revocations.receipt(self.db, case_id, before)
        return result

    def _forecast(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 9, action == "freeze")
        return outcomes.handle(self.db, case, now, action=action, **args)

    def _weekly(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 8, action == "open")
        return decision.handle(self.db, case, now, action=action, **args)

    def _board(self, op, now, *, case_id, action, **args):
        case = self._case(case_id)
        _extend(self.db, 7, action == "open")
        if "clock_fault" in args:
            raise ValueError("Unexpected board field")
        if action == "open":
            return review_board.start(self.db, case, now, **args)
        return review_board.handle(self.db, case, now, action=action, clock_fault=self.clock_fault, **args)

    def _provider_sim(self, op, now, args):
        if args.get("action") == "pending" and args.keys() == {"action", "case_id"}:
            return provider_sim.pending(self.db, self._case(args["case_id"])["id"])
        return provider_sim.handle(self, now, **args)

    def _job(self, op, now, args):
        case_id = args.pop("case_id", None)
        return jobs.handle(self.db, self._case(case_id), now, **args)

    def _reader(self, op, now, *, case_id, **args):
        return reader.handle(self.db, self._case(case_id), now, **args)

    def _create(self, op, now, *, scope, purpose, language, question, save_local=False):
        require_save(save_local)
        key(scope, "scope")
        key(purpose, "purpose")
        text(question, "question")
        if language not in ("en", "fa"):
            raise ValueError("language must be en or fa")
        case_id = uuid4().hex
        self.db.execute("""INSERT INTO cases(id,scope,purpose,language,question,created)
                           VALUES(?,?,?,?,?,?)""", (case_id, scope, purpose, language, question, now))
        return {"case_id": case_id, "version": 1, "recorded": now}

    def _inventory(self, op, now, *, scope, purpose):
        """Locate saved IDs, including inactive notes, without reading their content."""
        cases = self.db.execute("""
            SELECT id AS case_id, created, language, version FROM cases
             WHERE scope=? AND purpose=? ORDER BY created, id
        """, (key(scope, "scope"), key(purpose, "purpose")))
        result = []
        for case in cases:
            notes = self.db.execute("""
                SELECT id AS note_id, kind FROM notes WHERE case_id=? ORDER BY id
            """, (case["case_id"],))
            result.append({**dict(case), "notes": [dict(row) for row in notes]})
        return {"cases": result}

    def _case(self, case_id):
        row = self.db.execute("SELECT * FROM cases WHERE id=?", (key(case_id, "case_id"),)).fetchone()
        if row is None:
            raise ValueError("Unknown case")
        return row

    def _advance(self, case_id, if_version, now):
        if type(if_version) is not int or self._case(case_id)["version"] != if_version:
            raise ValueError("Stale or invalid version. Read the case and reconcile before retrying.")
        if self.db.execute("PRAGMA user_version").fetchone()[0] >= 18:
            from .registry.lineage import preserve
            preserve(self.db, case_id, now, if_version)
            removed = self.db.execute("DELETE FROM improvements WHERE case_id=?", (case_id,))
            if removed.rowcount:
                revocations.remember(self.db, "invalidate-improvements", case_id, None, now, if_version)
        reader.invalidate(self.db, case_id, if_version, now)
        if self.db.execute("PRAGMA user_version").fetchone()[0] >= 17:
            scenarios.invalidate(self.db, case_id, now)
        if (self.db.execute("PRAGMA user_version").fetchone()[0] >= 13
                and self.db.execute("""SELECT 1 FROM mandates
                    WHERE case_id=? AND version=? AND mode='roundtable'""",
                                    (case_id, if_version)).fetchone()):
            revocations.remember(self.db, "close-roundtable", case_id, None, now, if_version + 1)
        self.db.execute("UPDATE cases SET version=version+1 WHERE id=?", (case_id,))
        return if_version + 1

    def _record(self, op, now, *, case_id, if_version, body, source, kind, mechanism,
                save_local=False, note_id=None, valid_from=None, valid_until=None,
                share_until=None, exception=None, basis_id=None):
        require_save(save_local)
        text(body, "body")
        text(source, "source")
        if kind not in KINDS:
            raise ValueError("Unknown note kind")
        basis_version = None
        if kind == "lesson":
            text(exception, "exception")
            if valid_until is None:
                raise ValueError("A provisional lesson needs valid_until and an exception")
            basis_version = self._basis(case_id, key(basis_id, "basis_id"), now)
        elif exception is not None or basis_id is not None:
            raise ValueError("Only lessons have exception and basis_id fields")
        tag = normalize(mechanism)
        if tag == "supplier-terms" and share_until is not None:
            raise ValueError("Supplier terms require a local field projection")
        start = now if valid_from is None else timestamp(valid_from)
        end = None if valid_until is None else timestamp(valid_until)
        share = None if share_until is None else timestamp(share_until)
        if end and end <= start:
            raise ValueError("valid_until must be after valid_from")
        if share and share <= now:
            raise ValueError("Cross-case sharing must expire in the future")
        version = self._advance(case_id, if_version, now)
        if op == "record":
            note_id = uuid4().hex
            self.db.execute("INSERT INTO notes VALUES(?,?,?,?,?)",
                            (note_id, case_id, kind, tag, basis_id))
        else:
            row = self.db.execute("""SELECT 1 FROM notes WHERE id=? AND case_id=?
                                     AND kind=? AND mechanism=? AND basis_id IS ?""",
                                  (key(note_id, "note_id"), case_id, kind, tag, basis_id)).fetchone()
            if row is None:
                raise ValueError("Revision must match the original case, kind, mechanism and basis")
        self.db.execute("""INSERT INTO revisions
            (note_id,version,recorded,valid_from,valid_until,share_until,body,source,exception,basis_version)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (note_id, version, now, start, end, share, body, source, exception, basis_version))
        if (tag in ("price-response", "supplier-switch", "handoff")
                and kind in ("observation", "outcome", "counterexample") and lineage.enabled(self.db)):
            # An adverse observation must survive restoring the pre-observation case.
            for row in self.db.execute("""SELECT n.id FROM notes n JOIN memory_sources s ON s.note_id=n.id
                    WHERE n.case_id=? AND n.kind='lesson' AND n.mechanism=? AND s.state='admitted'
                    AND NOT EXISTS (SELECT 1 FROM protection.revocations p WHERE p.target=n.id
                                    AND p.action='suspend-question')""", (case_id, tag)).fetchall():
                revocations.remember(self.db, "suspend-question", case_id, row[0], now, version)
        if op == "revise":
            if self.db.execute("PRAGMA user_version").fetchone()[0] >= 12:
                self.db.execute("DELETE FROM projections WHERE note_id=?", (note_id,))
            revocations.remember(self.db, op, case_id, note_id, now, version)
        return {"case_id": case_id, "note_id": note_id, "version": version, "recorded": now}

    def _basis(self, case_id, basis_id, now):
        """A lesson must name a current observation or outcome in the same case."""
        row = self.db.execute("""
            SELECT r.version, r.valid_from, r.valid_until FROM revisions r
              JOIN notes n ON r.note_id=n.id
             WHERE n.case_id=? AND n.id=? AND n.kind IN ('observation','outcome')
               AND r.valid_from<=? AND r.recorded<=?
             ORDER BY r.version DESC LIMIT 1
        """, (key(case_id, "case_id"), basis_id, now, now)).fetchone()
        if (basis_id in revocations.missing_revisions(self.db, case_id)
                or row is None or row["valid_from"] > now
                or (row["valid_until"] and row["valid_until"] <= now)):
            raise ValueError("A lesson needs a current observation or outcome from this case")
        return row["version"]

    def _view(self, op, now, *, case_id, known_at=None, valid_at=None, mechanisms=None,
              query=None, limit=None):
        case = self._case(case_id)
        cutoff = now if known_at is None else timestamp(known_at)
        effective = cutoff if valid_at is None else timestamp(valid_at)
        if cutoff > now or cutoff < case["created"]:
            raise ValueError("Knowledge cutoff must fall between case creation and now")
        if op == "view" and any(v is not None for v in (mechanisms, query, limit)):
            raise ValueError("Use recall for cross-case searches")
        if limit is not None and query is None:
            raise ValueError("limit requires a query")
        if mechanisms is not None and not isinstance(mechanisms, list):
            raise ValueError("mechanisms must be a list of tags")
        tags = {normalize(v) for v in (mechanisms or [])}
        # Permanent withdrawal takes priority over historical replay.
        visibility = ""
        if lineage.enabled(self.db):
            visibility = """AND NOT EXISTS (SELECT 1 FROM memory_sources s
                            WHERE s.note_id=n.id AND s.state!='admitted')"""
        # Pick the last revision known at the cutoff before filtering validity.
        # An expired replacement must never resurrect the superseded value.
        # Sharing across cases requires permission on that exact latest revision today.
        if op == "recall":
            # Keep past reasoning in the owner's view, out of current briefs.
            visibility += """ AND (n.kind!='recommendation' OR NOT EXISTS (
                SELECT 1 FROM protection.revocations m WHERE m.case_id=n.case_id
                AND m.action='close-roundtable' AND m.version>r.version))"""
        rows = self.db.execute(f"""
            SELECT n.case_id, n.kind, n.mechanism, n.basis_id, r.*
              FROM cases c JOIN notes n ON n.case_id=c.id
              JOIN revisions r ON r.note_id=n.id
             WHERE c.scope=:scope AND c.purpose=:purpose {visibility}
               AND r.version=(SELECT max(x.version) FROM revisions x
                              WHERE x.note_id=n.id AND x.recorded<=:cutoff AND x.valid_from<=:effective)
               AND (r.valid_until IS NULL OR r.valid_until>:effective)
               AND (n.basis_id IS NULL OR EXISTS (
                    SELECT 1 FROM revisions b
                     WHERE b.note_id=n.basis_id AND b.version=r.basis_version
                       AND b.recorded<=:cutoff AND b.valid_from<=:effective
                       AND (b.valid_until IS NULL OR b.valid_until>:effective)
                       AND b.version=(SELECT max(z.version) FROM revisions z
                                      WHERE z.note_id=b.note_id AND z.recorded<=:cutoff AND z.valid_from<=:effective)
                       AND (c.id=:case_id OR ((b.valid_until IS NULL OR b.valid_until>:now)
                            AND b.version=(SELECT max(v.version) FROM revisions v
                                           WHERE v.note_id=b.note_id AND v.valid_from<=:now)))
               ))
               AND (c.id=:case_id OR (:recall AND r.share_until>:now AND
                    (r.valid_until IS NULL OR r.valid_until>:now) AND
                    r.version=(SELECT max(y.version) FROM revisions y WHERE y.note_id=n.id)))
             ORDER BY r.recorded DESC, n.id
        """, {"scope": case["scope"], "purpose": case["purpose"], "cutoff": cutoff,
              "effective": effective, "case_id": case_id, "now": now, "recall": op == "recall" and not getattr(self, "clock_fault", False)})
        missing = revocations.missing_revisions(self.db, case_id)
        blocked = (settlement.suspended(self.db, now, case["scope"], case["purpose"], case_id)
                   if op == "recall" else set())
        if op == "recall" and lineage.enabled(self.db):
            blocked.update(lineage.excluded_descendants(self.db, case["scope"], case["purpose"]))
        notes = []
        for row in rows:
            if row["note_id"] in blocked or row["note_id"] in missing or row["basis_id"] in missing:
                continue
            own = row["case_id"] == case_id
            if not own and (row["mechanism"] not in tags or row["mechanism"] == "supplier-terms"):
                continue
            item = dict(row)
            if not own:
                # Do not expose identifiers of private supporting records.
                del item["basis_id"], item["basis_version"]
            item["origin"] = "case" if own else "approved_matching_tag"
            if row["kind"] == "lesson":
                item["status"] = "provisional"
            notes.append(item)
        if query is not None:
            notes = focus(notes, query, limit if limit is not None else 5)
        reviews = {}
        if (op == "view" and known_at is None and valid_at is None
                and not getattr(self, "clock_fault", False)
                and self.db.execute("PRAGMA user_version").fetchone()[0] >= 18):
            reviews = registry.review_counts(self.db, case, now)
        return {**({"reviews": reviews} if reviews else {}),
                **({"corrections_missing": True} if missing else {}),
                "case_id": case_id, "current_version": case["version"],
                "language": case["language"], "question": case["question"],
                "known_at": cutoff, "valid_at": effective, "notes": notes}

    def _forget(self, op, now, *, case_id, if_version, confirm, note_id=None):
        # Never turn a missing note identifier into an unintended whole-case deletion.
        version = self._advance(case_id, if_version, now)
        before = revocations.counts(self.db, case_id)
        if note_id is not None and confirm == "delete-note":
            erased = lineage.forget_leaf(self.db, case_id, key(note_id, "note_id"))
            if erased:
                revocations.remember(self.db, "delete-lineage", case_id,
                                     revocations.source_key(case_id, erased), now, version)
            result = self.db.execute("DELETE FROM notes WHERE id=? AND case_id=?",
                                     (key(note_id, "note_id"), case_id))
            if not result.rowcount:
                raise ValueError("Unknown note for this case")
        elif note_id is None and confirm == "delete-case":
            if self.db.execute("PRAGMA user_version").fetchone()[0] >= 6:
                provider_sim.forget(self.db, case_id)
            self.db.execute("DELETE FROM cases WHERE id=?", (case_id,))
            version = None
        else:
            raise ValueError("Explicit delete-note or delete-case confirmation required")
        revocations.remember(self.db, confirm, case_id, note_id, now, version)
        return {"inventory": revocations.receipt(self.db, case_id, before),
                "deleted": "note" if note_id else "case", "version": version,
                "scope": "active local ledger including revisions",
                "unverified": ["backups", "exports", "transcripts", "other copies"]}
