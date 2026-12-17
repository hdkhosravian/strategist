"""Private conditional event forecasts. No inference, scheduling or recall."""
import json

from .analysis import _exact, _number
from .policy import key, require_save, timestamp, unique_pairs

SCHEMA = (
    """CREATE TABLE forecast_cohorts (
        case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
        cohort TEXT NOT NULL, version INTEGER NOT NULL, frozen TEXT NOT NULL,
        population TEXT NOT NULL, rule TEXT NOT NULL, origin TEXT NOT NULL,
        PRIMARY KEY(case_id,cohort)
    )""",
    """CREATE TABLE forecasts (
        case_id TEXT NOT NULL, cohort TEXT NOT NULL, event TEXT NOT NULL,
        forecast TEXT NOT NULL, PRIMARY KEY(case_id,event),
        FOREIGN KEY(case_id,cohort) REFERENCES forecast_cohorts(case_id,cohort) ON DELETE CASCADE
    )""",
    """CREATE TABLE forecast_records (
        case_id TEXT NOT NULL, event TEXT NOT NULL, revision INTEGER NOT NULL,
        recorded TEXT NOT NULL, record TEXT NOT NULL,
        PRIMARY KEY(case_id,event,revision),
        FOREIGN KEY(case_id,event) REFERENCES forecasts(case_id,event) ON DELETE CASCADE
    )""",
    "PRAGMA user_version=9",
)


def _probability(value):
    p = _number(value)
    if not 0 <= p <= 1:
        raise ValueError("Probability outside [0,1]")
    return _exact(p)


def _forecast(row, population, rule, now):
    fields = {"event", "condition", "due_at", "source", "probability"}
    if not isinstance(row, dict) or row.keys() - {"baseline"} != fields:
        raise ValueError("Invalid event fields")
    due = timestamp(row["due_at"])
    if due <= now:
        raise ValueError("Freeze before the deadline")
    record = dict(event=key(row["event"], "event"), condition=key(row["condition"], "condition"),
                  due_at=due, probability=_probability(row["probability"]),
                  source=key(row["source"], "source"))
    if "baseline" in row:
        base = row["baseline"]
        if (not isinstance(base, dict) or base.keys() != fields | {"population", "rule"}
                or base["population"] != population or base["rule"] != rule
                or base["event"] != record["event"] or base["condition"] != record["condition"]
                or timestamp(base["due_at"]) != due):
            raise ValueError("Comparison must concern the same population, event, action, rule and deadline")
        record["baseline"] = dict(probability=_probability(base["probability"]),
                                  source=key(base["source"], "baseline source"))
    return record


def _freeze(db, scope, now, version, *, population, rule, origin, events):
    if origin not in ("observed", "synthetic") or not isinstance(events, list) or not events:
        raise ValueError("Specify a nonempty observed or synthetic cohort")
    if db.execute("SELECT 1 FROM forecast_cohorts WHERE case_id=? AND cohort=?", scope).fetchone():
        raise ValueError("Cohort already frozen")
    db.execute("""INSERT INTO forecast_cohorts(case_id,cohort,version,frozen,population,rule,origin)
                  VALUES(?,?,?,?,?,?,?)""",
               (*scope, version, now, key(population, "population"), key(rule, "rule"), origin))
    for row in events:
        record = _forecast(row, population, rule, now)
        if db.execute("SELECT 1 FROM forecasts WHERE case_id=? AND event=?",
                      (scope[0], record["event"])).fetchone():
            raise ValueError("Event already registered in this case")
        db.execute("INSERT INTO forecasts(case_id,cohort,event,forecast) VALUES(?,?,?,?)",
                   (*scope, record["event"], json.dumps(record)))
    return dict(case_id=scope[0], cohort=scope[1], version=version, frozen=now, count=len(events))


def _history(db, scope, event):
    row = db.execute("""SELECT forecast FROM forecasts
                        WHERE case_id=? AND cohort=? AND event=?""", (*scope, key(event, "event"))).fetchone()
    if not row:
        raise ValueError("Unknown event for this cohort")
    rows = db.execute("""SELECT revision,recorded,record FROM forecast_records
                         WHERE case_id=? AND event=? ORDER BY revision""", (scope[0], event))
    records = [dict(json.loads(r["record"], object_pairs_hook=unique_pairs),
                    revision=r["revision"], recorded=r["recorded"]) for r in rows]
    return dict(forecast=json.loads(row["forecast"], object_pairs_hook=unique_pairs), records=records)


def _act(header, forecast, now, *, chosen, actual, at, source):
    at = timestamp(at)
    if not header["frozen"] < at <= min(now, forecast["due_at"]):
        raise ValueError("Action must follow the forecast and fall within the observed window")
    return dict(kind="act", chosen=key(chosen, "chosen"), actual=key(actual, "actual"),
                at=at, source=key(source, "action source"))


def _write(db, scope, header, now, action, *, event, if_revision, **args):
    history = _history(db, scope, event)
    records = history["records"]
    if type(if_revision) is not int or if_revision != len(records):
        raise ValueError("Read the current event revision")
    if records and now < records[-1]["recorded"]:
        raise ValueError("Clock precedes latest event record")
    if action != "act" or records:
        raise ValueError("Expected one actual action")
    record = _act(header, history["forecast"], now, **args)
    db.execute("""INSERT INTO forecast_records(case_id,event,revision,recorded,record)
                  VALUES(?,?,?,?,?)""", (scope[0], event, if_revision + 1, now, json.dumps(record)))
    return dict(event=event, revision=if_revision + 1, recorded=now)


def handle(db, case, now, *, action, cohort, **args):
    scope = case["id"], key(cohort, "cohort")
    if action not in ("history", "report"):
        require_save(args.pop("save_local", None))
        version = args.pop("if_version", None)
        if type(version) is not int or version != case["version"] or now < case["created"]:
            raise ValueError("Review the current case version and clock")
        if action == "freeze":
            return _freeze(db, scope, now, version, **args)
    header = db.execute("SELECT * FROM forecast_cohorts WHERE case_id=? AND cohort=?", scope).fetchone()
    if not header or header["frozen"] > now:
        raise ValueError("Unknown cohort at this time")
    if action == "history":
        return dict(header=dict(header), **_history(db, scope, **args))
    return _write(db, scope, header, now, action, **args)
