"""Local case commands accept one JSON object over stdin, never case text in argv."""
from datetime import datetime, timezone
import hmac
import json
import os
import re
import shutil
import subprocess
import sqlite3
import sys

from .analysis import compare_rates, information, regret
from .brief import prepare
from .cash import calculate
from .evidence import assess, research_plan
from .intake import interview
from .operations import calendar, capacity, timeline
from .partnership import partnership
from .sources import quote_review, report_growth
from .policy import unique_pairs
from .store import ledger


def _advise(home, request):
    """Explicit send path. Reconstruct the prompt from the current journal before dispatch."""
    if request.pop("confirm", None) != "send-to-hermes":
        raise ValueError("Explicit send-to-hermes confirmation is required")
    receipt = request.pop("receipt", False)
    if type(receipt) is not bool:
        raise ValueError("receipt must be a boolean")
    digest = request.pop("digest", None)
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Provide the digest from the reviewed preview")
    if os.environ.get("HERMES_TUI_GATEWAY_URL", "").strip():
        raise ValueError("External Hermes gateway overrides are unsupported for journal briefs")
    hermes = shutil.which("hermes")
    if not hermes:
        raise ValueError("Install Hermes and make its executable available on PATH")
    with ledger(home) as store:
        preview = _preview(store, request)
    if not hmac.compare_digest(preview["digest"], digest):
        raise ValueError("The selection or route changed. Review a new preview.")
    command = [hermes, "chat", "--cli", "--safe-mode", "--oneshot", "--quiet",
               "--provider", preview["provider"], "--model", preview["model"],
               "--toolsets", "clarify", "--query-file", "-"]
    env = dict(os.environ, HERMES_HOME=str(home), PYTHONIOENCODING="utf-8")
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, input=preview["prompt"].encode("utf-8"),
                            cwd=home / "workspace", env=env, check=False)
    if receipt:
        details = {k: preview[k] for k in ("provider", "model", "expires_at", "case_version",
                                          "prompt_sha256", "byte_count", "omitted")}
        print(json.dumps(dict(details, boundary="hermes_stdin", started=started,
                              exit_code=result.returncode, provider_delivery="unverified")),
              file=sys.stderr)
    return result.returncode


def _preview(store, fields):
    try:
        return prepare(store, **fields)
    except TypeError as exc:
        raise ValueError("Missing or unexpected preview fields") from exc


def run(home, stream, *, advise=False):
    request = json.load(stream, object_pairs_hook=unique_pairs)
    if not isinstance(request, dict):
        raise ValueError("Provide one JSON object")
    if advise:
        if request.pop("op", None) != "advise":
            raise ValueError("The advise command requires an advise request")
        try:
            return _advise(home, request)
        except sqlite3.Error as exc:
            raise ValueError("Cannot verify current permissions. No brief was sent.") from exc
    if request.get("op") == "interview":
        if request.keys() - {"op", "language", "choice", "topic"}:
            raise ValueError("Unexpected interview fields")
        result = interview(request.get("language"), request.get("choice"), request.get("topic", "sales"))
    elif request.get("op") == "research_plan":
        result = research_plan(request)
    elif request.get("op") == "evidence":
        result = assess(request)
    elif request.get("op") == "report_growth":
        result = report_growth(request)
    elif request.get("op") == "quote_review":
        result = quote_review(request)
    elif request.get("op") == "cash":
        result = calculate(request)
    elif request.get("op") == "information":
        result = information(request)
    elif request.get("op") == "compare_rates":
        result = compare_rates(request)
    elif request.get("op") == "partnership":
        result = partnership(request)
    elif request.get("op") == "capacity":
        result = capacity(request)
    elif request.get("op") == "calendar":
        result = calendar(request)
    elif request.get("op") == "timeline":
        result = timeline(request)
    elif request.get("op") == "regret":
        result = regret(request)
    else:
        try:
            with ledger(home) as store:
                if request.get("op") == "preview":
                    request.pop("op")
                    result = _preview(store, request)
                else:
                    result = store.execute(request)
        except sqlite3.Error as exc:
            raise ValueError("Ledger operation failed. Check the database and retry after reading the case.") from exc
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
