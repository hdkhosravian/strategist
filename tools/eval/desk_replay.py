#!/usr/bin/env python3
"""What the question desk would have shown for the stored runs: counts only, never a note's text.

    python3 tools/eval/desk_replay.py

The board (COUNCIL_BOARD_DB, or the profile's) is opened read only, not through board.connect, which creates and
migrates tables. No model is called and nothing is written.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from council import board  # noqa: E402
from council.asking import CLOSING_LINES  # noqa: E402
from council.engine import _similar  # noqa: E402

GAP = "Anything you can supply on:"          # one request per note, as the engine wrote it for a gap before the desk


def _requests(body):
    """The requests of one note. A gap's fixed wording is cut off, or notes on different gaps would look alike."""
    body = json.loads(body)
    if not isinstance(body, str):
        body = "\n".join(map(str, body.values() if isinstance(body, dict) else body))
    if body.startswith(GAP):
        return [body[len(GAP):].split(" (export, report, screenshot")[0].strip()]
    lines = (line.strip() for line in body.splitlines())
    return [line.removeprefix("- ") for line in lines if line and not line.startswith("Drop files in")]


def replay(path=None):
    path = Path(path or board._db_path())
    if not path.is_file():
        return []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tables = {name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"runs", "analyses"} <= tables:
            return []
        runs = [run for (run,) in db.execute("SELECT id FROM runs ORDER BY rowid")]
        notes = db.execute("SELECT run, body FROM analyses WHERE kind='owner_request' ORDER BY id").fetchall()
    rows = []
    for run in runs:
        bodies = [body for owner, body in notes if owner == run]
        kept = []
        for text in (text for body in bodies for text in _requests(body)):
            if not any(_similar(text, other) for other in kept):
                kept.append(text)
        rows.append(dict(run=run, written=len(bodies), from_gaps=sum(b.startswith('"' + GAP) for b in bodies),
                         distinct=len(kept), shown=min(len(kept), CLOSING_LINES)))
    return rows


def main():
    rows = replay()
    if not rows:
        print("No stored runs to replay: no board, or no runs on it.")
        return
    for row in rows:
        print("{run}  written {written}  from gaps {from_gaps}  distinct {distinct}  shown {shown}".format(**row))
    print(f"largest shown: {max(row['shown'] for row in rows)} (over {len(rows)} runs)")


if __name__ == "__main__":
    main()
