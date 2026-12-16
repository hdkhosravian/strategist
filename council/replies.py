"""Inspect a synthetic treasury reply. Never issue or accept a real worker message."""
import json

from . import cash as schedule
from . import hermes_adapter as adapter
from . import roles
from .policy import unique_pairs


def _problem(row, receipt, reply, expected):
    if not isinstance(reply, dict) or reply.keys() != {
            "status", "exit_reason", "truncated", "schema_valid", "api_calls", "route", "summary"}:
        return "envelope"
    if (reply["status"] != "completed" or reply["exit_reason"] != "completed"
            or reply["truncated"] is not False or reply["schema_valid"] is not True):
        return "incomplete_or_invalid"
    if reply["route"] != dict(label=row["route"], provider="simulated", model="fixture-v1"):
        return "route"
    if type(reply["api_calls"]) is not int or reply["api_calls"] != receipt["calls"]:
        return "usage"
    if not isinstance(reply["summary"], str):
        return "summary"
    try:
        body = json.loads(reply["summary"], object_pairs_hook=unique_pairs)
        if not isinstance(body, dict) or body.keys() != {
                "task_id", "attempt_id", "digest", "role", "result"}:
            return "summary"
        if (body["task_id"] != row["id"] or body["attempt_id"] != receipt["attempt_id"]
                or body["digest"] != row["digest"] or body["role"] != "treasurer"):
            return "identity"
        if roles.validate("treasurer", body["result"]) != expected:
            return "calculation"
    except (ValueError, TypeError, RecursionError):
        return "summary"
    return None


def inspect(db, row, now, *, cash, reply):
    if (row["state"] != "simulated" or row["route"] == adapter.REVIEWED
            or roles.digest("treasurer", cash) != row["digest"]):
        raise ValueError("Require settled synthetic work and the original cash schedule")
    receipt = adapter.lookup(db, row, now, settled=True)
    if not receipt or receipt["outcome"] not in ("delivered", "retried"):
        raise ValueError("No matching completion receipt")

    # A malformed conclusion might be the only warning. Replay the entire
    # authorized schedule independently, even if the worker returned no JSON.
    replay = schedule.calculate(cash)
    expected = {field: replay[field] for field in ("unit", "floor_status", "shortfall", "closing")}
    problem = _problem(row, receipt, reply, expected)
    first = replay["first_breach"]
    when = next((event["at"] for event in replay["timeline"] if event["id"] == first), None)
    if first == "opening":
        when = cash["opening_at"]
    local = dict(expected, minimum=replay["minimum"], first_breach=first, first_breach_at=when)
    return dict(status="quarantined" if problem else "consistent_fixture", reason=problem,
                local=local, manual_review_required=bool(problem or replay["floor_status"] != "covered"))
