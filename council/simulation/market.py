"""Whole-unit importer clearing and lagged strategic response policies."""

import re
from ..policy import key, mechanism, timestamp as utc


def timestamp(value):
    """Normalize digits only. Calendar conversion remains the operator's responsibility."""
    if isinstance(value, str):
        value = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    return utc(value)


def currency(value):
    tag = mechanism(value).replace(" ", "")
    unit = {"ریال": "rial", "تومان": "toman"}.get(tag, value)
    if unit not in ("rial", "toman"):
        raise ValueError("Specify rial or toman and declare the conversion")
    return unit


def count(n, low=0, high=10**15):
    if isinstance(n, str) and len(n) <= 16 and n.isdecimal():
        n = int(n)
    if type(n) is not int or not low <= n <= high:
        raise ValueError("Check whole nonnegative amounts and bounds")
    return n


def fields(row, required, optional=""):
    if (
        not isinstance(row, dict)
        or not set(required.split()) <= row.keys()
        or row.keys() - set((required + " " + optional).split())
    ):
        raise ValueError("Missing or unexpected scenario fields")


def flag(value):
    if type(value) is not bool:
        raise ValueError("Explicit boolean required")
    return value


def allocate(stock, claims, guarantees, policy, priority=None):
    """Serve contractual minima first. Fill ties by stable slot, never arrival order."""
    stock = count(stock)
    if policy not in ("priority", "equal") or guarantees.keys() - claims.keys():
        raise ValueError("Unknown rationing rule or beneficiary")
    order = sorted(claims) if priority is None else priority
    if not isinstance(order, list) or sorted(order) != sorted(claims):
        raise ValueError("Rank each buyer once")
    result = {k: min(count(claims[k]), count(guarantees.get(k, 0))) for k in order}
    free = stock - sum(result.values())
    if free < 0:
        raise ValueError("Cannot meet guaranteed demand")
    pending = [k for k in order if claims[k] > result[k]]
    while free and pending:
        share = free if policy == "priority" else max(1, free // len(pending))
        for k in pending:
            take = min(free, share, claims[k] - result[k])
            result[k] += take
            free -= take
        pending = [k for k in pending if claims[k] > result[k]]
    return result


def campaign(*, orders, sellers, capacity, cycles, fixed):
    """Backlog costs one seller and halves ranking at the next cycle."""
    base, sellers, capacity = count(orders), count(sellers), count(capacity)
    flag(fixed)
    history = []
    backlog, rank = 0, 100
    for t in range(1, count(cycles, 1, 52) + 1):
        traffic = base * rank // 100
        fulfilled = min(backlog + traffic, sellers * capacity)
        backlog += traffic - fulfilled
        exits = int(bool(backlog and sellers))
        history.append(
            dict(
                cycle=t,
                rank=rank,
                traffic=traffic,
                orders=traffic,
                capacity=sellers * capacity,
                fulfilled=fulfilled,
                backlog=backlog,
                sellers=sellers,
                exits=exits,
            )
        )
        sellers -= exits
        rank = 100 if fixed or not backlog else max(1, rank // 2)
    return history


def dossier(actor, owner=False):
    fields(
        actor,
        "orders capacity " + ("margin cost" if owner else "role"),
        "wait "
        + (
            "launch partner exclusive churn visible_cut"
            if owner
            else "copy_lag exit shift match demand_if_match profile"
        ),
    )
    if not owner and actor["role"] not in ("competitor", "buyer", "supplier", "importer"):
        raise ValueError("Unsupported importer role")
    count(actor["capacity"])
    flag(actor.get("wait", True))
    if not isinstance(actor["orders"], list) or not 1 <= len(actor["orders"]) <= 52:
        raise ValueError("Supply dated requests")
    for n in actor["orders"]:
        count(n)
    for k in ("launch", "partner", "exclusive", "copy_lag", "exit"):
        if k in actor:
            count(actor[k], 1, 1000)
    if owner:
        count(actor["margin"])
        count(actor["cost"])
        count(actor.get("churn", 0))
        flag(actor.get("visible_cut", False))
        if ("exclusive" in actor) != ("partner" in actor):
            raise ValueError("Specify partnership duration")
    else:
        if "profile" in actor:
            profile = actor["profile"]
            fields(
                profile,
                "segment objective benefit cost budget obligation alternatives counterevidence refresh",
            )
            for field in ("segment", "objective", "refresh"):
                key(profile[field], field)
            for field in ("benefit", "cost", "budget", "obligation"):
                count(profile[field])
            for field, n in (("alternatives", 2), ("counterevidence", 1)):
                values = profile[field]
                if not isinstance(values, list) or len({key(v, field) for v in values}) < n:
                    raise ValueError("Declare rival policies and contrary evidence")
        if "shift" in actor:
            fields(actor["shift"], "confirmed capacity")
            count(actor["shift"]["confirmed"], 1, 52)
            count(actor["shift"]["capacity"])
        if "match" in actor or "demand_if_match" in actor:
            flag(actor["match"])
            count(actor["demand_if_match"])
        if actor["role"] != "competitor" and ("match" in actor or "copy_lag" in actor):
            raise ValueError("Only competitors may match or imitate")


def _view(slot, actor, t, pending, last, signals):
    if len(actor["orders"]) < t:
        raise ValueError("Missing response. Supply zero for no new orders")
    new = count(actor["orders"][t - 1])
    inactive = t >= count(actor.get("exit", 1000))
    if inactive and new:
        raise ValueError("Order after exit")
    cap = count(actor["capacity"])
    shift = actor.get("shift")
    if shift and t > count(shift["confirmed"]):
        cap = count(shift["capacity"])
    shifts = [
        obs
        for obs in signals.values()
        if isinstance(obs, dict)
        and obs["kind"] == "shift"
        and obs["entity"] == slot
        and obs["release"] < t
    ]
    if shifts:
        latest = max(obs["release"] for obs in shifts)
        values = {obs["value"] for obs in shifts if obs["release"] == latest}
        if len(values) != 1 or shift:
            raise ValueError("Resolve conflicting capacity evidence")
        cap = values.pop()
    return dict(
        slot=slot,
        role=actor.get("role", "owner"),
        turn=t,
        capacity=0 if inactive else cap,
        new=new,
        backlog=pending,
        last_fill=last,
        active=not inactive,
        observations={k: v for k, v in signals.items()},
        wait=actor.get("wait", True),
    )


def propose(view):
    """The order policy sees only its local packet. Outstanding orders retain priority."""
    quantity = min(view["capacity"], view["new"] + view["backlog"])
    return dict(
        slot=view["slot"],
        role=view["role"],
        turn=view["turn"],
        quantity=quantity,
        action="request" if quantity else "hold",
        alternative="defer",
        citations=sorted(view["observations"]),
        policy="fill-to-capacity/1",
    )


def response(view, lag, match, profile, funded):
    """One response program can cover both price matching and later feature imitation."""
    visible = view["observations"]
    eligible = (
        lag is not None
        and visible["public_since"] is not None
        and copy_eligible(visible["public_since"], lag, view["turn"])
    )
    matched = match and visible["cut"]
    reply = dict(copied=eligible, matched=matched, policy="visible-response/1")
    if profile:
        cost = count(profile["cost"])
        available = count(profile["budget"]) - count(profile["obligation"])
        credible = cost <= min(available, count(profile["benefit"]))
        active = credible and (eligible or matched)
        reply.update(
            copied=eligible and credible,
            matched=matched and credible,
            spent=cost if active and not funded else 0,
            reason=(
                "funded_response"
                if active
                else "infeasible_or_unprofitable"
                if eligible or matched
                else "wait_for_signal"
            ),
            policy="funded-response/1",
        )
    return reply


def copy_eligible(public_since, lag, now):
    return now >= public_since + count(lag, 1, 1000)


def path(world, option, horizon, *, observations=None, blocked=(), extra=None):
    """Rebuild a deterministic prefix from the same opening, including all prior shortages."""
    fields(world, "stock policy actors", "reserved guarantees events priority")
    actors = world["actors"]
    if (
        not isinstance(actors, dict)
        or len(actors) > 15
        or any(not re.fullmatch(r"p[1-9][0-9]?", s) for s in actors)
    ):
        raise ValueError("Use up to fifteen opaque buyer slots")
    dossier(option, True)
    for a in actors.values():
        dossier(a)
    agents = {"p0": option, **dict(sorted(actors.items()))}
    backlog = dict.fromkeys(agents, 0)
    last = backlog.copy()
    stock, reserved = count(world["stock"]), count(world.get("reserved", 0))
    if reserved > stock:
        raise ValueError("Reservations exceed opening stock")
    events = {}
    lots = {}
    named = any("reversals" in e for e in world.get("events", []))
    for row in world.get("events", []):
        fields(row, "turn", "arrivals returns reversals loss")
        if named and "returns" in row:
            raise ValueError("Do not mix physical-only and attributed returns")
        turn = count(row["turn"], 1, 52)
        if turn in events:
            raise ValueError("Combine simultaneous importer events once")
        events[turn] = row
    launch, signed = count(option.get("launch", 1000)), count(option.get("partner", 1000)) + 1
    funded = set()
    sold = churn = 0
    history, exposed, copied = [], [], {}
    contribution = -count(option["cost"])
    for t in range(1, count(horizon, 1, 52) + 1):
        event = events.get(t, {})
        opening = stock
        arrivals = count(event.get("arrivals", 0)) + (extra or {}).get(t, 0)
        returns, loss = count(event.get("returns", 0)), count(event.get("loss", 0))
        expense = 0
        reversals = event.get("reversals", [])
        if not isinstance(reversals, list) or len(reversals) > 64:
            raise ValueError("Bound the return schedule")
        for reversal in reversals:
            fields(reversal, "party sale_turn units refund recovery")
            party = key(reversal["party"], "party")
            sale = count(reversal["sale_turn"], 1, t-1), party
            units = count(reversal["units"], 1)
            if lots.get(sale, 0) < units:
                raise ValueError("Return exceeds unreturned units for this sale")
            lots[sale] -= units
            returns += units
            charge = units * (count(reversal["refund"]) + count(reversal["recovery"]))
            if party == "p0":
                expense += charge
        contribution -= expense
        if returns > sold:
            raise ValueError("Return exceeds prior deliveries")
        stock += arrivals + returns - loss
        if stock < reserved:
            raise ValueError("Loss would consume restricted stock")
        # A public launch or cut precedes the competing decisions. A signature takes a cycle.
        exclusive = signed <= t < signed + count(option.get("exclusive", 0)) and t not in blocked
        signals = dict(
            public_since=launch if launch <= t else None,
            cut=option.get("visible_cut", False),
            exclusive=exclusive,
        )
        views = {}
        for slot, agent in agents.items():
            local = (observations or {}).get((t, slot), {})
            views[slot] = _view(slot, agent, t, backlog[slot], last[slot], dict(signals, **local))
        replies = {}
        demand = views["p0"]["new"]
        for slot, actor in actors.items():
            view = views[slot]
            if not view["active"]:
                continue
            reply = response(
                view,
                actor.get("copy_lag"),
                actor.get("match", False),
                actor.get("profile"),
                slot in funded,
            )
            if reply["copied"]:
                copied.setdefault(slot, t)
            if reply["matched"]:
                demand = min(demand, count(actor["demand_if_match"]))
            if reply.get("spent"):
                funded.add(slot)
            replies[slot] = reply
        if not exclusive and any(r["copied"] for r in replies.values()):
            exposed.append(t)
            churn = min(demand, churn + count(option.get("churn", 0)))
        views["p0"]["new"] = max(0, demand - churn)
        # Seal every order before clearing. No order policy receives its peers' packets.
        moves = [propose(view) for view in views.values()]
        claims = {r["slot"]: r["quantity"] for r in moves}
        guarantees = world.get("guarantees", {}) if t == 1 else {}
        allocated = allocate(
            stock - reserved, claims, guarantees, world["policy"], world.get("priority")
        )
        held = sum(min(claims[k], count(v)) for k, v in guarantees.items())
        free = stock - reserved - held
        delivered = sum(allocated.values())
        stock -= delivered
        sold += delivered - returns
        if stock < reserved or opening + arrivals + returns - loss != stock + delivered:
            raise ValueError("Physical balance failed")
        lost = {}
        for k, v in views.items():
            unmet = v["new"] + v["backlog"] - allocated[k]
            backlog[k] = unmet if v["active"] and v["wait"] else 0
            lost[k] = unmet - backlog[k]
        for party, units in allocated.items():
            lots[t, party] = units
        last = allocated
        contribution += allocated["p0"] * count(option["margin"])
        history.append(
            dict(
                turn=t,
                opening=opening,
                arrivals=arrivals,
                returns=returns,
                **(dict(reversals=reversals, owner_outflow=expense) if named else {}),
                loss=loss,
                reserved=reserved,
                guaranteed=held,
                free=free,
                allocated=allocated,
                stock=stock,
                delivered=delivered,
                backlog=backlog.copy(),
                lost=lost,
                views=views,
                moves=moves,
                exclusive=exclusive,
                signed=t >= signed,
                churn=churn,
                responses=replies,
            )
        )
    return dict(
        turns=history,
        contribution=contribution,
        retained=None,
        final_requested=history[-1]["views"]["p0"]["new"],
        remaining=history[-1]["views"]["p0"]["new"],
        exposed=exposed,
        copy_turn=min(copied.values(), default=None),
        copied=copied,
    )
