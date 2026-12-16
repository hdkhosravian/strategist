"""Local case commands accept one JSON object over stdin, never case text in argv."""
import json
import sqlite3

from .brief import prepare
from .intake import interview
from .store import ledger


def _unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate JSON field")
        result[k] = v
    return result


def run(home, stream):
    request = json.load(stream, object_pairs_hook=_unique_pairs)
    if not isinstance(request, dict):
        raise ValueError("Provide one JSON object")
    if request.get("op") == "interview":
        if request.keys() - {"op", "language", "choice"}:
            raise ValueError("Unexpected interview fields")
        result = interview(request.get("language"), request.get("choice"))
    else:
        try:
            with ledger(home) as store:
                if request.get("op") == "preview":
                    request.pop("op")
                    try:
                        result = prepare(store, **request)
                    except TypeError as exc:
                        raise ValueError("Missing or unexpected preview fields") from exc
                else:
                    result = store.execute(request)
        except sqlite3.Error as exc:
            raise ValueError("Ledger operation failed. Check the database and retry after reading the case.") from exc
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
