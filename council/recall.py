"""Rank already authorized history. Never cache or index the owner's whole ledger."""
from contextlib import closing
import re
import sqlite3

from .policy import mechanism as normalize, text


def _tokens(value):
    return re.findall(r"[^\W_]+", normalize(value))


def focus(notes, query, limit=5):
    """Retain this case and hard constraints. Rank optional cross-case context."""
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")
    words = sorted(set(_tokens(text(query, "query"))))
    if not words:
        raise ValueError("Query needs at least one word")
    fixed, candidates = [], []
    for note in notes:
        if note["origin"] == "case" or note["kind"] == "constraint":
            fixed.append(note)
        else:
            candidates.append(note)
    if not candidates:
        return fixed

    # No disk index, stale copies or user FTS syntax. Include exceptions in retrieval.
    with closing(sqlite3.connect(":memory:")) as index:
        index.execute("PRAGMA temp_store=MEMORY")
        try:
            index.execute("CREATE VIRTUAL TABLE memory USING fts5(body)")
        except sqlite3.OperationalError as exc:
            raise ValueError("Ranked recall needs SQLite FTS5. Omit query for tag-only recall.") from exc
        index.executemany("INSERT INTO memory(rowid,body) VALUES(?,?)", (
            (i, normalize(note["body"] + " " + (note["exception"] or "")))
            for i, note in enumerate(candidates, 1)
        ))
        expression = " OR ".join(f'"{word}"' for word in words)
        ranked = [candidates[i - 1] for (i,) in index.execute(
            "SELECT rowid FROM memory WHERE memory MATCH ? ORDER BY rank, rowid", (expression,)
        )]

    selected = ranked[:limit]
    # Keep one relevant disconfirming example in addition to the strongest matches.
    counter = next((r for r in ranked if r["kind"] == "counterexample"), None)
    if counter and counter not in selected:
        selected.append(counter)
    return fixed + selected
