"""Investigation board: the persistent state of one deep council run, with its rules held in code.

A run is a tree of information needs. A need serves a decision; sources are only routes to it. Agents
write route plans, log every attempt, attach graded evidence and close needs; the board refuses moves
that break the rules (repeating a failed route, using a source known to block, giving up before the
escalation ladder is walked, answering a decisive need on weak evidence, stopping with open decisive
needs). Budgets scale with each need's value of information, so work is neither shallow nor endless.
Source history and lessons persist across runs.

Pure standard library. One SQLite file (COUNCIL_BOARD_DB, default ~/.hermes-strategist/board/board.sqlite3).
After every change a small status file is written next to it (runs/<run_id>.json) and a readable map
(runs/<run_id>.md) for the shim, the relay and the owner.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid
from urllib.parse import urlsplit

LADDER = {
    1: "same source, different access path (endpoint, format, archive, cache, other tool)",
    2: "equivalent source (another venue, registry or publisher of the same thing)",
    3: "different class of source carrying the same information (regulator, official release, aggregator, dataset)",
    4: "method research: how practitioners obtain this when it is not directly available (time-boxed)",
    5: "footprint or proxy: infer from traces; two independent footprints must agree, or use a residual",
    6: "bounded estimate from base rates, with a range",
    7: "owner-assisted collection: something the owner can log in to, export or ask",
    8: "declared gap: what is unknown, why, how much the decision depends on it, what would close it",
}
OUTCOMES = ("success", "partial", "transient", "blocked", "silent")
MISSES = ("transient", "blocked", "silent")
RUNGS = {
    1: "physical or transactional record (movement, trade, position or price feed, registry entry, official data series, measurement), even when republished",
    2: "binding act or document (law, ruling, budget, order, contract, filing)",
    3: "costly action (spending, deployment, evacuation, position taken)",
    4: "on-record statement by a decision maker",
    5: "analysis by a source with a track record",
    6: "media report",
    7: "social chatter or anonymous claim",
}
RELIABILITY = "ABCDEF"     # Admiralty source reliability; F = cannot be judged
CREDIBILITY = "123456"     # information credibility; 6 = cannot be judged
CONFIDENCE = ("low", "moderate", "high")
OPERATORS = (     # each has to run once at the root before a run may stop as saturated
    "practitioner_method", "actors", "mechanism", "adjacency", "footprints", "time",
    "information_environment", "strategy", "rules_constraints", "disagreement", "surprise", "negative_space",
)
# Applied to what was found, never to the bare question. A need or a pass may name one; the stop rule does not ask for
# them, so a chair who works a run by hand still needs the twelve above and no more.
POINT_KINDS = ("goal", "limit", "risk", "fact", "authority", "world", "supply")
POINT_STATUSES = ("raised", "settled", "assumed", "listed", "asked", "answered", "expired", "withdrawn")
POINT_RUNGS = ("merged", "said", "found", "research", "same_advice", "undoable", "not_owner", "over_budget", "late",
               "bad_card", "owner")
POINT_CHANGES = ("kind", "needs", "options", "input", "flips_at", "unit", "sign", "status", "rung", "answer")
MAX_POINTS = 40      # per run: what could go to the owner stays a short list
DEPTH_OPERATORS = ("assumptions", "second_order", "other_professions", "interfaces", "hidden_variable", "analogy")
TIERS = {   # needs, attempts per need (ceiling), attempts per run, reworks per need, deadline minutes
    "quick": dict(needs=10, need_attempts=5, run_attempts=50, reworks=1, minutes=20, root_needs=3),
    # Page attempts: the four standard runs of 22 December used 316 to 331 for 29 needs, about 11 a need.
    "standard": dict(needs=40, need_attempts=20, run_attempts=700, reworks=2, minutes=90, root_needs=8),
    "deep": dict(needs=107, need_attempts=20, run_attempts=1700, reworks=2, minutes=240, root_needs=15),
}
BLOCK_MEMORY_DAYS = 14
TIMEOUT_FIELDS = ("first_idea_accepted", "what_does_not_fit", "alternatives", "worst_case")

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, question TEXT, resolution TEXT, tier TEXT, created TEXT,
  deadline TEXT, status TEXT, attempts INTEGER DEFAULT 0, closing_note TEXT, model_calls INTEGER DEFAULT 0,
  extended INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS needs (id TEXT PRIMARY KEY, run TEXT, parent TEXT, kind TEXT, title TEXT, question TEXT,
  serves TEXT, changes_if TEXT, decisive INTEGER, value REAL, uncertainty REAL, operator TEXT, owner TEXT,
  budget INTEGER, used INTEGER DEFAULT 0, expectation TEXT, status TEXT, answer TEXT, confidence TEXT,
  likelihood TEXT, gap TEXT, timeout TEXT, reworks INTEGER DEFAULT 0, created TEXT, closed TEXT);
CREATE TABLE IF NOT EXISTS routes (id INTEGER PRIMARY KEY, run TEXT, need TEXT, level INTEGER, signature TEXT,
  description TEXT);
CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, run TEXT, need TEXT, level INTEGER, signature TEXT,
  url TEXT, host TEXT, outcome TEXT, expected_match INTEGER, note TEXT, at TEXT, violation TEXT);
CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, run TEXT, need TEXT, claim TEXT, figure TEXT, unit TEXT,
  observed TEXT, url TEXT, origin TEXT, reliability TEXT, credibility TEXT, rung INTEGER, opened INTEGER,
  computed INTEGER, by TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS verdicts (id INTEGER PRIMARY KEY, run TEXT, need TEXT, owner TEXT, verdict TEXT,
  answer TEXT, confidence TEXT, at TEXT, direction INTEGER, plow REAL, phigh REAL, key_figure REAL);
CREATE TABLE IF NOT EXISTS links (id INTEGER PRIMARY KEY, run TEXT, source TEXT, target TEXT, relation TEXT,
  note TEXT, outcome TEXT, resolution TEXT);
CREATE TABLE IF NOT EXISTS passes (id INTEGER PRIMARY KEY, run TEXT, kind TEXT, scope TEXT, operator TEXT,
  added INTEGER, decisive_added INTEGER, at TEXT, considered TEXT);
CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY, run TEXT, need TEXT, text TEXT, used INTEGER DEFAULT 0,
  value REAL DEFAULT 0.5);
CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY, run TEXT, kind TEXT, title TEXT, body TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS forecasts (id INTEGER PRIMARY KEY, run TEXT, event TEXT, probability REAL, due TEXT,
  criteria TEXT, source TEXT, outcome INTEGER, resolved TEXT, brier REAL, at TEXT);
CREATE TABLE IF NOT EXISTS lens_library (field TEXT, title TEXT, uses INTEGER DEFAULT 1, PRIMARY KEY(field, title));
CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, run TEXT, answer TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS hosts (host TEXT PRIMARY KEY, blocks INTEGER DEFAULT 0, successes INTEGER DEFAULT 0,
  last_block TEXT, last_success TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS route_memory (id INTEGER PRIMARY KEY, words TEXT, level INTEGER, signature TEXT,
  host TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS lessons (id INTEGER PRIMARY KEY, run TEXT, words TEXT, text TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS points (id INTEGER PRIMARY KEY, run TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL,
  needs TEXT NOT NULL DEFAULT '[]', options TEXT, input TEXT, flips_at REAL, unit TEXT, sign TEXT, source TEXT,
  status TEXT NOT NULL DEFAULT 'raised', rung TEXT, answer TEXT, created TEXT NOT NULL, closed TEXT);
"""


def _now():
    return datetime.now(timezone.utc)


def _iso(moment=None):
    return (moment or _now()).isoformat(timespec="seconds")


def _db_path():
    return Path(os.environ.get("COUNCIL_BOARD_DB") or Path.home() / ".hermes-strategist/board/board.sqlite3")


def connect(path=None):
    path = Path(path or _db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    _migrate(db)
    return db


# Columns added after a board file may already exist; CREATE TABLE IF NOT EXISTS does not add them.
MIGRATIONS = (("runs", "model_calls", "INTEGER DEFAULT 0"), ("runs", "extended", "INTEGER DEFAULT 0"),
              ("attempts", "violation", "TEXT"), ("passes", "considered", "TEXT"), ("verdicts", "direction", "INTEGER"),
              ("verdicts", "plow", "REAL"), ("verdicts", "phigh", "REAL"), ("verdicts", "key_figure", "REAL"),
              ("leads", "value", "REAL DEFAULT 0.5"))


def _migrate(db):
    for table, column, kind in MIGRATIONS:
        columns = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
        if column not in columns:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
    db.commit()


def _text(value, field, limit=4000, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must be non-empty text of at most {limit} characters")
    return value.strip()


def _bool(value, field):
    if type(value) is not bool:
        raise ValueError(f"{field} must be true or false")
    return value


def _unit(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError(f"{field} must be a number from 0 to 1")
    return float(value)


def _host(url):
    host = (urlsplit(url).hostname or "").casefold() if isinstance(url, str) else ""
    return host[4:] if host.startswith("www.") else host


def _words(text):
    return " ".join(sorted({w for w in re.findall(r"[\w؀-ۿ]{4,}", (text or "").casefold())})[:40])


def _run(db, run_id):
    row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        raise ValueError("Unknown run_id. Start one with board_start.")
    return row


def _need(db, run_id, need_id):
    row = db.execute("SELECT * FROM needs WHERE id=? AND run=?", (need_id, run_id)).fetchone()
    if row is None:
        raise ValueError("Unknown need_id for this run")
    return row


def _limits(run):
    return TIERS[run["tier"]]


def _known_blocked(db, host):
    row = db.execute("SELECT blocks, successes, last_block FROM hosts WHERE host=?", (host,)).fetchone()
    if not row or not row["last_block"] or row["blocks"] <= row["successes"]:
        return False
    age = (_now() - datetime.fromisoformat(row["last_block"])).days
    return age <= BLOCK_MEMORY_DAYS


def _run_blocked(db, run_id, host):
    """One refusal closes a host for the run; so do four failures in a row of tries that never brought a page."""
    blocked, failed, good = db.execute("SELECT SUM(outcome='blocked'), SUM(outcome='transient'), SUM(outcome IN ('success','partial')) "
                                       "FROM attempts WHERE run=? AND host=?", (run_id, host)).fetchone()
    return bool(blocked) or (failed or 0) >= 4 and not good


def _levels_tried(db, run_id, need_id):
    return sorted({r["level"] for r in db.execute("SELECT level FROM attempts WHERE run=? AND need=?",
                                                  (run_id, need_id))})


def _budget_for(run, value, uncertainty, decisive):
    ceiling = _limits(run)["need_attempts"]
    weight = max(value * (0.5 + uncertainty), 0.15) * (1.3 if decisive else 1.0)
    return max(3, min(ceiling, round(ceiling * weight)))


# --- run ------------------------------------------------------------------------------------------------------

def start(db, request):
    question = _text(request.get("question"), "question")
    resolution = _text(request.get("resolution"), "resolution (what exactly counts as the answer, and by when)")
    tier = request.get("tier")
    if tier not in TIERS:
        raise ValueError("tier must be quick, standard or deep")
    minutes = request.get("deadline_minutes", TIERS[tier]["minutes"])
    if type(minutes) is not int or not 5 <= minutes <= 600:
        raise ValueError("deadline_minutes must be a whole number from 5 to 600")
    run_id = "run-" + uuid.uuid4().hex[:10]
    deadline = datetime.fromtimestamp(_now().timestamp() + minutes * 60, timezone.utc)
    db.execute("INSERT INTO runs(id,question,resolution,tier,created,deadline,status) VALUES(?,?,?,?,?,?,?)",
               (run_id, question, resolution, tier, _iso(), _iso(deadline), "open"))
    db.commit()
    words = set(_words(question).split())
    lessons = [r["text"] for r in db.execute("SELECT words, text FROM lessons ORDER BY id DESC LIMIT 200")
               if words & set(r["words"].split())][:8]
    blocked = [r["host"] for r in db.execute("SELECT host FROM hosts WHERE blocks > successes ORDER BY blocks DESC")
               if _known_blocked(db, r["host"])][:30]
    _publish(db, run_id)
    return dict(run_id=run_id, tier=tier, limits=TIERS[tier], deadline=_iso(deadline),
                ladder=LADDER, rungs=RUNGS, operators=OPERATORS, known_blocked_hosts=blocked, lessons=lessons,
                forecasts_due=calibration(db)["due_for_scoring"],
                next="Run every expansion operator at the root (board_pass), add needs (board_add_need), "
                     "then staff analysts with the run_id and their need_ids.")


def add_need(db, request):
    run = _run(db, request.get("run_id"))
    if run["status"] != "open":
        raise ValueError("Run is closed")
    kind = request.get("kind", "need")
    count = db.execute("SELECT COUNT(*) FROM needs WHERE run=? AND (kind='lens')=?", (run["id"], kind == "lens")).fetchone()[0]
    # A file of the owner is kept on a full map too (the engine says so; the chair's tool cannot): lenses only group questions, so they are counted apart.
    if count >= _limits(run)["needs"] and request.get("owner_file") is not True:
        raise ValueError(f"Need limit for the {run['tier']} tier reached ({_limits(run)['needs']}). "
                         "Merge needs or raise the tier with the owner.")
    parent = request.get("parent")
    if parent is not None:
        _need(db, run["id"], parent)
    if kind not in ("lens", "need", "check"):
        raise ValueError("kind must be lens, need or check")
    operator = request.get("operator")
    if operator is not None and operator not in OPERATORS + DEPTH_OPERATORS:
        raise ValueError(f"operator must be one of {', '.join(OPERATORS + DEPTH_OPERATORS)}")
    decisive = _bool(request.get("decisive"), "decisive")
    value, uncertainty = _unit(request.get("value"), "value"), _unit(request.get("uncertainty"), "uncertainty")
    title = _text(request.get("title"), "title", 200)
    duplicate = db.execute("SELECT id FROM needs WHERE run=? AND lower(title)=lower(?)", (run["id"], title)).fetchone()
    if duplicate:
        raise ValueError(f"A need with this title already exists: {duplicate['id']}")
    need_id = "n" + uuid.uuid4().hex[:8]
    budget = _budget_for(run, value, uncertainty, decisive)
    db.execute("""INSERT INTO needs(id,run,parent,kind,title,question,serves,changes_if,decisive,value,uncertainty,
               operator,owner,budget,status,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
               (need_id, run["id"], parent, kind, title, _text(request.get("question"), "question"),
                _text(request.get("serves"), "serves (the decision this need informs)"),
                _text(request.get("changes_if"), "changes_if (the answer that would change the decision)"),
                int(decisive), value, uncertainty, operator, request.get("owner"), budget, "open", _iso()))
    db.commit()
    words = set(_words(title + " " + request["question"]).split())
    known = [dict(level=r["level"], signature=r["signature"]) for r in
             db.execute("SELECT words, level, signature FROM route_memory ORDER BY id DESC LIMIT 500")
             if len(words & set(r["words"].split())) >= 2][:6]
    _publish(db, run["id"])
    return dict(need_id=need_id, budget=budget, routes_that_worked_before=known)


def plan_routes(db, request):
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    expectation = _text(request.get("expectation"), "expectation (what you expect to find, written before acting)")
    routes = request.get("routes")
    if not isinstance(routes, list) or not 1 <= len(routes) <= 20:
        raise ValueError("routes must be a list of 1 to 20 routes")
    clean = []
    for route in routes:
        level = route.get("level") if isinstance(route, dict) else None
        if type(level) is not int or level not in LADDER:
            raise ValueError("each route needs a ladder level from 1 to 8")
        clean.append((level, _text(route.get("signature"), "route signature (host or method:<name>)", 300),
                      _text(route.get("description"), "route description", 500)))
    levels = {level for level, _, _ in clean}
    if need["decisive"] and (len(levels) < 3 or not levels & {4, 5, 6, 7}):
        raise ValueError("A decisive need needs routes on at least three ladder levels, including at least one of "
                         "levels 4-7 (method research, footprint, estimate, owner) in case direct sources fail")
    db.execute("DELETE FROM routes WHERE run=? AND need=?", (run["id"], need["id"]))
    db.executemany("INSERT INTO routes(run,need,level,signature,description) VALUES(?,?,?,?,?)",
                   [(run["id"], need["id"], *r) for r in clean])
    db.execute("UPDATE needs SET expectation=?, status=CASE WHEN status='open' THEN 'working' ELSE status END "
               "WHERE id=?", (expectation, need["id"]))
    db.commit()
    warnings = []
    for level, signature, _ in clean:
        host = _host(signature if "://" in signature else "https://" + signature) if "." in signature else ""
        if host and (_known_blocked(db, host) or _run_blocked(db, run["id"], host)):
            warnings.append(f"{signature} is known to block; skip it or plan an alternative on the same level")
    _publish(db, run["id"])
    return dict(accepted=len(clean), levels=sorted(levels), warnings=warnings, budget=need["budget"],
                used=need["used"])


def _is_search(signature):
    return signature.startswith("search:")


def _searches(db, need):
    return db.execute("SELECT COUNT(*) FROM attempts WHERE need=? AND signature LIKE 'search:%'", (need["id"],)).fetchone()[0]


def _route_refusals(db, run, need, signature, url, level, host):
    limits = _limits(run)
    refusals = []
    if need["status"] in ("answered", "gap", "unreachable"):
        refusals.append("This need is closed. Open a new need for new work.")
    if run["attempts"] >= limits["run_attempts"] or _now() > datetime.fromisoformat(run["deadline"]):
        refusals.append("The run budget or deadline is spent. Close this need with what you have, as answered or "
                        "as a declared gap.")
    # A search only finds addresses. It is limited per need, but does not use up the pages a need may open.
    if (_searches(db, need) if _is_search(signature) else need["used"]) >= need["budget"]:
        refusals.append("This need's budget is spent. Close it now: answered if the evidence suffices, otherwise a "
                        "declared gap with its impact.")
    prior = db.execute("SELECT outcome FROM attempts WHERE run=? AND need=? AND signature=? AND coalesce(url,'')=?",
                       (run["id"], need["id"], signature, url or "")).fetchall()
    if any(p["outcome"] in ("blocked", "silent", "success") for p in prior):
        refusals.append("This exact route was already tried with a final outcome. Do not repeat it; take the next "
                        "route or ladder level.")
    if sum(p["outcome"] == "transient" for p in prior) >= 2:
        refusals.append("This route already failed transiently twice. Treat it as blocked and move on.")
    if host and (_run_blocked(db, run["id"], host) or _known_blocked(db, host)) \
            and not any(p["outcome"] == "transient" for p in prior):
        refusals.append(f"{host} is known to block (circuit open). Use another route.")
    misses = db.execute("SELECT COUNT(*) FROM attempts WHERE run=? AND need=? AND level=? AND outcome IN "
                        "('transient','blocked','silent')", (run["id"], need["id"], level)).fetchone()[0]
    if misses >= 2:
        refusals.append(f"Level {level} has already missed twice for this need. Shift to the next ladder level.")
    return refusals, prior, misses


def _route_args(db, request):
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    level = request.get("level")
    if type(level) is not int or level not in LADDER:
        raise ValueError("level must be a ladder level from 1 to 8")
    url = request.get("url")
    if url is not None:
        _text(url, "url", 2000)
    signature = request.get("signature") or (_host(url) if url else None)
    signature = _text(signature, "signature (host or method:<name>)", 300)
    host = _host(url) if url else (_host("https://" + signature) if "." in signature and " " not in signature else "")
    return run, need, level, url, signature, host


def check_route(db, request):
    """Ask before trying a route. Our own fetch tools call this automatically."""
    run, need, level, url, signature, host = _route_args(db, request)
    refusals, _, _ = _route_refusals(db, run, need, signature, url, level, host)
    return dict(allowed=not refusals, refused=refusals, **_ladder_view(db, run, need))


def attempt(db, request):
    """Log a route that was tried. Logging is always recorded (the work happened); a rule it broke is recorded
    as a violation that the supervisor review reports."""
    run, need, level, url, signature, host = _route_args(db, request)
    outcome = request.get("outcome")
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
    expected = request.get("expected_match")
    if expected is not None:
        _bool(expected, "expected_match")
    if need["status"] in ("answered", "gap", "unreachable"):
        raise ValueError("This need is closed. Open a new need for new work.")
    refusals, prior, misses_here = _route_refusals(db, run, need, signature, url, level, host)
    # A success on a host that had blocked before is real information, not a violation.
    violations = [r for r in refusals if not (outcome == "success" and "circuit open" in r)]
    db.execute("""INSERT INTO attempts(run,need,level,signature,url,host,outcome,expected_match,note,at,violation)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (run["id"], need["id"], level, signature, url, host, outcome,
                None if expected is None else int(expected), request.get("note"), _iso(),
                "; ".join(violations) or None))
    # A first transient failure (timeout, rate limit) is retryable and does not spend the need's budget.
    if not (outcome == "transient" and not prior) and not _is_search(signature):
        db.execute("UPDATE needs SET used=used+1 WHERE id=?", (need["id"],))
    if not _is_search(signature):
        db.execute("UPDATE runs SET attempts=attempts+1 WHERE id=?", (run["id"],))
    if host and outcome == "blocked":
        db.execute("INSERT INTO hosts(host,blocks,last_block) VALUES(?,1,?) ON CONFLICT(host) DO UPDATE SET "
                   "blocks=blocks+1, last_block=excluded.last_block", (host, _iso()))
    if host and outcome == "success":
        db.execute("INSERT INTO hosts(host,successes,last_success) VALUES(?,1,?) ON CONFLICT(host) DO UPDATE SET "
                   "successes=successes+1, last_success=excluded.last_success", (host, _iso()))
    if outcome in ("success", "partial"):
        db.execute("INSERT INTO route_memory(words,level,signature,host,at) VALUES(?,?,?,?,?)",
                   (_words(need["title"] + " " + need["question"]), level, signature, host, _iso()))
    db.commit()
    need = _need(db, run["id"], need["id"])
    advice = []
    if violations:
        advice.append("Rule broken (recorded for review): " + " ".join(violations))
    if outcome == "silent" or expected is False:
        advice.append("The result did not match your expectation. Check whether it was empty, stale or about "
                      "something else before using it; if so it is a silent failure.")
    if outcome in MISSES and misses_here + 1 >= 2:
        advice.append(f"Two misses on level {level}: shift to the next ladder level now.")
    if outcome == "transient" and not prior:
        advice.append("Transient failure: you may retry this route once.")
    if outcome == "blocked":
        advice.append(f"{host or signature} is now marked as blocking for every agent. Take the next route.")
        if url and "web.archive.org" not in url:
            advice.append(f"Level 1 alternatives for the same source: an archived copy "
                          f"(https://web.archive.org/web/2026/{url}), the site's RSS or Atom feed, an official mirror "
                          "or the organisation's statement republished verbatim by a wire service.")
    if need["used"] >= need["budget"]:
        advice.append("Need budget spent: close the need now.")
    _publish(db, run["id"])
    return dict(recorded=True, advice=advice, **_ladder_view(db, run, need))


def _ladder_view(db, run, need):
    tried = _levels_tried(db, run["id"], need["id"])
    planned = sorted({r["level"] for r in db.execute("SELECT level FROM routes WHERE run=? AND need=?",
                                                     (run["id"], need["id"]))})
    run_now = _run(db, run["id"])
    untried = [lvl for lvl in planned if lvl not in tried]
    return dict(need_budget=need["budget"], need_used=need["used"], run_attempts_left=_limits(run)["run_attempts"] -
                run_now["attempts"], deadline=run["deadline"], levels_tried=tried, planned_levels_untried=untried,
                next_level=untried[0] if untried else next((lvl for lvl in LADDER if lvl not in tried), 8))


def add_evidence(db, request):
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    rung = request.get("rung")
    if type(rung) is not int or rung not in RUNGS:
        raise ValueError("rung must be 1 to 7 (1 record, 2 binding document, 3 costly action, 4 on-record statement, "
                         "5 track-record analysis, 6 media, 7 social)")
    reliability, credibility = request.get("reliability"), str(request.get("credibility", ""))
    if reliability not in tuple(RELIABILITY) or credibility not in tuple(CREDIBILITY):
        raise ValueError("reliability must be A-F and credibility 1-6 (F and 6 mean cannot be judged)")
    opened, computed = _bool(request.get("opened"), "opened"), _bool(request.get("computed", False), "computed")
    url = request.get("url")
    if url is not None:
        _text(url, "url", 2000)
    origin = _text(request.get("origin"), "origin (the original source, counted once however many outlets repeat it)", 200)
    evidence_id = "e" + uuid.uuid4().hex[:8]
    db.execute("""INSERT INTO evidence(id,run,need,claim,figure,unit,observed,url,origin,reliability,credibility,rung,
               opened,computed,by,at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
               (evidence_id, run["id"], need["id"], _text(request.get("claim"), "claim", 2000), request.get("figure"),
                request.get("unit"), request.get("observed"), url, origin.casefold(), reliability, credibility, rung,
                int(opened), int(computed), request.get("by"), _iso()))
    db.commit()
    _publish(db, run["id"])
    note = None
    if rung >= 6:
        note = "Rungs 6-7 are leads, not evidence. Use them to find the record, document or action behind the claim."
    return dict(evidence_id=evidence_id, note=note)


def _evidence_strength(rows):
    usable = [r for r in rows if r["opened"] or r["computed"]]
    strong = [r for r in usable if r["rung"] <= 4 and r["reliability"] in "ABC"]
    origins = {r["origin"] for r in usable if r["rung"] <= 5 and not r["computed"]}      # own arithmetic is no second source
    return usable, strong, origins


def close(db, request):
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    status = request.get("status")
    if status not in ("answered", "gap", "unreachable"):
        raise ValueError("status must be answered, gap or unreachable")
    owner = _text(request.get("owner"), "owner (your analyst name)", 120)
    answer = _text(request.get("answer"), "answer", 6000)
    confidence = request.get("confidence")
    if confidence not in ("high", "moderate", "low"):
        raise ValueError("confidence must be high, moderate or low (kept separate from likelihood)")
    timeout = request.get("timeout")
    if not isinstance(timeout, dict) or any(not isinstance(timeout.get(f), str) or not timeout[f].strip()
                                            for f in TIMEOUT_FIELDS):
        raise ValueError("timeout must answer " + ", ".join(TIMEOUT_FIELDS) + " (the diagnostic time-out before "
                         "reporting)")
    problems = []
    # When the engine concludes a need on the owner's answer, the owner's rows count for it too; they sit under the owner's own need.
    owners_too = " OR url LIKE 'owner://%'" if request.get("owner_answer") is True else ""
    rows = db.execute(f"SELECT * FROM evidence WHERE run=? AND (need=?{owners_too})", (run["id"], need["id"])).fetchall()
    usable, strong, origins = _evidence_strength(rows)
    tried = _levels_tried(db, run["id"], need["id"])
    children = db.execute("SELECT title, status FROM needs WHERE run=? AND parent=?", (run["id"], need["id"])).fetchall()
    if need["kind"] == "lens":
        # A lens verdict integrates its children; it is closed by its lead once they are all closed.
        still_open = [c["title"] for c in children if c["status"] not in ("answered", "gap", "unreachable", "dropped")]
        if not children:
            problems.append("A lens needs at least one need under it before it can be closed.")
        if still_open:
            problems.append("Close the needs under this lens first: " + ", ".join(still_open[:8]))
    elif not need["expectation"]:
        problems.append("No route plan or expectation was recorded (board_plan_routes) before working.")
    if need["kind"] == "lens":
        pass
    elif status == "answered":
        if not usable:
            problems.append("No opened or computed evidence is attached (board_evidence). Snippets do not count.")
        elif need["decisive"] and not strong and len(origins) < 2:
            problems.append("A decisive need needs one opened record, document, costly action or on-record "
                            "statement from a reliable source (rung 1-4, reliability A-C), or two independent "
                            "origins at rung 5 or better.")
    else:
        gap = request.get("gap")
        if not isinstance(gap, dict) or any(not isinstance(gap.get(f), str) or not gap[f].strip()
                                            for f in ("why", "decision_impact", "would_close")):
            problems.append("A gap must state why, decision_impact and would_close.")
        planned = {r["level"] for r in db.execute("SELECT level FROM routes WHERE run=? AND need=?",
                                                  (run["id"], need["id"]))}
        budget_spent = need["used"] >= need["budget"] or run["attempts"] >= _limits(run)["run_attempts"]
        walked = len(set(tried)) >= min(4, len(planned) or 4) and set(tried) & {4, 5, 6}
        if not budget_spent and not walked:
            problems.append(f"The ladder was not walked: levels tried {tried or 'none'}. Try the remaining planned "
                            "levels, including method research, footprints or a bounded estimate, before declaring "
                            "a gap; or spend the need budget.")
    if problems:
        return dict(closed=False, rejected=problems, **_ladder_view(db, run, need))
    verdict = _text(request.get("verdict", answer[:120]), "verdict", 200)
    structure = _structure(request)
    db.execute("INSERT INTO verdicts(run,need,owner,verdict,answer,confidence,at,direction,plow,phigh,key_figure) "
               "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               (run["id"], need["id"], owner, verdict, answer, confidence, _iso(), *structure))
    owners = db.execute("SELECT * FROM verdicts WHERE run=? AND need=? ORDER BY id DESC",
                        (run["id"], need["id"])).fetchall()
    distinct = {}
    for row in owners:
        distinct.setdefault(row["owner"], row)
    needs_second = (bool(need["decisive"]) and need["kind"] != "lens" and run["tier"] != "quick"
                    and status != "unreachable" and len(distinct) < 2)
    for lead in request.get("leads") or []:
        text, value = (lead, 0.5) if isinstance(lead, str) else (
            (lead.get("text"), lead.get("value", 0.5)) if isinstance(lead, dict) else (None, None))
        if isinstance(text, str) and text.strip():
            value = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1 else 0.5
            db.execute("INSERT INTO leads(run,need,text,value) VALUES(?,?,?,?)",
                       (run["id"], need["id"], text.strip()[:500], value))
    contradiction = None
    if len(distinct) >= 2:
        first, second = list(distinct.values())[:2]
        reason = _differ(first, second)
        if reason:
            db.execute("INSERT INTO links(run,source,target,relation,note) VALUES(?,?,?,?,?)",
                       (run["id"], need["id"], need["id"], "contradicts",
                        f"Independent analysts differ ({reason}): '{first['verdict']}' vs '{second['verdict']}'"))
            contradiction = f"The independent verdicts differ ({reason}). A contradiction was opened for cross-examination."
    gap = json.dumps(request["gap"]) if status != "answered" and request.get("gap") else None
    if need["status"] == "second_opinion" and need["answer"] and not need["gap"]:
        # The first analyst's answer stays; the second verdict is kept beside it and can only lower the confidence.
        confidence = min(confidence, need["confidence"], "moderate" if status != "answered" else "high", key=CONFIDENCE.index)
        answer, status, gap = need["answer"], "answered", None
    final = "second_opinion" if needs_second else status
    # The second analyst gets pages of its own. In the gold run of 2026-12-23 the first analyst had used the whole budget
    # of five decisive needs, and the second was refused its pages: an opinion without reading is not a second opinion.
    extra = max(4, need["budget"] // 2) if needs_second else 0
    db.execute("UPDATE needs SET status=?, answer=?, confidence=?, likelihood=?, gap=?, timeout=?, closed=?, budget=budget+? WHERE id=?",
               (final, answer, confidence, request.get("likelihood"), gap, json.dumps(timeout),
                _iso() if final != "second_opinion" else None, extra, need["id"]))
    db.commit()
    _publish(db, run["id"])
    return dict(closed=final != "second_opinion", status=final, contradiction=contradiction,
                next="A decisive need needs a second independent analyst on other sources before it counts as closed."
                if needs_second else None)


def _structure(request):
    """Optional structured verdict: direction -2..2, probability [low, high] in 0..1, key_figure (a number)."""
    direction = request.get("direction")
    if direction is not None and (type(direction) is not int or not -2 <= direction <= 2):
        raise ValueError("direction must be a whole number from -2 (strongly against) to 2 (strongly for)")
    band = request.get("probability")
    low = high = None
    if band is not None:
        if (not isinstance(band, list) or len(band) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float))
                                                                for x in band) or not 0 <= band[0] <= band[1] <= 1):
            raise ValueError("probability must be [low, high] with 0 <= low <= high <= 1")
        low, high = float(band[0]), float(band[1])
    figure = request.get("key_figure")
    if figure is not None and (isinstance(figure, bool) or not isinstance(figure, (int, float))):
        raise ValueError("key_figure must be a number")
    return direction, low, high, None if figure is None else float(figure)


def _differ(a, b):
    """Why two structured verdicts genuinely disagree, or None. Different wording alone is not a disagreement."""
    if a["direction"] is not None and b["direction"] is not None:
        if a["direction"] * b["direction"] < 0 or abs(a["direction"] - b["direction"]) >= 2:
            return f"direction {a['direction']} vs {b['direction']}"
    if None not in (a["plow"], a["phigh"], b["plow"], b["phigh"]):
        if a["phigh"] + 0.05 < b["plow"] or b["phigh"] + 0.05 < a["plow"]:
            return f"probability {a['plow']:.2f}-{a['phigh']:.2f} vs {b['plow']:.2f}-{b['phigh']:.2f}"
    if a["key_figure"] is not None and b["key_figure"] is not None:
        base = max(abs(a["key_figure"]), abs(b["key_figure"]), 1e-9)
        if abs(a["key_figure"] - b["key_figure"]) / base > 0.15:
            return f"key figure {a['key_figure']:g} vs {b['key_figure']:g}"
    return None


MAX_EXTENSION = 720   # minutes added to one run in total, across pauses and resumes


def extend(db, request):
    run = _run(db, request.get("run_id"))
    minutes = request.get("minutes")
    if type(minutes) is not int or not 1 <= minutes <= 720:
        raise ValueError("minutes must be a whole number from 1 to 720")
    used = run["extended"] or 0
    if used + minutes > MAX_EXTENSION:
        raise ValueError(f"this run has already been extended by {used} minutes; the total limit is {MAX_EXTENSION}")
    base = max(datetime.fromisoformat(run["deadline"]), _now())
    deadline = datetime.fromtimestamp(base.timestamp() + minutes * 60, timezone.utc)
    db.execute("UPDATE runs SET deadline=?, status='open', extended=COALESCE(extended,0)+? WHERE id=?",
               (_iso(deadline), minutes, run["id"]))
    db.commit()
    _publish(db, run["id"])
    return dict(deadline=_iso(deadline))


def record_calls(db, request):
    """The engine's running model-call count, so the call budget covers a run across resumes."""
    run = _run(db, request.get("run_id"))
    calls = request.get("calls")
    if type(calls) is not int or calls < 0:
        raise ValueError("calls must be a whole number")
    db.execute("UPDATE runs SET model_calls=MAX(COALESCE(model_calls,0), ?) WHERE id=?", (calls, run["id"]))
    db.commit()
    return dict(model_calls=calls)


def settle(db, request):
    """Unfinished extra work never costs the verdict a need already had. A need whose second opinion was not reached
    stays answered as a single-analyst verdict; a need whose rework was not finished returns to its earlier verdict."""
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    if need["status"] == "working" and need["reworks"] and need["answer"]:
        mark = " [the review rework was not finished]"          # once, however often it fails
        db.execute("UPDATE needs SET status=?, answer=answer || ?, closed=? WHERE id=?",
                   ("gap" if need["gap"] else "answered", "" if mark in need["answer"] else mark, _iso(), need["id"]))
        db.commit()
        _publish(db, run["id"])
        return dict(settled=True)
    if need["status"] != "second_opinion":
        raise ValueError("Only a need waiting for its second opinion or with an unfinished rework can be settled")
    db.execute("UPDATE needs SET status=CASE WHEN gap IS NULL THEN 'answered' ELSE 'gap' END, "
               "confidence=CASE WHEN confidence='high' THEN 'moderate' ELSE confidence END, "
               "answer=answer || ' [single analyst: the second opinion was not reached]', closed=? WHERE id=?",
               (_iso(), need["id"]))
    db.commit()
    _publish(db, run["id"])
    return dict(settled=True)


def rework(db, request):
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    reason = _text(request.get("reason"), "reason", 2000)
    answered = request.get("owner_answer") is True    # the engine says so; the limit is on the run's own reworks, not the owner
    if not answered and need["reworks"] >= _limits(run)["reworks"]:
        return dict(reopened=False, refused="Rework limit reached for this need. Accept it with its weaknesses "
                                            "stated, or record the weakness as a gap.")
    extra = max(2, need["budget"] // 2)
    reworks = max(need["reworks"], 1) if answered else need["reworks"] + 1     # at least 1: settle() then restores the earlier verdict
    db.execute("UPDATE needs SET status='working', reworks=?, budget=budget+?, closed=NULL WHERE id=?",
               (reworks, extra, need["id"]))
    db.execute("INSERT INTO leads(run,need,text) VALUES(?,?,?)", (run["id"], need["id"], "REWORK: " + reason[:480]))
    db.commit()
    _publish(db, run["id"])
    return dict(reopened=True, added_budget=extra, reworks=reworks,
                next="Send the reason to the same analyst with delegate_task action=continue.")


def drop(db, request):
    """Retire a need on purpose, with the reason (merged into another, out of scope, superseded)."""
    run = _run(db, request.get("run_id"))
    need = _need(db, run["id"], request.get("need_id"))
    if need["status"] in ("answered", "gap", "unreachable", "dropped"):
        raise ValueError("This need is already closed")
    empty_lens = need["kind"] == "lens" and not db.execute("SELECT 1 FROM needs WHERE run=? AND parent=?", (run["id"], need["id"])).fetchone()
    if need["decisive"] and not empty_lens:       # a lens without needs can neither be answered nor closed: it may go
        raise ValueError("A decisive need cannot be dropped; answer it or declare a gap after the ladder")
    reason = _text(request.get("reason"), "reason (why the need is no longer worth answering)", 1000)
    db.execute("UPDATE needs SET status='dropped', answer=?, closed=? WHERE id=?", ("DROPPED: " + reason, _iso(), need["id"]))
    db.commit()
    _publish(db, run["id"])
    return dict(dropped=True)


def link(db, request):
    run = _run(db, request.get("run_id"))
    source, target = request.get("source"), request.get("target")
    _need(db, run["id"], source)
    _need(db, run["id"], target)
    relation = request.get("relation")
    if relation not in ("supports", "contradicts", "depends"):
        raise ValueError("relation must be supports, contradicts or depends")
    cur = db.execute("INSERT INTO links(run,source,target,relation,note) VALUES(?,?,?,?,?)",
                     (run["id"], source, target, relation, _text(request.get("note"), "note", 1000)))
    db.commit()
    _publish(db, run["id"])
    return dict(link_id=cur.lastrowid)


def resolve(db, request):
    run = _run(db, request.get("run_id"))
    link_id = request.get("link_id")
    row = db.execute("SELECT * FROM links WHERE id=? AND run=? AND relation='contradicts'", (link_id, run["id"])).fetchone()
    if row is None:
        raise ValueError("Unknown contradiction link for this run")
    outcome = request.get("outcome")
    if outcome not in ("resolved", "open"):
        raise ValueError("outcome must be resolved or open (open means kept as stated dissent)")
    db.execute("UPDATE links SET outcome=?, resolution=? WHERE id=?",
               (outcome, _text(request.get("resolution"), "resolution", 2000), link_id))
    db.commit()
    _publish(db, run["id"])
    return dict(link_id=link_id, outcome=outcome)


def record_pass(db, request):
    run = _run(db, request.get("run_id"))
    kind = request.get("kind")
    if kind not in ("expansion", "audit"):
        raise ValueError("kind must be expansion or audit")
    scope = request.get("scope", "root")
    if scope != "root":
        _need(db, run["id"], scope)
    operator = request.get("operator")
    if kind == "expansion" and operator not in OPERATORS + DEPTH_OPERATORS:
        raise ValueError(f"an expansion pass names its operator: {', '.join(OPERATORS + DEPTH_OPERATORS)}")
    added = request.get("added_need_ids") or []
    if not isinstance(added, list):
        raise ValueError("added_need_ids must be a list")
    considered = request.get("considered")
    if not added:
        # A pass that adds nothing must show what was examined, so an empty pass cannot fake saturation.
        if not isinstance(considered, list) or len([c for c in considered if isinstance(c, str) and len(c.strip()) >= 15]) < 3:
            raise ValueError("A pass that adds no need must list in considered[] at least three specific angles or "
                             "candidates you examined and why each is already covered or irrelevant")
    decisive = 0
    for need_id in added:
        decisive += _need(db, run["id"], need_id)["decisive"]
    db.execute("INSERT INTO passes(run,kind,scope,operator,added,decisive_added,at,considered) VALUES(?,?,?,?,?,?,?,?)",
               (run["id"], kind, scope, operator, len(added), decisive, _iso(), json.dumps(considered or [])))
    db.commit()
    _publish(db, run["id"])
    return dict(recorded=True, **_saturation(db, run["id"]))


def _saturation(db, run_id):
    passes = db.execute("SELECT * FROM passes WHERE run=? ORDER BY id", (run_id,)).fetchall()
    root_ops = {p["operator"] for p in passes if p["kind"] == "expansion" and p["scope"] == "root"}
    missing = [op for op in OPERATORS if op not in root_ops]
    last_expansion = next((p for p in reversed(passes) if p["kind"] == "expansion"), None)
    last_audit = next((p for p in reversed(passes) if p["kind"] == "audit"), None)
    # Saturated: the latest expansion and the latest audit both came after every operator ran at the root,
    # and neither found a new decisive need.
    saturated = (not missing and last_audit is not None and last_expansion is not None
                 and last_audit["decisive_added"] == 0 and last_expansion["decisive_added"] == 0
                 and last_audit["id"] > max(p["id"] for p in passes if p["kind"] == "expansion" and p["scope"] == "root"))
    return dict(root_operators_missing=missing, saturated=saturated)


def snapshot(db, request):
    run = _run(db, request.get("run_id"))
    db.execute("INSERT INTO snapshots(run,answer,at) VALUES(?,?,?)",
               (run["id"], _text(request.get("answer"), "answer", 40000), _iso()))
    db.commit()
    _publish(db, run["id"])
    return dict(saved=True, at=_iso())


def review(db, request):
    """Deterministic rubric over closed or second-opinion needs: what a supervisor must send back."""
    run = _run(db, request.get("run_id"))
    target = request.get("need_id")
    rows = [_need(db, run["id"], target)] if target else db.execute(
        "SELECT * FROM needs WHERE run=? AND status IN ('answered','gap','unreachable','second_opinion')",
        (run["id"],)).fetchall()
    findings = []
    for need in rows:
        issues, notes = [], []      # issues send the need back; notes are weaknesses that new research rarely mends
        ev = db.execute("SELECT * FROM evidence WHERE run=? AND need=?", (run["id"], need["id"])).fetchall()
        tried = _levels_tried(db, run["id"], need["id"])
        if not need["expectation"]:
            issues.append("no expectation or route plan")
        if need["status"] == "answered":
            if any(not r["opened"] and not r["computed"] for r in ev):
                issues.append("some evidence was not opened (snippet)")
            if any(r["rung"] >= 6 for r in ev) and not any(r["rung"] <= 4 for r in ev):
                issues.append("rests on media or social reports only")
            if any(r["figure"] and not r["computed"] and r["rung"] >= 5 for r in ev):
                notes.append("uses a third party's derived figure; compute it from primary data if possible")
            if len({r["origin"] for r in ev if not r["computed"]}) == 1 and need["decisive"]:
                issues.append("single origin for a decisive need")
        if need["status"] in ("gap", "unreachable") and not set(tried) & {4, 5}:
            issues.append("gap declared without method research or footprints")
        timeout = json.loads(need["timeout"]) if need["timeout"] else {}
        if timeout and len(timeout.get("what_does_not_fit", "")) < 15:
            notes.append("diagnostic time-out is perfunctory")
        if need["decisive"] and need["kind"] != "lens" and need["status"] == "answered" and not db.execute(
                "SELECT 1 FROM verdicts WHERE need=? AND (direction IS NOT NULL OR plow IS NOT NULL OR key_figure IS NOT NULL)",
                (need["id"],)).fetchone():
            issues.append("decisive verdict is not structured (direction, probability or key_figure); it cannot be "
                          "compared with a second opinion")
        broken = db.execute("SELECT COUNT(*) FROM attempts WHERE run=? AND need=? AND violation IS NOT NULL",
                            (run["id"], need["id"])).fetchone()[0]
        if broken:
            notes.append(f"{broken} attempts broke a route rule (repeat, blocked host or missed level)")
        if need["reworks"] >= _limits(run)["reworks"]:
            issues.append("rework limit reached; accept with stated weakness")
        findings.append(dict(need_id=need["id"], title=need["title"], status=need["status"], decisive=bool(need["decisive"]),
                             issues=issues + notes, verdict="request_changes" if issues and need["reworks"] < _limits(run)["reworks"]
                             else "accept"))
    return dict(findings=findings,
                note="This checks process and evidence form. Also judge whether the answer serves its decision and "
                     "whether a top specialist would accept it.")


def status(db, request):
    run = _run(db, request.get("run_id"))
    return _status(db, run)


def _status(db, run):
    needs = db.execute("SELECT * FROM needs WHERE run=?", (run["id"],)).fetchall()
    counts = {}
    for n in needs:
        counts[n["status"]] = counts.get(n["status"], 0) + 1
    finished = ("answered", "gap", "unreachable", "dropped")
    open_decisive = [dict(id=n["id"], title=n["title"], status=n["status"]) for n in needs
                     if n["decisive"] and n["status"] not in finished]
    open_other = [dict(id=n["id"], title=n["title"], status=n["status"]) for n in needs
                  if not n["decisive"] and n["status"] not in finished]
    lens_rows = [n for n in needs if n["kind"] == "lens"]
    contradictions = db.execute("SELECT id, note, outcome FROM links WHERE run=? AND relation='contradicts'",
                                (run["id"],)).fetchall()
    unresolved = [dict(id=c["id"], note=c["note"]) for c in contradictions if not c["outcome"]]
    unused = [dict(id=r["id"], need=r["need"], text=r["text"], value=r["value"]) for r in
              db.execute("SELECT * FROM leads WHERE run=? AND used=0 ORDER BY value DESC, id", (run["id"],))][:20]
    lenses = [n for n in needs if n["kind"] == "lens" and n["decisive"]]
    lens_scopes = {p["scope"] for p in db.execute("SELECT scope FROM passes WHERE run=? AND kind='expansion'", (run["id"],))}
    unexpanded = [dict(id=n["id"], title=n["title"]) for n in lenses if n["id"] not in lens_scopes]
    sat = _saturation(db, run["id"])
    snap = db.execute("SELECT at FROM snapshots WHERE run=? ORDER BY id DESC LIMIT 1", (run["id"],)).fetchone()
    limits = _limits(run)
    out_of_time = _now() > datetime.fromisoformat(run["deadline"])
    out_of_budget = run["attempts"] >= limits["run_attempts"]
    reasons = []
    if not needs:
        reasons.append("no needs on the board")
    if open_decisive:
        reasons.append(f"{len(open_decisive)} decisive needs are still open")
    if open_other:
        reasons.append(f"{len(open_other)} other needs are still open: answer them, declare gaps, or drop them with "
                       "a reason (board_drop): " + ", ".join(n["title"] for n in open_other[:6]))
    if run["tier"] == "deep" and len([l for l in lens_rows if any(n["parent"] == l["id"] for n in needs)]) < 3:
        reasons.append("a deep run organises its needs under at least three lenses (kind lens, with needs as "
                       "children), each led by a lens lead")
    if unresolved:
        reasons.append(f"{len(unresolved)} contradictions are not resolved or declared open")
    if sat["root_operators_missing"]:
        reasons.append("root operators not run: " + ", ".join(sat["root_operators_missing"]))
    root_added = db.execute("SELECT COALESCE(SUM(added),0) FROM passes WHERE run=? AND kind='expansion' AND scope='root'",
                            (run["id"],)).fetchone()[0]
    productive = db.execute("SELECT COUNT(DISTINCT operator) FROM passes WHERE run=? AND kind='expansion' AND scope='root' "
                            "AND added > 0", (run["id"],)).fetchone()[0]
    thin_ops = run["tier"] != "quick" and productive < 6
    if root_added < limits["root_needs"] or thin_ops:
        reasons.append(f"the root expansion is thin: {root_added} needs from {productive} productive operators (the "
                       f"{run['tier']} tier expects at least {limits['root_needs']} needs and, above quick, six "
                       "operators that each added a need)")
    if unexpanded:
        reasons.append(f"{len(unexpanded)} decisive lenses have no expansion pass of their own")
    if not sat["saturated"]:
        reasons.append("not saturated: the last expansion and audit passes must add no decisive need")
    if unused:
        reasons.append(f"{len(unused)} leads were never used or dismissed")
    if snap is None:
        reasons.append("no anytime answer snapshot saved")
    forced = out_of_time or out_of_budget
    can_stop = not reasons or (forced and snap is not None)
    hosts = [r["host"] for r in db.execute("SELECT DISTINCT host FROM attempts WHERE run=? AND outcome='blocked' AND host!=''",
                                           (run["id"],))]
    return dict(run_id=run["id"], tier=run["tier"], question=run["question"], resolution=run["resolution"],
                needs=counts, open_decisive=open_decisive, open_other=open_other, unresolved_contradictions=unresolved,
                unused_leads=unused, unexpanded_decisive_lenses=unexpanded, blocked_hosts=hosts,
                attempts_used=run["attempts"], attempts_limit=limits["run_attempts"], deadline=run["deadline"],
                out_of_time=out_of_time, out_of_budget=out_of_budget, last_snapshot=snap["at"] if snap else None,
                can_stop=can_stop, stop_blockers=[] if can_stop else reasons,
                stop_reason=("saturated" if not reasons else "budget or deadline spent") if can_stop else None,
                **sat)


def use_lead(db, request):
    run = _run(db, request.get("run_id"))
    lead_id = request.get("lead_id")
    if not db.execute("SELECT 1 FROM leads WHERE id=? AND run=?", (lead_id, run["id"])).fetchone():
        raise ValueError("Unknown lead for this run")
    outcome = _text(request.get("outcome"), "outcome (the need created from it, or why it was dismissed)", 500)
    db.execute("UPDATE leads SET used=1, text=text || ' -> ' || ? WHERE id=?", (outcome, lead_id))
    db.commit()
    _publish(db, run["id"])
    return dict(lead_id=lead_id, used=True)


def finish(db, request):
    run = _run(db, request.get("run_id"))
    if request.get("revision"):      # a revision adds no research, so the stop that held before still holds
        if run["closing_note"] is None:
            raise ValueError("only a run that has finished can be finished by a revision")
        state = dict(stop_reason=run["closing_note"])
    else:
        state = _status(db, run)
        if not state["can_stop"]:
            return dict(finished=False, refused=state["stop_blockers"])
    lessons = request.get("lessons") or []
    if not isinstance(lessons, list) or not lessons:
        raise ValueError("lessons must list what worked, what failed and which sources or routes to prefer next time")
    words = _words(run["question"])
    for lesson in lessons[:12]:
        db.execute("INSERT INTO lessons(run,words,text,at) VALUES(?,?,?,?)", (run["id"], words, _text(lesson, "lesson", 600), _iso()))
    db.execute("UPDATE runs SET status='finished', closing_note=? WHERE id=?", (state["stop_reason"], run["id"]))
    db.commit()
    _publish(db, run["id"])
    return dict(finished=True, stop_reason=state["stop_reason"])


ANALYSIS_KINDS = ("scout", "actor_desk", "backcast", "integrator", "deception", "red_team", "cross_examination",
                  "scorecard", "hypotheses", "forecast_inputs", "owner_request", "answer_check", "answer_edit",
                  "team", "position", "objection", "final_position", "decision", "case_model", "self_review", "options", "challenger", "beforehand",
                  "second_reading", "frozen")


def add_analysis(db, request):
    """Record a cross-need analysis (an actor desk, the integrator, a red team) so it survives and can be audited."""
    run = _run(db, request.get("run_id"))
    kind = request.get("kind")
    if kind not in ANALYSIS_KINDS:
        raise ValueError(f"kind must be one of {', '.join(ANALYSIS_KINDS)}")
    body = request.get("body")
    if not isinstance(body, (dict, list, str)) or not body:
        raise ValueError("body must be the analysis as text or JSON")
    db.execute("INSERT INTO analyses(run,kind,title,body,at) VALUES(?,?,?,?,?)",
               (run["id"], kind, _text(request.get("title"), "title", 300), json.dumps(body, ensure_ascii=False), _iso()))
    db.commit()
    _publish(db, run["id"])
    return dict(saved=True)


def forecast(db, request):
    """Log a dated forecast for later scoring (the owner consented to automatic logging)."""
    run = _run(db, request.get("run_id"))
    probability = request.get("probability")
    if isinstance(probability, bool) or not isinstance(probability, (int, float)) or not 0 <= probability <= 1:
        raise ValueError("probability must be a number from 0 to 1")
    due = _text(request.get("due"), "due (YYYY-MM-DD, when the event can be judged)", 40)
    try:
        datetime.fromisoformat(due)
    except ValueError:
        raise ValueError("due must be a date written as YYYY-MM-DD") from None
    cur = db.execute("INSERT INTO forecasts(run,event,probability,due,criteria,source,at) VALUES(?,?,?,?,?,?,?)",
                     (run["id"], _text(request.get("event"), "event", 500), float(probability), due,
                      _text(request.get("criteria"), "criteria (exactly what makes it true)", 1000),
                      request.get("source", "council"), _iso()))
    db.commit()
    return dict(forecast_id=cur.lastrowid)


def score_forecast(db, request):
    forecast_id = request.get("forecast_id")
    row = db.execute("SELECT * FROM forecasts WHERE id=?", (forecast_id,)).fetchone()
    if row is None:
        raise ValueError("Unknown forecast_id")
    outcome = request.get("outcome")
    if type(outcome) is not bool:
        raise ValueError("outcome must be true (it happened) or false")
    brier = round((row["probability"] - (1.0 if outcome else 0.0)) ** 2, 6)
    db.execute("UPDATE forecasts SET outcome=?, resolved=?, brier=? WHERE id=?", (int(outcome), _iso(), brier, forecast_id))
    db.commit()
    return dict(forecast_id=forecast_id, brier=brier)


def calibration(db, request=None):
    rows = db.execute("SELECT probability, outcome, brier, source FROM forecasts WHERE outcome IS NOT NULL").fetchall()
    due = [dict(id=r["id"], event=r["event"], due=r["due"], probability=r["probability"]) for r in
           db.execute("SELECT * FROM forecasts WHERE outcome IS NULL AND due <= ? ORDER BY due", (_iso()[:10],))][:20]
    buckets = {}
    for r in rows:
        b = min(int(r["probability"] * 5), 4)
        buckets.setdefault(b, []).append(r)
    table = [dict(range=f"{b * 20}-{b * 20 + 20}%", forecasts=len(v),
                  happened=round(sum(x["outcome"] for x in v) / len(v), 3)) for b, v in sorted(buckets.items())]
    return dict(scored=len(rows), mean_brier=round(sum(r["brier"] for r in rows) / len(rows), 4) if rows else None,
                buckets=table, due_for_scoring=due,
                note="Brier 0 is perfect, 0.25 is a coin flip. Score due forecasts with board_score_forecast.")


def lens_library(db, request):
    """Lenses used for a field in earlier runs, most used first, so reruns start from the same map."""
    field = _text(request.get("field"), "field", 80).casefold()
    save = request.get("save")
    if save is not None:
        if not isinstance(save, list):
            raise ValueError("save must be a list of lens titles")
        for title in save[:60]:
            if isinstance(title, str) and title.strip():
                db.execute("INSERT INTO lens_library(field,title) VALUES(?,?) ON CONFLICT(field,title) DO UPDATE SET "
                           "uses=uses+1", (field, title.strip()[:200]))
        db.commit()
    return dict(field=field, lenses=[r["title"] for r in db.execute(
        "SELECT title FROM lens_library WHERE field=? ORDER BY uses DESC, title LIMIT 40", (field,))])


def export(db, request):
    run = _run(db, request.get("run_id"))
    return dict(markdown=_markdown(db, run))


def _markdown(db, run):
    needs = db.execute("SELECT * FROM needs WHERE run=? ORDER BY created", (run["id"],)).fetchall()
    children = {}
    for n in needs:
        children.setdefault(n["parent"], []).append(n)
    lines = [f"# Board {run['id']} · {run['tier']}", f"Question: {run['question']}", f"Resolves: {run['resolution']}", ""]

    def walk(parent, depth):
        for n in children.get(parent, []):
            mark = {"answered": "✅", "gap": "⚠️", "unreachable": "⛔", "second_opinion": "👥", "working": "🔎"}.get(n["status"], "⬜")
            star = " ★" if n["decisive"] else ""
            answer = f" — {n['answer'][:160]}" if n["answer"] else ""
            lines.append(f"{'  ' * depth}- {mark} {n['title']}{star} [{n['used']}/{n['budget']}]{answer}")
            walk(n["id"], depth + 1)
    walk(None, 0)
    state = _status(db, run)
    lines += ["", f"Attempts {state['attempts_used']}/{state['attempts_limit']} · blocked: "
              f"{', '.join(state['blocked_hosts']) or 'none'} · can stop: {state['can_stop']}"]
    if state["stop_blockers"]:
        lines.append("Still needed: " + "; ".join(state["stop_blockers"]))
    return "\n".join(lines)


def _point_value(field, value):
    """One column of a point, checked and put in the form the table stores."""
    if field in ("kind", "status", "rung"):
        allowed = dict(kind=POINT_KINDS, status=POINT_STATUSES, rung=POINT_RUNGS)[field]
        if value in allowed or (field == "rung" and value is None):
            return value
        raise ValueError(f"{field} must be one of {', '.join(allowed)}")
    if field == "needs":
        if not isinstance(value, list) or not all(isinstance(n, str) for n in value):
            raise ValueError("needs must be a list of need ids")
        return json.dumps(value)
    if value is None:
        return None
    if field == "options":
        if not isinstance(value, list):
            raise ValueError("options must be a list")
        return json.dumps(value, ensure_ascii=False)
    if field == "flips_at":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("flips_at must be a number")
        return float(value)
    return _text(value, field, 4000 if field == "answer" else 300)


def _point(row):
    point = dict(row)
    point["needs"] = json.loads(point["needs"])
    point["options"] = json.loads(point["options"]) if point["options"] else None
    return point


def _closed(status):
    return None if status in ("raised", "asked") else _iso()


def point_counts(db, run_id):
    by = dict(db.execute("SELECT status, COUNT(*) FROM points WHERE run=? GROUP BY status", (run_id,)).fetchall())
    return dict(raised=sum(by.values()), settled=by.get("settled", 0) + by.get("withdrawn", 0),
                assumed=by.get("assumed", 0), listed=by.get("listed", 0),
                for_owner=by.get("asked", 0) + by.get("expired", 0), answered=by.get("answered", 0))


def add_point(db, request):
    """Keep one point that could go to the owner; it waits for nothing and shows nothing."""
    run = _run(db, request.get("run_id"))
    row = {field: _point_value(field, request.get(field)) for field in POINT_CHANGES if field not in ("needs", "status")}
    status = _point_value("status", request.get("status", "raised"))
    row.update(run=run["id"], needs=_point_value("needs", request.get("needs", [])), status=status,
               text=_text(request.get("text"), "text", 300), source=_text(request.get("source"), "source", 300) if request.get("source") else "",
               created=_iso(), closed=_closed(status))
    cur = db.execute(f"INSERT INTO points({','.join(row)}) SELECT {','.join('?' * len(row))} "   # one statement: threads
                     "WHERE (SELECT COUNT(*) FROM points WHERE run=?) < ?", (*row.values(), run["id"], MAX_POINTS))
    if not cur.rowcount:
        raise ValueError(f"A run holds at most {MAX_POINTS} points")
    db.commit()
    _publish(db, run["id"])
    return dict(point_id=cur.lastrowid)


def list_points(db, request):
    run = _run(db, request.get("run_id"))
    status = request.get("status")
    if status is not None:
        _point_value("status", status)
    rows = db.execute("SELECT * FROM points WHERE run=? AND status=COALESCE(?,status) ORDER BY id", (run["id"], status))
    return dict(points=[_point(r) for r in rows], counts=point_counts(db, run["id"]))


def update_point(db, request):
    run = _run(db, request.get("run_id"))
    where = (request.get("point_id"), run["id"])
    if db.execute("SELECT 1 FROM points WHERE id=? AND run=?", where).fetchone() is None:
        raise ValueError("unknown point")
    changes = {}
    for field, value in request.items():
        if field in ("run_id", "point_id"):
            continue
        if field not in POINT_CHANGES:
            raise ValueError(f"{field} cannot be changed")
        changes[field] = _point_value(field, value)
    if "status" in changes:
        changes["closed"] = _closed(changes["status"])
    if changes:
        db.execute(f"UPDATE points SET {','.join(f'{f}=?' for f in changes)} WHERE id=? AND run=?",
                   (*changes.values(), *where))
        db.commit()
        _publish(db, run["id"])
    return dict(point=_point(db.execute("SELECT * FROM points WHERE id=? AND run=?", where).fetchone()))


def _publish(db, run_id):
    run = _run(db, run_id)
    folder = _db_path().parent / "runs"
    folder.mkdir(parents=True, exist_ok=True)
    needs = {n["id"]: dict(title=n["title"], budget=n["budget"], used=n["used"], status=n["status"],
                           decisive=bool(n["decisive"]))
             for n in db.execute("SELECT * FROM needs WHERE run=?", (run_id,))}
    state = dict(run_id=run_id, tier=run["tier"], attempts=run["attempts"], limit=_limits(run)["run_attempts"],
                 deadline=run["deadline"], needs=needs, points=point_counts(db, run_id),
                 blocked=[r["host"] for r in db.execute("SELECT DISTINCT host FROM attempts WHERE run=? AND "
                                                         "outcome='blocked' AND host!=''", (run_id,))])
    for name, text in ((f"{run_id}.json", json.dumps(state, ensure_ascii=False)), (f"{run_id}.md", _markdown(db, run))):
        temp = folder / f"{name}.{uuid.uuid4().hex[:8]}.tmp"   # unique: several threads publish at once
        temp.write_text(text, encoding="utf-8")
        temp.replace(folder / name)


ACTIONS = {"start": start, "add_need": add_need, "plan_routes": plan_routes, "check_route": check_route,
           "attempt": attempt,
           "evidence": add_evidence, "close": close, "rework": rework, "settle": settle, "extend": extend, "record_calls": record_calls, "drop": drop, "link": link, "resolve": resolve,
           "pass": record_pass, "snapshot": snapshot, "analysis": add_analysis, "forecast": forecast,
           "score_forecast": score_forecast, "calibration": calibration, "lens_library": lens_library, "review": review, "status": status, "use_lead": use_lead,
           "finish": finish, "export": export,
           "point": add_point, "points": list_points, "point_update": update_point}


def handle(action, request, path=None):
    db = connect(path)
    try:
        return ACTIONS[action](db, request)
    finally:
        db.close()
