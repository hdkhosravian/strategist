"""One explicit, dated cash scenario. All arithmetic uses whole rials."""
from .policy import key, timestamp


def _integer(value):
    if type(value) is not int:
        raise ValueError("Use whole amounts and an integer conversion factor")
    return value


def _factor(unit, ratio):
    if unit not in ("rial", "toman"):
        raise ValueError("Declare rial or toman")
    return 1 if unit == "rial" else ratio


def _entries(items, fields):
    if not isinstance(items, list):
        raise ValueError("Expected a list")
    for item in items:
        if not isinstance(item, dict) or item.keys() != fields:
            raise ValueError("Missing or unexpected cash fields")
        yield item


def _movements(obligations, ratio, start, cutoff):
    ids, refs = set(), {"opening"}
    flows, ignored, unallocated = [], [], {}
    for item in _entries(obligations, {"id", "unit", "total", "events"}):
        ref = key(item["id"], "obligation")
        if ref in ids:
            raise ValueError("Duplicate obligation")
        ids.add(ref)
        factor = _factor(item["unit"], ratio)
        total = _integer(item["total"]) * factor
        if total == 0:
            raise ValueError("Obligation totals must be nonzero")
        remaining = total
        for event in _entries(item["events"], {"id", "at", "amount", "stage"}):
            eid = key(event["id"], "event")
            if eid in refs:
                raise ValueError("Duplicate or reserved event ID")
            refs.add(eid)
            at = timestamp(event["at"])
            amount = _integer(event["amount"]) * factor
            if amount * total <= 0:
                raise ValueError("Each event must have the same nonzero direction as its obligation")
            stage = event["stage"]
            if stage in ("quote", "contract", "invoice", "acceptance"):
                ignored.append(eid)
                continue
            if stage not in ("settlement", "projected"):
                raise ValueError("Unknown cash stage")
            if at <= start or (stage == "settlement") != (at <= cutoff):
                raise ValueError("Check opening, settlement and projection dates against the cutoff")
            remaining -= amount
            if remaining * total < 0:
                raise ValueError("Cash events exceed the obligation total")
            flows.append(dict(at=at, amount=amount, stage=stage, id=eid, obligation=ref))
        if remaining:
            unallocated[ref] = remaining
    return flows, ignored, unallocated


def calculate(request):
    if request.keys() != {"op", "opening_at", "as_of", "unit", "opening", "floor",
                          "rials_per_toman", "obligations"}:
        raise ValueError("Missing or unexpected scenario fields")
    ratio = _integer(request["rials_per_toman"])
    start = timestamp(request["opening_at"])
    cutoff = timestamp(request["as_of"])
    if ratio <= 0 or start > cutoff or _integer(request["floor"]) < 0:
        raise ValueError("Invalid conversion factor, opening time or floor")
    factor = _factor(request["unit"], ratio)
    balance = minimum = settled = _integer(request["opening"]) * factor
    floor = request["floor"] * factor
    breach = "opening" if balance < floor else None
    flows, ignored, unallocated = _movements(request["obligations"], ratio, start, cutoff)
    # A same-instant receipt cannot safely fund a payment without a known clearing order.
    flows.sort(key=lambda flow: (flow["at"], flow["amount"] > 0, flow["id"]))
    for flow in flows:
        balance += flow["amount"]
        flow["balance"] = balance
        if flow["stage"] == "settlement":
            settled = balance
        minimum = min(balance, minimum)
        if balance < floor and breach is None:
            breach = flow["id"]
    # Keep scheduled arithmetic available when dates are missing. Never certify
    # the floor on an incomplete schedule or net uncertain income against costs.
    floor_status = "incomplete" if unallocated else ("breach" if breach else "covered")
    unscheduled = -sum(amount for amount in unallocated.values() if amount < 0)
    return dict(unit="rial", floor=floor, floor_status=floor_status,
                unscheduled_outflows=unscheduled, settled_balance=settled, timeline=flows,
                minimum=minimum, closing=balance, shortfall=max(0, floor - minimum),
                first_breach=breach, ignored=ignored, unallocated=unallocated)
