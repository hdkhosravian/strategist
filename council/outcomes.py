"""Private conditional event forecasts. No inference, scheduling or recall."""
from fractions import Fraction
from itertools import groupby
import json

from . import calibration, lineage, revocations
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


def _freeze(db, scope, now, version, *, population, rule, origin, events,
            equal_coverage=False, abstention_cost=None):
    if origin not in ("observed", "synthetic") or not isinstance(events, list) or not events:
        raise ValueError("Specify a nonempty observed or synthetic cohort")
    if db.execute("SELECT 1 FROM forecast_cohorts WHERE case_id=? AND cohort=?", scope).fetchone():
        raise ValueError("Cohort already frozen")
    db.execute("""INSERT INTO forecast_cohorts(case_id,cohort,version,frozen,population,rule,origin)
                  VALUES(?,?,?,?,?,?,?)""",
               (*scope, version, now, key(population, "population"), key(rule, "rule"), origin))
    policy = calibration.register(events, equal_coverage, abstention_cost)
    for row in events:
        if not isinstance(row, dict):
            raise ValueError("Invalid event")
        item = row.copy()
        votes = item.pop("analysts", None)
        record = _forecast(item, population, rule, now)
        if policy:
            record.update(analysts=votes, comparison_policy=policy)
        _bind(db, scope[0], record, now)
        if db.execute("SELECT 1 FROM forecasts WHERE case_id=? AND event=?",
                      (scope[0], record["event"])).fetchone():
            raise ValueError("Event already registered in this case")
        db.execute("INSERT INTO forecasts(case_id,cohort,event,forecast) VALUES(?,?,?,?)",
                   (*scope, record["event"], json.dumps(record)))
    return dict(case_id=scope[0], cohort=scope[1], version=version, frozen=now, count=len(events))


def _unpack(row):
    return dict(json.loads(row["record"], object_pairs_hook=unique_pairs),
                revision=row["revision"], recorded=row["recorded"])


def _history(db, scope, event):
    row = db.execute("""SELECT forecast FROM forecasts
                        WHERE case_id=? AND cohort=? AND event=?""", (*scope, key(event, "event"))).fetchone()
    if not row:
        raise ValueError("Unknown event for this cohort")
    rows = db.execute("""SELECT revision,recorded,record FROM forecast_records
                         WHERE case_id=? AND event=? ORDER BY revision""", (scope[0], event))
    records = [_unpack(r) for r in rows]
    return dict(forecast=json.loads(row["forecast"], object_pairs_hook=unique_pairs), records=records)


def _act(header, forecast, now, *, chosen, actual, at, source):
    at = timestamp(at)
    if not header["frozen"] < at <= min(now, forecast["due_at"]):
        raise ValueError("Action must follow the forecast and fall within the observed window")
    return dict(kind="act", chosen=key(chosen, "chosen"), actual=key(actual, "actual"),
                at=at, source=key(source, "action source"))


def _observation(forecast, act, now, *, occurred, at, source):
    at = timestamp(at)
    if type(occurred) is not bool or source != forecast["source"] or not act:
        raise ValueError("Require the actual action, a binary outcome and the frozen source")
    if not act["at"] <= at <= now:
        raise ValueError("Evidence must follow action and be available now")
    if (occurred and at > forecast["due_at"]) or (not occurred and at < forecast["due_at"]):
        raise ValueError("Require an occurrence by the deadline or nonoccurrence through it")
    return dict(kind="resolve", occurred=occurred, at=at, source=source)


def _latest(records, *kinds):
    return next((r for r in reversed(records) if r["kind"] in kinds), None)


def _cutoff(header, now, known_at):
    cutoff = now if known_at is None else timestamp(known_at)
    if not header["frozen"] <= cutoff <= now:
        raise ValueError("Use a cutoff between freeze and now")
    return cutoff


def _evaluate(history, cutoff):
    forecast = history["forecast"]
    records = [r for r in history["records"] if r["recorded"] <= cutoff]
    act = _latest(records, "act")
    outcome = _latest(records, "resolve", "censor")
    result = dict(event=forecast["event"], revision=len(records), due_at=forecast["due_at"],
                  chosen=act and act["chosen"], actual=act and act["actual"],
                  condition=forecast["condition"], occurred=outcome and outcome.get("occurred"),
                  loss=None, baseline_loss=None)
    if _latest(records, "withdraw"):
        state = "withdrawn"
        result["occurred"] = None
    elif act and act["actual"] != forecast["condition"]:
        state = "inapplicable"
    elif not outcome:
        state = "pending" if cutoff < forecast["due_at"] else "overdue"
    elif outcome["kind"] == "censor":
        state = "censored"
    else:
        state = "resolved"
        y = int(outcome["occurred"])
        result["loss"] = _exact((_number(forecast["probability"]) - y) ** 2)
        if "baseline" in forecast:
            result["baseline_loss"] = _exact((_number(forecast["baseline"]["probability"]) - y) ** 2)
    return dict(result, state=state)


def _report(db, scope, header, now, *, known_at=None):
    cutoff = _cutoff(header, now, known_at)
    # Keep forecasts with no result visible. Bound the join by knowledge time
    # so a correction cannot leak into a previously generated report.
    rows = db.execute("""SELECT f.event,f.forecast,r.revision,r.recorded,r.record
        FROM forecasts f LEFT JOIN forecast_records r
          ON r.case_id=f.case_id AND r.event=f.event AND r.recorded<=?
        WHERE f.case_id=? AND f.cohort=? ORDER BY f.event,r.revision""", (cutoff, *scope))
    states = dict.fromkeys(("pending", "overdue", "resolved", "inapplicable",
                            "withdrawn", "censored"), 0)
    paired = late = 0
    total_loss = paired_loss = baseline_loss = Fraction(0)
    details, observations, transitions = [], [], []
    initial_eligible = disputed = 0
    for event, entries in groupby(rows, key=lambda row: row["event"]):
        group = list(entries)
        forecast = json.loads(group[0]["forecast"], object_pairs_hook=unique_pairs)
        records = [_unpack(r) for r in group if r["revision"] is not None]
        item = _evaluate(dict(forecast=forecast, records=records), cutoff)
        first = [next(r for r in records if r["kind"] == k)
                 for k in ("act",) if _latest(records, k)]
        resolution = next((r for r in records if r["kind"] in ("resolve", "censor")), None)
        if resolution:
            first.append(resolution)
        initial = _evaluate(dict(forecast=forecast, records=first), cutoff)
        initial_eligible += initial["state"] == "resolved"
        contested = False
        for position, rec in enumerate(records):
            if "correction" not in rec and rec["kind"] != "withdraw":
                continue
            def snapshot(end):
                value = _evaluate(dict(forecast=forecast, records=records[:end]), rec["recorded"])
                return dict(state=value["state"], loss=value["loss"])
            after_result = resolution is not None and resolution["revision"] < rec["revision"]
            contested |= after_result and "correction" in rec
            transitions.append(dict(event=event, revision=rec["revision"], at=rec["recorded"],
                                    reason=rec.get("correction", rec.get("reason")),
                                    before=snapshot(position), after=snapshot(position + 1),
                                    post_outcome=after_result, kind=rec["kind"]))
        disputed += contested
        observations.append((forecast, item))
        states[item["state"]] += 1
        details.append(dict(event=event, state=item["state"], revision=item["revision"],
                            due_at=item["due_at"], loss=item["loss"], baseline_loss=item["baseline_loss"]))
        if item["state"] != "resolved":
            continue
        if _latest(records, "resolve")["recorded"] > item["due_at"]:
            late += 1
        loss = _number(item["loss"])
        total_loss += loss
        if item["baseline_loss"] is not None:
            paired += 1
            paired_loss += loss
            baseline_loss += _number(item["baseline_loss"])
    total, eligible = len(details), states["resolved"]
    return dict(**calibration.summarize(header["frozen"], observations), header=dict(header), origin=header["origin"], known_at=cutoff, states=states,
                initial_eligible=initial_eligible, eligibility_delta=eligible-initial_eligible,
                disputed=disputed, transitions=transitions, evidence_review_required=bool(disputed),
                total=total, eligible=eligible, coverage=_exact(Fraction(eligible, total)),
                mean_loss=_exact(total_loss / eligible) if eligible else None,
                paired=dict(count=paired, forecast=_exact(paired_loss / paired) if paired else None,
                            baseline=_exact(baseline_loss / paired) if paired else None),
                missing_baseline=eligible - paired, late_reports=late, events=details,
                delay_bias_possible=bool(states["pending"] or states["overdue"] or states["censored"]))


def _status(db, scope, header, now, *, event, known_at=None):
    cutoff = _cutoff(header, now, known_at)
    return dict(_evaluate(_history(db, scope, event), cutoff), known_at=cutoff,
                origin=header["origin"], frozen_version=header["version"])


def _record(action, history, header, now, *, correction=None, **args):
    records, forecast = history["records"], history["forecast"]
    if _latest(records, "withdraw"):
        raise ValueError("A withdrawn forecast cannot be reused")
    act = _latest(records, "act")
    outcome = _latest(records, "resolve", "censor")
    if action == "act":
        record = _act(header, forecast, now, **args)
        if outcome and outcome["kind"] == "resolve" and record["at"] > outcome["at"]:
            raise ValueError("Correction would place the action after the observation")
        replaces = act
    elif action == "resolve":
        record = _observation(forecast, act, now, **args)
        replaces = outcome
    elif action in ("censor", "withdraw") and args.keys() == {"reason"}:
        record = dict(kind=action, reason=key(args["reason"], "reason"))
        replaces = outcome if action == "censor" else None
    else:
        raise ValueError("Invalid forecast operation")
    if replaces:
        record.update(correction=key(correction, "correction"), replaces=replaces["revision"])
    elif correction is not None:
        raise ValueError("No previous record to correct")
    return record


def _write(db, scope, header, now, action, *, event, if_revision, **args):
    history = _history(db, scope, event)
    records = history["records"]
    if type(if_revision) is not int or if_revision != len(records):
        raise ValueError("Read the current event revision")
    record = _record(action, history, header, now, **args)
    _bind(db, scope[0], record, now)
    db.execute("""INSERT INTO forecast_records(case_id,event,revision,recorded,record)
                  VALUES(?,?,?,?,?)""", (scope[0], event, if_revision + 1, now, json.dumps(record)))
    return dict(event=event, revision=if_revision + 1, recorded=now)


def _bind(db, case, record, now):
    """Pin declared tracked aliases to the admitted root, never to its spelling alone."""
    for item in (record, record.get("baseline", {})):
        if "source" not in item:
            continue
        lineage.guard_origin(db, item["source"])
        lineage.guard_retired(db, case, item["source"])
        if not lineage.enabled(db):
            continue
        row = db.execute("""SELECT s.*,r.recorded,r.valid_until FROM memory_sources s
            LEFT JOIN revisions r ON r.note_id=s.note_id WHERE s.case_id=? AND s.source_id=?""",
            (case, item["source"])).fetchone()
        if row:
            if (row["origin"] != "observed" or row["state"] != "admitted" or row["recorded"] > now
                    or (row["valid_until"] and row["valid_until"] <= now)):
                raise ValueError("Forecast evidence unavailable")
            item["evidence_id"] = row["note_id"]


def _check_sources(db, scope, now):
    rows = db.execute("""SELECT forecast FROM forecasts WHERE case_id=? AND cohort=?
        UNION ALL SELECT record FROM forecast_records JOIN forecasts USING(case_id,event)
        WHERE case_id=? AND cohort=?""", (*scope, *scope))
    for row in rows:
        record = json.loads(row[0], object_pairs_hook=unique_pairs)
        for item in (record, record.get("baseline", {})):
            if "source" not in item:
                continue
            lineage.guard_retired(db, scope[0], item["source"])
            if "evidence_id" not in item:
                if lineage.enabled(db) and db.execute("""SELECT 1 FROM memory_sources
                        WHERE case_id=? AND source_id=? AND origin!='observed'""",
                        (scope[0], item["source"])).fetchone():
                    raise ValueError("Unbound citation has non-observed ancestry")
                continue
            if not db.execute("""SELECT 1 FROM memory_sources s
                JOIN revisions r ON s.note_id=r.note_id WHERE s.case_id=? AND s.source_id=?
                AND s.note_id=? AND s.state='admitted' AND r.recorded<=?
                AND (r.valid_until IS NULL OR r.valid_until>?)""",
                (scope[0], item["source"], item["evidence_id"], now, now)).fetchone():
                raise ValueError("Forecast evidence unavailable")


def handle(db, case, now, *, action, cohort, **args):
    scope = case["id"], key(cohort, "cohort")
    target = revocations.source_key(*scope)
    anchor = db.execute("""SELECT version FROM protection.revocations WHERE action='forecast-check'
        AND case_id=? AND target=? ORDER BY serial DESC LIMIT 1""", (scope[0], target)).fetchone()
    count = db.execute("""SELECT count(r.revision) FROM forecasts f LEFT JOIN forecast_records r
        USING(case_id,event) WHERE f.case_id=? AND f.cohort=?""",
        scope).fetchone()[0]
    if anchor and (anchor[0] != count or action == "freeze"):
        raise ValueError("Recover the latest forecast journal before reuse")
    _check_sources(db, scope, now)
    result = _handle(db, case, now, action=action, cohort=cohort, **args)
    if action not in ("history", "status", "report"):
        revocations.remember(db, "forecast-check", scope[0], target, now, count + int(action != "freeze"))
    return result


def _handle(db, case, now, *, action, cohort, **args):
    scope = case["id"], key(cohort, "cohort")
    if action not in ("history", "status", "report"):
        require_save(args.pop("save_local", None))
        version = args.pop("if_version", None)
        if type(version) is not int or version != case["version"] or now < case["created"]:
            raise ValueError("Review the current case version and clock")
        if action == "freeze":
            return _freeze(db, scope, now, version, **args)
    header = db.execute("SELECT * FROM forecast_cohorts WHERE case_id=? AND cohort=?", scope).fetchone()
    if not header or header["frozen"] > now:
        raise ValueError("Unknown cohort at this time")
    if db.execute("""SELECT 1 FROM forecast_records r JOIN forecasts f
                     ON f.case_id=r.case_id AND f.event=r.event
                     WHERE f.case_id=? AND f.cohort=? AND r.recorded>? LIMIT 1""",
                  (*scope, now)).fetchone():
        raise ValueError("Clock precedes latest cohort record")
    if action == "report":
        return _report(db, scope, header, now, **args)
    if action == "status":
        return _status(db, scope, header, now, **args)
    if action == "history":
        return dict(header=dict(header), **_history(db, scope, **args))
    return _write(db, scope, header, now, action, **args)
