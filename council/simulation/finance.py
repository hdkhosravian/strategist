"""One declared cash account. Projected clearing never enters a field ledger."""

from datetime import datetime, timedelta

from .. import cash, settlement
from ..policy import key
from .market import timestamp
from .market import count, fields, flag


def customs(notice, lots):
    fields(
        notice, "authority goods announced effective until implemented exempt_cleared", "locator"
    )
    for field in ("authority", "goods"):
        key(notice[field], field)
    announced, start, end = [timestamp(notice[k]) for k in ("announced", "effective", "until")]
    exempt = flag(notice["exempt_cleared"])
    implementation = {
        key(k, "port"): timestamp(v) if v is not None else None
        for k, v in notice["implemented"].items()
    }
    if not announced <= start < end or any(v and v < start for v in implementation.values()):
        raise ValueError("Check operational dates")
    seen, report = set(), []
    for lot in lots:
        fields(lot, "id port goods shipped cleared transaction units")
        ship, clear, at = [timestamp(lot[k]) for k in ("shipped", "cleared", "transaction")]
        if not ship <= clear <= at or key(lot["id"], "lot") in seen:
            raise ValueError("Check unique lots and clearance sequence")
        seen.add(lot["id"])
        port = key(lot["port"], "port")
        applied = implementation.get(port)
        if key(lot["goods"], "goods") != notice["goods"] or at < start:
            state = "unchanged"
        elif at >= end:
            state = "reversed"
        elif not applied:
            state = "unknown"
        elif at < applied:
            state = "delayed"
        elif exempt and clear < applied:
            state = "exempt"
        else:
            state = "blocked"
        report.append(
            dict(
                lot,
                units=count(lot["units"], 1),
                state=state,
                at=at,
                applied=applied,
                authority=notice["authority"],
                announced=announced,
            )
        )
    return report


def _trades(asset, rules, start, end, schedule):
    fields(asset, "contract instrument venue quantity mark windows group")
    for k in ("contract", "instrument", "venue", "group"):
        key(asset[k], k)
    remaining = count(asset["quantity"])
    mark = count(asset["mark"]) * remaining
    last = start
    trades = []
    pending = 0
    unknown = False
    for i, window in enumerate(asset["windows"]):
        fields(window, "at access volume price")
        at = timestamp(window["at"])
        if last >= at or window["access"] not in ("open", "halt", "closed", "unknown"):
            raise ValueError("Check trading order and access")
        last = at
        volume, price = count(window["volume"]), count(window["price"], 1)
        if at > end:
            continue
        unknown |= window["access"] == "unknown"
        filled = min(remaining, volume) if window["access"] == "open" else 0
        remaining -= filled
        due = None
        terms = "no_execution"
        if filled:
            applicable = [
                r
                for r in rules
                if r["group"] == asset["group"] and r["effective"] <= at < r["until"]
            ]
            try:
                results = {
                    settlement._due(dict(accepted=at, contract=asset["contract"]), r)
                    for r in applicable or [None]
                }
                if len(results) != 1 or any(not r.get("available", True) for r in applicable):
                    raise ValueError("Conflicting terms")
                terms, date = results.pop()
                due = timestamp(date.isoformat())
            except (ValueError, KeyError, OverflowError):
                terms, unknown = "unresolved", True
            if due and due <= end:
                schedule("fill-" + str(i), due, filled * price)
            else:
                pending += filled * price
        trades.append(
            dict(
                at=at,
                access=window["access"],
                filled=filled,
                price=price,
                remaining=remaining,
                clears=due,
                rule=terms,
            )
        )
    return dict(trades=trades, mark=mark, remaining=remaining, receivable=pending, unknown=unknown)


def project(book, cutoff, until, unit, ratio, opening, floor, cost, first, notices=()):
    fields(book, "flows", "asset rules shock restricted")
    start, end = timestamp(cutoff), timestamp(until)
    ratio = count(ratio, 1)
    factor = cash._factor(unit, ratio)
    restricted = count(book.get("restricted", 0))
    opening = count(opening) - restricted
    if opening < 0 or not start < timestamp(first) <= end:
        raise ValueError("Check restricted funds and time window")
    rules = list(notices)
    for r in book.get("rules", []):
        fields(r, "group effective until calendar cutoff_hour grandfathered confirm")
        rules.append(
            dict(
                settlement._notice(**{k: v for k, v in r.items() if k != "group"}),
                group=key(r["group"], "group"),
            )
        )
    flows, seen, effects = [], set(), []

    def add(ref, at, amount):
        if amount and at <= end:
            flows.append(
                dict(
                    id=ref,
                    unit=unit,
                    total=amount,
                    events=[dict(id=ref, at=at, amount=amount, stage="projected")],
                )
            )

    add("action", timestamp(first), -count(cost))
    shock = book.get("shock")
    outage = fallback = None
    shared = set()
    if shock is not None:
        fields(shock, "at until dependency delay_hours surcharge channel", "backup independent correlated")
        begins, expires = timestamp(shock["at"]), timestamp(shock["until"])
        link = key(shock["dependency"], "dependency")
        linked = shock.get("correlated", [])
        if not isinstance(linked, list) or len(linked) > 64:
            raise ValueError("Bound correlated dependencies")
        shared = {link, *(key(v, "dependency") for v in linked)}
        delay = count(shock["delay_hours"], 0, 87600)
        surcharge = count(shock["surcharge"])
        if not start < begins < expires:
            raise ValueError("Check shock interval")
        if key(shock["channel"], "channel") in shared and begins <= end:
            outage, fallback = begins, expires
            if flag(shock.get("independent", False)):
                ready = timestamp(shock["backup"])
                fallback = max(begins, min(ready, expires))
    if not isinstance(book["flows"], list) or len(book["flows"]) > 564:
        raise ValueError("Bound cash flows")
    reserves = sum(f["kind"] == "reserve" for f in book["flows"])
    limits, used = {}, {}
    for f in sorted(book["flows"], key=lambda row: (timestamp(row["at"]), row["id"])):
        fields(f, "id kind at amount", "dependency independent included committed due "
               "facility collateral facility_cap collateral_cap")
        ref, kind = key(f["id"], "flow"), f["kind"]
        at = timestamp(f["at"])
        due = timestamp(f.get("due", at))
        amount = count(f["amount"], 1)
        if ref in seen or ref.startswith("fill-") or ref in ("action", "opening") or at <= start:
            raise ValueError("Duplicate, reserved or backdated cash event")
        seen.add(ref)
        link_id = key(f["dependency"], "dependency") if "dependency" in f else None
        metadata = {"facility", "collateral", "facility_cap", "collateral_cap"}
        pools = []
        if metadata.intersection(f) or kind == "reserve" and reserves > 1:
            if kind != "reserve" or not metadata <= f.keys():
                raise ValueError("Multiple reserves need named facilities, collateral and limits")
            for label in ("facility", "collateral"):
                pool = label, key(f[label], label)
                cap = count(f[label + "_cap"], 1)
                if limits.setdefault(pool, cap) != cap:
                    raise ValueError("Conflicting funding caps")
                pools.append(pool)
        exposed = bool(shared.intersection({link_id, *(name for _, name in pools)})) and begins <= at < expires
        if kind == "reserve":
            if not (
                flag(f["committed"])
                and flag(f["independent"])
                and not flag(f["included"])
                and not exposed
            ):
                amount = 0
            for pool in pools:
                amount = min(amount, limits[pool] - used.get(pool, 0))
            for pool in pools:
                used[pool] = used.get(pool, 0) + amount
        elif kind == "collection":
            if exposed:
                at = timestamp((datetime.fromisoformat(at) + timedelta(hours=delay)).isoformat())
        elif kind in ("payment", "replacement"):
            if due != at:
                raise ValueError("Book obligations at their due time")
            amount = -amount - (surcharge if exposed and kind == "replacement" else 0)
        else:
            raise ValueError("Unknown cash event")
        if min(timestamp(f["at"]), due) <= end:
            effects.append(
                dict(
                    id=ref,
                    kind=kind,
                    due=due,
                    at=at,
                    amount=amount * factor,
                    exposed=exposed,
                    cleared=at <= end and amount > 0,
                )
            )
        add(ref, at, amount)
    trades = (
        _trades(book["asset"], rules, start, end, add)
        if "asset" in book
        else dict(trades=[], unknown=False, mark=0, remaining=0, receivable=0)
    )
    result = cash.calculate(
        dict(
            op="cash",
            opening_at=start,
            as_of=start,
            opening=opening,
            unit=unit,
            rials_per_toman=ratio,
            floor=count(floor),
            obligations=flows,
        )
    )
    if result["closing"] != opening * factor + sum(f["amount"] for f in result["timeline"]):
        raise ValueError("Unbalanced projection")
    breach = start if result["first_breach"] == "opening" else None
    recovery = None
    events = {event["id"]: event for event in effects}
    for flow in result["timeline"]:
        if flow["amount"] < 0:
            # Earlier obligations consume headroom first, including existing arrears.
            due = -flow["amount"]
            headroom = max(0, flow["balance"] + due - result["floor"])
            funded = min(due, headroom)
            payment = dict(funded=funded, short_at_due=due - funded, cleared=funded == due)
            flow.update(payment)
            if flow["id"] in events:
                events[flow["id"]].update(payment)
        if flow["balance"] < result["floor"]:
            breach = breach or flow["at"]
            recovery = None
        elif breach and not recovery:
            recovery = flow["at"]
        flow["unfunded"] = max(0, -flow["balance"])
    return dict(
        result,
        **trades,
        restricted=restricted * factor,
        asset_unit=unit,
        events=effects,
        channel_lost=outage,
        fallback_at=fallback,
        breach_at=breach,
        recovered_at=recovery,
        projection_only=True,
    )
