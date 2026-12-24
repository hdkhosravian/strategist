#!/usr/bin/env python3
"""Write the answer of a finished run again from its stored research, on a copy of the board.

    python3 tools/eval/replay_close.py RUN_ID --out DIR [--drop decision,integrator] [--live]

It compares two versions of the council's last phase on identical evidence: run it once from each version. The stored
board is only read. Nothing is searched. It asks the model about ten times (about 35 when the run holds no stored
meeting), so without --live it only says what it would do.
"""
import argparse
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from council import board, engine  # noqa: E402


def replay(run_id, out, drop=("decision",), live=False, model=None):
    """The path of the new answer inside `out`; None without `live`. `drop` names the kinds of analysis to make again."""
    source, out = board._db_path().resolve(), Path(out).resolve()
    if out.is_relative_to(source.parent.parent) or source.is_relative_to(out):
        raise ValueError("the copy needs a folder of its own, away from the stored board")
    if out.exists() and (out.stat().st_uid != os.getuid() or out.stat().st_mode & 0o077):
        raise ValueError(f"{out} is open to other users, and the copy holds what the owner said: use a new folder")
    copy = out / "board" / "board.sqlite3"
    if copy.exists():
        raise ValueError(f"{copy} exists already: give each replay a new folder")
    with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as stored:
        run = stored.execute("SELECT closing_note FROM runs WHERE id=?", (run_id,)).fetchone()
        if run is None or run[0] is None:
            raise ValueError("only a finished run can be replayed")
        if not live:
            return None
        out.mkdir(mode=0o700, parents=True, exist_ok=True)
        copy.parent.mkdir()
        with closing(sqlite3.connect(copy)) as target:
            stored.backup(target)
            target.executemany("DELETE FROM analyses WHERE run=? AND kind=?", [(run_id, kind) for kind in drop])
            target.commit()
    runs = copy.parent / "runs"
    runs.mkdir()
    for name in (f"memory-{run_id}.json", f"{run_id}.answer.md"):
        if (source.parent / "runs" / name).exists():
            shutil.copy2(source.parent / "runs" / name, runs / name)
    inbox = source.parent.parent / "inbox" / run_id
    if inbox.is_dir():
        shutil.copytree(inbox, out / "inbox" / run_id)
    before = os.environ.get("COUNCIL_BOARD_DB")
    os.environ["COUNCIL_BOARD_DB"] = str(copy)        # the board, the state files and the inbox all follow this address
    try:
        answer = engine.Engine(model, state_dir=runs, job_id="job-replay").revise(run_id)
    finally:
        if before is None:
            del os.environ["COUNCIL_BOARD_DB"]
        else:
            os.environ["COUNCIL_BOARD_DB"] = before
    if answer is None:
        raise RuntimeError(f"the replay stopped before the answer was written; see {runs / 'job-replay.engine.json'}")
    return runs / f"{run_id}.answer.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_id")
    parser.add_argument("--out", required=True)
    parser.add_argument("--drop", default="decision", help="kinds of analysis to make again, separated by commas")
    parser.add_argument("--live", action="store_true", help="ask the model; this uses the subscription's quota")
    args = parser.parse_args()
    drop = tuple(filter(None, (kind.strip() for kind in args.drop.split(","))))
    answer = replay(args.run_id, args.out, drop, args.live)
    print(answer or f"{args.run_id} can be replayed into {args.out}, making again: {', '.join(drop)}. Nothing was asked; add --live to do it.")


if __name__ == "__main__":
    main()
