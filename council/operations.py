"""Capacity and time vetoes for a single resource."""
from .policy import timestamp


def capacity(request):
    fields = {"hours", "fixed", "onboarding", "support", "active", "target", "months"}
    if request.keys() != fields | {"op"} or any(
            type(request[k]) is not int or request[k] < 0 for k in fields):
        raise ValueError("Provide nonnegative whole hours, account counts and months")
    onboarding, support = request["onboarding"], request["support"]
    available = request["hours"] - request["fixed"]
    active, target = request["active"], request["target"]
    if not onboarding or not request["months"] or active * support > available:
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
    if not isinstance(items, list):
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
    if request.keys() != {"op", "required", "protected"}:
        raise ValueError("Missing or unexpected calendar fields")
    required = _windows(request["required"])
    protected = _windows(request["protected"])
    if not required:
        raise ValueError("Provide required intervals")
    conflicts = [dict(required=i, protected=j)
                 for i, (start, end) in enumerate(required)
                 for j, (left, right) in enumerate(protected)
                 if start < right and left < end]
    return dict(clear=not conflicts, conflicts=conflicts)
