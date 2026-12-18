"""Capacity and time vetoes for a single resource."""
from datetime import datetime, timedelta

from .policy import key, timestamp


def capacity(request):
    fields = {"hours", "fixed", "onboarding", "support", "active", "target", "months"}
    if request.keys() != fields | {"op"} or any(
            type(request[k]) is not int or not 0 <= request[k] <= 10**15 for k in fields):
        raise ValueError("Provide nonnegative whole hours, account counts and months")
    onboarding, support = request["onboarding"], request["support"]
    available = request["hours"] - request["fixed"]
    active, target = request["active"], request["target"]
    if request["months"] > 1200 or not onboarding or not request["months"] or active * support > available:
        raise ValueError("Check existing load, positive onboarding time and horizon")
    # New accounts need support from next month, even beyond the horizon.
    sustainable = available // support if support else None
    goal = min(target, sustainable) if support else target
    additions = []
    for _ in range(request["months"]):
        if active >= target:
            break
        new = min(goal - active, (available - active * support) // onboarding)
        additions.append(new)
        active += new
        if not new:
            break
    return dict(additions=additions, active=active, target_reached=active >= target,
                support_ceiling=sustainable, next_month_free=available - active * support)


def _windows(items):
    if not isinstance(items, list) or len(items) > 128:
        raise ValueError("Provide a list of intervals")
    windows = []
    for item in items:
        if not isinstance(item, dict) or item.keys() != {"start", "end"}:
            raise ValueError("Supply a start and end timestamp")
        start, end = timestamp(item["start"]), timestamp(item["end"])
        if start >= end:
            raise ValueError("Each interval needs a positive duration")
        windows.append((start, end))
    return windows


def calendar(request):
    if request.keys() - {"travel_minutes"} != {"op", "required", "protected"}:
        raise ValueError("Missing or unexpected calendar fields")
    required = _windows(request["required"])
    protected = _windows(request["protected"])
    if not required:
        raise ValueError("Provide required intervals")
    conflicts = [dict(required=i, protected=j)
                 for i, (start, end) in enumerate(required)
                 for j, (left, right) in enumerate(protected)
                 if start < right and left < end]
    travel = request.get("travel_minutes", 0)
    if type(travel) is not int or not 0 <= travel <= 10080:
        raise ValueError("Use whole travel minutes up to one week")
    gap = timedelta(minutes=travel)
    violations = []
    for i, (start, end) in enumerate(required):
        for j, (left, right) in enumerate(required + protected):
            if j <= i:
                continue
            if (datetime.fromisoformat(left) - datetime.fromisoformat(end) < gap
                    and datetime.fromisoformat(start) - datetime.fromisoformat(right) < gap):
                violations.append([i, j])
    return dict(clear=not conflicts, conflicts=conflicts, protected_clear=not conflicts,
                plan_clear=not violations, plan_conflicts=violations, capacity=1)


def timeline(request):
    """One ordered commitment chain. Research alternatives before committing."""
    if request.keys() != {"op", "steps", "sites"} or not isinstance(request["sites"], list):
        raise ValueError("Supply the chain and the sites under consideration")
    sites = [key(s, "site") for s in request["sites"]]
    if not sites or len(sites) != len(set(sites)):
        raise ValueError("Supply distinct site aliases")
    steps = request["steps"]
    if not isinstance(steps, list) or not steps:
        raise ValueError("Require one dated plan")
    path = []
    seen = set()
    for step in steps:
        if not isinstance(step, dict) or step.keys() != {"id", "site", "start", "end"}:
            raise ValueError("Require a site and interval per commitment")
        name, site = key(step["id"], "step"), key(step["site"], "site")
        start, end = timestamp(step["start"]), timestamp(step["end"])
        if (site not in sites or name in seen or end <= start
                or path and (site != path[0]["site"] or start < path[-1]["end"])):
            raise ValueError("One site, unique steps and ordered intervals required")
        seen.add(name)
        path.append(dict(id=name, site=site, start=start, end=end))
    durations = [datetime.fromisoformat(s["end"]) - datetime.fromisoformat(s["start"]) for s in path]
    longest = max(durations)
    return dict(chain=path, planners=1, parallel_site_checks=sites if len(sites) > 1 else [],
                before=path[0]["start"], verify_longest=[step["id"] for step, length in
                    zip(path, durations) if length == longest])
