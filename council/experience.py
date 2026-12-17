"""Owner-initiated reviews. All reads and writes share the case transaction."""
from datetime import datetime, timedelta
from fractions import Fraction
import json

from . import lineage, outcomes, sources, transfer
from .policy import key, timestamp, unique_pairs


def _execution(*, assigned, delivered, exposed, executed, supply_checked, rival_closed,
               stalled_regions, realized, unit, at, event, cohort):
    counts = (assigned, delivered, exposed, executed)
    if (any(type(n) is not int or n < 0 for n in counts) or not assigned
            or not assigned >= delivered >= exposed >= executed
            or any(v is not None and type(v) is not bool for v in (supply_checked, rival_closed))
            or not isinstance(stalled_regions, list) or type(realized) is not int
            or unit not in ("rial", "toman")):
        raise ValueError("Check assignment, delivery, exposure, execution and realized value")
    return dict(assigned=assigned, delivered=delivered, exposed=exposed, executed=executed,
                supply_checked=supply_checked, rival_closed=rival_closed, realized=realized,
                unit=unit, stalled_regions=[key(r, "region") for r in stalled_regions],
                at=timestamp(at), event=key(event, "event"), cohort=key(cohort, "cohort"))


def _observe(store, case, now, *, source_id, execution, if_version, confirm, save_local):
    row = lineage._source(store.db, case["id"], source_id)
    data = _execution(**execution)
    if data["at"] > now or confirm != "review-execution":
        raise ValueError("Confirm an observed execution record")
    history = outcomes.handle(store.db, case, now, action="history",
                              event=data["event"], cohort=data["cohort"])
    act = outcomes._latest(history["records"], "act")
    if not act or act["at"] > data["at"]:
        raise ValueError("Record the actual action first")
    if history["header"]["origin"] != "observed":
        raise ValueError("Keep synthetic forecasts out of field observations")
    data["action_revision"] = act["revision"]
    return lineage._admit(store, row, now, if_version=if_version, save_local=save_local,
                          confirm="admit-local", kind="outcome", mechanism="execution",
                          body=json.dumps(data, sort_keys=True))


def _debrief(store, case, now, *, cohort, known_at=None):
    ref = case["id"]
    report = outcomes.handle(store.db, case, now, action="report", cohort=cohort, known_at=known_at)
    header, cutoff = report["header"], report["known_at"]
    original = store._view("view", now, case_id=ref, known_at=header["frozen"])
    current = store._view("view", now, case_id=ref, known_at=cutoff)
    roots = {r["note_id"]: r["origin"] for r in lineage.inventory(store.db, case)["sources"]}
    def metadata(note):
        return {**{k: note[k] for k in ("kind", "note_id", "version", "recorded", "source",
                                         "valid_from", "valid_until", "share_until")},
                "provenance": roots.get(note["note_id"], "declared")}
    before = [metadata(n) for n in original["notes"] if n["version"] <= header["version"]]
    objectives = []
    if store.db.execute("PRAGMA user_version").fetchone()[0] >= 13:
        objectives = [dict(r) for r in store.db.execute("""SELECT objective,mode,version,recorded
            FROM mandates WHERE case_id=? AND recorded<=? ORDER BY version""", (ref, cutoff))]
    triggers = set()
    if any(o["version"] > header["version"] for o in objectives):
        triggers.add("objective_or_audience")
    if {(n["note_id"], n["version"]) for n in before} != {
            (n["note_id"], n["version"]) for n in current["notes"]}:
        triggers.add("evidence_or_expiry")
    if store.db.execute("""SELECT 1 FROM protection.revocations WHERE case_id=? AND
        action IN ('revoke-grant','withdraw-source','delete-note','delete-lineage','revise','settlement-check')
        AND version>? AND recorded<=?""", (ref, header["version"], cutoff)).fetchone():
        triggers.add("permission_or_terms")
    reviews = []
    for item in report["events"]:
        history = outcomes.handle(store.db, case, now, action="history", cohort=cohort, event=item["event"])
        records = [r for r in history["records"] if r["recorded"] <= cutoff]
        act = outcomes._latest(records, "act")
        observation = outcomes._latest(records, "resolve", "censor")
        if act and (act["chosen"] != act["actual"] or item["state"] == "inapplicable"):
            triggers.add("intervention")
        if item["state"] == "resolved":
            triggers.add("outcome")
        if any("correction" in r for r in records):
            triggers.add("correction")
        evidence = []
        for note in current["notes"]:
            if (note["mechanism"] != "execution" or note["kind"] != "outcome"
                    or roots.get(note["note_id"]) != "observed" or not act):
                continue
            try:
                payload = json.loads(note["body"], object_pairs_hook=unique_pairs)
                revision = payload.pop("action_revision")
                data = _execution(**payload)
            except (TypeError, KeyError, ValueError, AttributeError, RecursionError):
                continue
            if (data["cohort"] == cohort and data["event"] == item["event"]
                    and revision == act["revision"] and act["at"] <= data["at"] <= note["recorded"]):
                evidence.append(dict(data, source=note["source"], recorded=note["recorded"]))
        checks = []
        if len(evidence) == 1:
            facts = evidence[0]
            if facts["supply_checked"] is not True:
                checks.append("retain_supply_check")
            if facts["rival_closed"] is not False:
                checks.append("compare_competitor_timing")
            if facts["assigned"] != facts["executed"]:
                checks.append("audit_delivery_and_exposure")
            if facts["stalled_regions"]:
                checks.append("inspect_regional_dependencies")
        else:
            checks.append("unknown_execution" if not evidence else "conflicting_execution")
        reviews.append(dict(status=item, prediction=history["forecast"], action=act,
                            observation=observation, execution=evidence[0] if len(evidence) == 1 else None,
                            checks=checks, causal_effect=None, council_credit=None))
    return dict(at_freeze=before, objectives=objectives, known_at=cutoff, origin=header["origin"],
                reviews=reviews, triggers=sorted(triggers), promotion=False)


def _handoffs(store, case, now, *, opportunities, denominator, threshold_hours, source_id=None,
              **approval):
    if (not isinstance(opportunities, list) or not opportunities or type(denominator) is not int
            or denominator < len(opportunities) or type(threshold_hours) is not int or not 1 <= threshold_hours <= 876000):
        raise ValueError("Specify observation opportunities, denominator and delay threshold")
    ref = case["id"]
    rows = store._view("recall", now, case_id=ref)["notes"]
    observations = {n["source"]: n for n in rows if n["mechanism"] == "handoff"
                    and n["kind"] in ("outcome", "counterexample")}
    late, controls, teams, vendors, projects = [], [], set(), set(), set()
    for alias in opportunities:
        root = lineage._source(store.db, ref, alias)
        note = observations.get(alias)
        if not note or root["origin"] != "observed" or root["note_id"] != note["note_id"]:
            raise ValueError("Require admitted handoff outcomes")
        data = json.loads(note["body"], object_pairs_hook=unique_pairs)
        if not isinstance(data, dict) or data.keys() != {"project","team","vendor","ready","received"}:
            raise ValueError("Require comparable handoff logs")
        project, team, vendor = (key(data[k], k) for k in ("project","team","vendor"))
        ready, received = timestamp(data["ready"]), timestamp(data["received"])
        if project in projects or not ready <= received <= note["recorded"]:
            raise ValueError("Check distinct projects and chronology")
        projects.add(project)
        if datetime.fromisoformat(received) - datetime.fromisoformat(ready) > timedelta(hours=threshold_hours):
            late.append(alias)
            teams.add(team)
            vendors.add(vendor)
        else:
            controls.append(alias)
    state = ("unknown" if len(projects) < denominator or len(late) < 2 else
             "shared_vendor" if len(vendors) == 1 else
             "same_team" if len(teams) == 1 else "recurring_pattern")
    result = dict(state=state, late=late, counterexamples=controls, denominator=denominator,
                  observed=len(projects), teams=len(teams), vendors=len(vendors), independent_causes=None)
    if source_id is None and not approval:
        return result
    if state == "unknown" or not controls or approval.pop("confirm", None) != "review-handoffs":
        raise ValueError("Require scope, complete observations, controls and explicit review")
    parents = {r[0] for r in store.db.execute(
        "SELECT parent FROM memory_edges WHERE case_id=? AND child=?", (ref, source_id))}
    if set(opportunities) != parents or approval.keys() != {"if_version","valid_until","save_local"}:
        raise ValueError("Bind all and only the reviewed observations")
    question, exception = (
        ("آیا زمان تحویل بین تیم‌ها از حد مجاز گذشت؟", "قرارداد یا پیمانکار متفاوت را جدا بررسی کنید.")
        if case["language"] == "fa" else
        ("Did the handoff exceed the reviewed delay threshold?", "Recheck for another vendor or contract."))
    body = f"{question} [{state}, {threshold_hours} h, {len(late)}/{denominator}]"
    result["candidate"] = lineage._admit(store, lineage._source(store.db, ref, source_id), now,
        confirm="admit-local", kind="lesson", mechanism="handoff", body=body, exception=exception,
        basis=late[0], **approval)
    return result


def _extraction(store, case, now, *, format, mechanism, report, **approval):
    if format not in ("pdf", "html") or mechanism != "comparable-growth" or not isinstance(report, dict) or report.get("op") != "report_growth":
        raise ValueError("Use a supported comparable-growth report")
    # A complete, independently checked HTML table with no adjustments can
    # bypass the PDF locator step. Never infer this from a missing footnote.
    if format == "html" and report.get("coverage") == "complete_no_notes":
        if report.get("footnote") is not None or any(
                not isinstance(report.get(k), dict) or report[k].get("excluded") != 0
                for k in ("prior", "current")):
            raise ValueError("Check HTML coverage and exclusions")
        result = sources.report_growth(report, clean_html=True)
    else:
        result = sources.report_growth(report)
    delta = report["current"]["reported"], report["prior"]["reported"]
    growth = result["growth_percent"]
    reversal = growth is not None and (delta[0] - delta[1]) * Fraction(growth) < 0
    response = dict(growth_percent=growth, gaps=result["gaps"], footnote_check=format == "pdf",
                    reversal=reversal, promotion=False)
    if approval:
        if (not reversal or format != "pdf" or approval.pop("confirm", None) != "record-missed-footnote"
                or approval.keys() != {"if_version", "save_local"}):
            raise ValueError("Confirm a PDF footnote reversal only")
        data = dict(case_id=case["id"], kind="counterexample", mechanism="pdf-growth",
                    source="extraction-review", body="pdf:comparable-growth:missed-footnote:sign-reversal",
                    **approval)
        lineage.guard_manual(store.db, data)
        response["failure"] = store._record("record", now, **data)
    return response


def handle(store, case, now, *, action, **args):
    handlers = {"candidate": transfer.candidate, "transfer": transfer.compare,
                "observe": _observe, "debrief": _debrief, "handoffs": _handoffs,
                "extraction": _extraction}
    if action not in handlers:
        raise ValueError("Unknown experience operation")
    return handlers[action](store, case, now, **args)
