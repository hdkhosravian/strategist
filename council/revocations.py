"""Reapply privacy changes when the owner restores an older journal in place."""
from hashlib import sha256
from uuid import uuid4

from . import lineage, provider_sim


def attach(db, path):
    db.execute("ATTACH DATABASE ? AS protection", (str(path),))
    # SQLite's multi-file commit requires rollback journals on the same filesystem.
    for schema in ("main", "protection"):
        if db.execute(f"PRAGMA {schema}.journal_mode").fetchone()[0] != "delete":
            raise ValueError("Restore protection requires SQLite DELETE journal mode")
        db.execute(f"PRAGMA {schema}.synchronous=FULL")


def _exists(db, schema, table):
    return db.execute(f"SELECT 1 FROM {schema}.sqlite_master WHERE type='table' AND name=?",
                      (table,)).fetchone() is not None


def recover(db):
    """Run inside the migration write lock, before any reads, including inventory."""
    marked = _exists(db, "main", "privacy_cursor")
    protected = _exists(db, "protection", "revocations")
    definitions = [" ".join(r[0].split()) for r in db.execute(
        "SELECT sql FROM protection.sqlite_master WHERE sql IS NOT NULL")]
    expected = ("CREATE TABLE revocations ( serial INTEGER PRIMARY KEY, token TEXT UNIQUE, "
                "action TEXT, case_id TEXT, target TEXT, recorded TEXT, version INTEGER)")
    if definitions != ([expected] if protected else []):
        raise ValueError("Unexpected protection schema")
    if marked != protected:
        raise ValueError("Missing or mismatched revocation history. Recover the matching files offline.")
    if not marked:
        db.execute("CREATE TABLE privacy_cursor (token TEXT PRIMARY KEY)")
        db.execute("""CREATE TABLE protection.revocations (
            serial INTEGER PRIMARY KEY, token TEXT UNIQUE, action TEXT, case_id TEXT,
            target TEXT, recorded TEXT, version INTEGER)""")
        remember(db, "start", None, None, None, None)
        return
    stats = db.execute("""SELECT count(*), min(serial), max(serial), count(token), count(action),
                               sum(action='start'), min(CASE WHEN action='start' THEN serial END)
                          FROM protection.revocations""").fetchone()
    if (tuple(stats) != (stats[0], 1, stats[0], stats[0], stats[0], 1, 1)
            or db.execute("SELECT count(*) FROM privacy_cursor").fetchone()[0] != 1):
        raise ValueError("Broken revocation sequence")
    cursor = db.execute("""SELECT serial FROM protection.revocations
                           JOIN privacy_cursor USING(token)""").fetchone()
    if not cursor:
        raise ValueError("The revocation file is stale or belongs to another journal")
    for event in db.execute("SELECT * FROM protection.revocations WHERE serial>? ORDER BY serial",
                            (cursor[0],)):
        _apply(db, event)
        db.execute("UPDATE privacy_cursor SET token=?", (event["token"],))


def remember(db, action, case_id, target, recorded, version):
    token = uuid4().hex
    db.execute("INSERT INTO protection.revocations VALUES(NULL,?,?,?,?,?,?)",
               (token, action, case_id, target, recorded, version))
    db.execute("DELETE FROM privacy_cursor")
    db.execute("INSERT INTO privacy_cursor VALUES(?)", (token,))


def source_key(case_id, alias):
    return sha256(f"{case_id}/{alias}".encode()).hexdigest()


def _apply(db, event):
    case, target, action = event["case_id"], event["target"], event["action"]
    if action in ("clock", "handoff-uncertain"):
        # These checks read protection directly, even on a pre-acceptance restore.
        return
    if action in ("improvement-withdrawal", "contaminated") or action.startswith("dependency/"):
        # Separate identity fences remove all matching snapshots during recovery.
        return
    if action == "invalidate-improvements":
        if _exists(db, "main", "improvements"):
            db.execute("DELETE FROM improvements WHERE case_id=?", (case,))
        return
    if action == "improvement-fence" or action.startswith("improvement-fence/"):
        if _exists(db, "main", "improvements"):
            db.execute("DELETE FROM improvements WHERE identity=?", (target,))
        return
    if action == "provider-boundary":
        # A recovered rehearsal may have lost usage. Never restart it as free capacity.
        if _exists(db, "main", "simulation_runs"):
            db.execute("UPDATE simulation_runs SET state='stopped' WHERE state='open'")
            provider_sim.refresh(db, event["recorded"])
        return
    if action in ("weekly-check", "forecast-check", "settlement-check", "quarantine-source"):
        # The corresponding handler compares the last protected revision before every use.
        return
    if not db.execute("SELECT 1 FROM cases WHERE id=?", (case,)).fetchone():
        return
    if action == "suspend-question":
        # Restore must invalidate the old approvals even if later evidence was lost.
        db.execute("UPDATE cases SET version=max(version+1,?) WHERE id=?", (event["version"], case))
        return
    if action == "scenario-fence":
        if _exists(db, "main", "scenarios"):
            db.execute("UPDATE scenarios SET closed='stale' WHERE id=? AND case_id=?", (target, case))
        return
    if action == "board-fence":
        if _exists(db, "main", "boards"):
            db.execute("UPDATE boards SET closed='stale' WHERE id=? AND case_id=?", (target, case))
        return
    if action == "job-fence":
        if _exists(db, "main", "jobs"):
            db.execute("""UPDATE jobs SET state='quarantined', reason='restored', lease=NULL
                          WHERE id=? AND case_id=?""", (target, case))
        return
    if action == "retire-pilot":
        if _exists(db, "main", "pilots"):
            db.execute("UPDATE pilots SET state='retired' WHERE id=? AND case_id=?", (target, case))
        return
    if action == "close-reader":
        db.execute("""UPDATE reader_requests SET state='revoked',
                      digest=CASE WHEN accepted_at IS NOT NULL THEN digest END
                      WHERE case_id=? AND id=?""", (case, target))
        return
    if action == "delete-case":
        if db.execute("PRAGMA user_version").fetchone()[0] >= 6:
            provider_sim.forget(db, case)
        db.execute("DELETE FROM cases WHERE id=?", (case,))
        return
    if action == "delete-note":
        lineage.forget_leaf(db, case, target)
        db.execute("DELETE FROM notes WHERE case_id=? AND id=?", (case, target))
    elif action in ("export-local-terms", "close-roundtable"):
        # A restore lost this receipt. Advance the case so old approvals cannot be retried.
        pass
    elif action == "revoke-grant":
        if _exists(db, "main", "projections"):
            db.execute("DELETE FROM projections WHERE id=?", (target,))
    elif action == "revise":
        # The corrected prose is deliberately absent. Never restore its old permissions.
        db.execute("""UPDATE revisions SET share_until=NULL WHERE note_id=? OR note_id IN
                      (SELECT id FROM notes WHERE basis_id=?)""", (target, target))
        if _exists(db, "main", "projections"):
            db.execute("DELETE FROM projections WHERE note_id=?", (target,))
    elif action in ("withdraw-source", "delete-lineage"):
        if lineage.enabled(db):
            aliases = db.execute("SELECT source_id FROM memory_sources WHERE case_id=?", (case,))
            alias = next((r[0] for r in aliases if source_key(case, r[0]) == target), None)
            if alias is not None:
                if action == "withdraw-source":
                    lineage.withdraw_tree(db, case, alias, event["recorded"])
                else:
                    lineage.erase_tree(db, case, alias)
    else:
        raise ValueError("Unknown revocation. Check the recovery file.")
    # Invalidate old previews and outstanding version-bound jobs.
    db.execute("UPDATE cases SET version=max(version+1,?) WHERE id=?", (event["version"], case))


def receipt(db, case_id, before):
    """Compare local counts inside the deleting transaction. Keep bodies out of receipts."""
    after = counts(db, case_id)
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Deletion left dangling dependencies")
    return dict(removed={k: before[k] - after[k] for k in before}, remaining_in_case=after,
                search_index="request_only", embeddings="not_created",
                external_pending=["backups", "exports", "transcripts", "unlinked copies"],
                protection="local revocation marker retained")


def counts(db, case):
    def count(query):
        return db.execute(query, (case,)).fetchone()[0]

    totals = dict(notes=count("SELECT count(*) FROM notes WHERE case_id=?"),
                  revisions=count("""SELECT count(*) FROM revisions r JOIN notes n
                                      ON n.id=r.note_id WHERE n.case_id=?"""))
    if _exists(db, "main", "improvements"):
        totals["improvements"] = count("SELECT count(*) FROM improvements WHERE case_id=?")
    if _exists(db, "main", "scenarios"):
        totals["scenarios"] = count("SELECT count(*) FROM scenarios WHERE case_id=?")
        totals["scenario_turns"] = count("""SELECT count(*) FROM scenario_turns t
                                           JOIN scenarios s ON t.scenario=s.id WHERE s.case_id=?""")
    if _exists(db, "main", "settlement_entries"):
        totals["settlements"] = count("SELECT count(*) FROM settlement_entries WHERE case_id=?")
    if _exists(db, "main", "forecasts"):
        for table in ("forecast_cohorts", "forecasts", "forecast_records"):
            totals[table] = count("SELECT count(*) FROM " + table + " WHERE case_id=?")
    if lineage.enabled(db):
        totals["tracked_sources"] = count("SELECT count(*) FROM memory_sources WHERE case_id=?")
    if _exists(db, "main", "projections"):
        totals["export_receipts"] = count("SELECT count(*) FROM term_exports WHERE case_id=?")
        totals["grants"] = db.execute("""SELECT count(*) FROM projections p JOIN notes n
            ON p.note_id=n.id WHERE n.case_id=? OR p.recipient=?""", (case, case)).fetchone()[0]
        totals["access_log"] = count("SELECT count(*) FROM projection_access WHERE recipient=?")
    if _exists(db, "main", "mandates"):
        for table in ("mandates", "roundtable_items", "roundtable_slots"):
            totals[table] = count("SELECT count(*) FROM " + table + " WHERE case_id=?")
    if _exists(db, "main", "pilots"):
        totals["pilots"] = count("SELECT count(*) FROM pilots WHERE case_id=?")
    return totals


def missing_revisions(db, case_id):
    """Restoring a snapshot may lose a correction without losing its marker."""
    return {r[0] for r in db.execute("""SELECT n.id FROM notes n JOIN protection.revocations p
        ON p.target=n.id AND p.case_id=n.case_id AND p.action='revise'
        WHERE n.case_id=? AND p.version>(SELECT max(version) FROM revisions WHERE note_id=n.id)""",
        (case_id,))}
