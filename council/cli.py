"""Local case commands accept one JSON object over stdin, never case text in argv."""
import hmac
from hashlib import sha256
import json
import os
import re
import shutil
import subprocess
import sqlite3
import sys
from urllib.request import ProxyHandler, build_opener

from .analysis import compare_rates, information, regret
from .brief import prepare, project
from . import revocations
from .cash import calculate
from .coverage import coverage
from .scenarios import scenarios
from .evidence import assess, research_plan
from .intake import interview
from .operations import calendar, capacity, timeline
from .partnership import partnership
from .sources import quote_review, report_growth
from .policy import bounded, encode_result, unique_pairs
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
        preview = _preview(home, store, request)
    if not hmac.compare_digest(preview["digest"], digest):
        raise ValueError("The selection or route changed. Review a new preview.")
    route = ["--provider", preview["provider"]]
    if "base_url" in preview:
        route += ["--base-url", preview["base_url"], "--api-key", "local"]
        # Check the local endpoint before acceptance so a stopped server does not consume the brief.
        try:
            # Never route the probe through an HTTP proxy from the environment.
            build_opener(ProxyHandler({})).open(preview["base_url"].rstrip("/") + "/models", timeout=3).close()
        except OSError as exc:
            raise ValueError("The local model endpoint is not answering. No brief was sent.") from exc
    command = [hermes, "chat", "--cli", "--safe-mode", "--oneshot", "--quiet",
               *route, "--model", preview["model"],
               "--toolsets", "clarify", "--query-file", "-"]
    env = dict(os.environ, HERMES_HOME=str(home), PYTHONIOENCODING="utf-8")
    if "base_url" in preview:
        # Keep the loopback route direct even when a proxy is configured.
        for name in ("NO_PROXY", "no_proxy"):
            env[name] = ",".join(filter(None, [env.get(name, ""), "127.0.0.1", "::1"]))
    # Acceptance is the irreversible local boundary. A lost response must
    # never license another attempt, even after restoring an older journal.
    with ledger(home) as store, store.db:
        db = store.db
        db.execute("BEGIN IMMEDIATE")
        started = store.observe("advise")
        cid = request["case_id"]
        fields = request.copy()
        fields.pop("case_id")
        mechanisms = fields.pop("mechanisms", None)
        view = store._view("recall", started, case_id=cid, mechanisms=mechanisms)
        selection = project(view, **fields)
        current = _bind(home, selection)
        if current["digest"] != digest or shutil.which("hermes") != hermes:
            raise ValueError("Selection or route changed before acceptance")
        if db.execute("""SELECT 1 FROM protection.revocations WHERE action='handoff-uncertain'
                         AND case_id=? AND target=?""", (cid, digest)).fetchone():
            raise ValueError("Already accepted. Delivery is uncertain. Do not retry.")
        # Sample at the acceptance boundary, after binding and checking replay.
        # Preserve the high-water mark even if consent expired during preparation.
        started = store.observe("advise")
        try:
            view = store._view("recall", started, case_id=cid, mechanisms=mechanisms)
            accepted = project(view, **fields)["digest"] == selection["digest"]
        except ValueError:
            accepted = False
        if accepted:
            revocations.remember(db, "handoff-uncertain", cid, digest, started, current["case_version"])
    if not accepted:
        raise ValueError("Selection expired during acceptance")
    result = subprocess.run(command, input=preview["prompt"].encode("utf-8"),
                            cwd=home / "workspace", env=env, check=False)
    if receipt:
        details = {k: preview[k] for k in ("provider", "model", "expires_at", "case_version",
                                          "prompt_sha256", "byte_count", "omitted", "base_url") if k in preview}
        print(json.dumps(dict(details, boundary="hermes_stdin", started=started,
                              exit_code=result.returncode, provider_delivery="unverified")),
              file=sys.stderr)
    return result.returncode


def _bind(home, preview):
    route = [preview["digest"], shutil.which("hermes"),
             sha256((home / "config.yaml").read_bytes()).hexdigest(),
             {k: v for k, v in os.environ.items() if k.endswith(("_BASE_URL", "_API_BASE"))}]
    return dict(preview, digest=sha256(json.dumps(route, sort_keys=True).encode()).hexdigest())


def _preview(home, store, fields):
    try:
        return _bind(home, prepare(store, **fields))
    except TypeError as exc:
        raise ValueError("Missing or unexpected preview fields") from exc


def run(home, stream, *, advise=False):
    body = stream.read(1048577)
    if len(body) > 1048576 or (isinstance(body, str) and len(body.encode()) > 1048576):
        raise ValueError("Request exceeds one MiB")
    def integer(value):
        if len(value) > 65:
            raise ValueError("Oversized integer")
        return int(value)
    try:
        request = json.loads(body, object_pairs_hook=unique_pairs, parse_int=integer)
        bounded(request)
    except RecursionError:
        raise ValueError("Request nesting too deep") from None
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
    elif request.get("op") == "coverage":
        result = coverage(request)
    elif request.get("op") == "scenarios":
        result = scenarios(request)
    else:
        try:
            with ledger(home) as store:
                if request.get("op") == "preview":
                    request.pop("op")
                    result = _preview(home, store, request)
                else:
                    result = store.execute(request)
        except sqlite3.Error as exc:
            raise ValueError("Ledger operation failed. Check the database and retry after reading the case.") from exc
    print(encode_result(result))
    return 0
