"""Private scenario reconstruction from declared inputs. No database or IO."""

from collections import defaultdict
from fractions import Fraction
from time import monotonic

from .. import analysis
from ..policy import key
from .market import timestamp
from .finance import customs, project
from .market import campaign, count, fields, path


def validate(plan):
    fields(
        plan,
        "cutoff dates unit ratio opening floor loss_limit objective baseline fallback "
        "options worlds signals unknowns",
        "customers",
    )
    if "customers" in plan and plan["customers"]["unit"] != plan["unit"]:
        raise ValueError("Use the common currency")
    dates = [timestamp(t) for t in plan["dates"]]
    if (
        not 1 <= len(dates) <= 52
        or dates != sorted(set(dates))
        or timestamp(plan["cutoff"]) >= dates[0]
        or plan["unit"] not in ("rial", "toman")
        or plan["objective"] not in ("contribution", "retention", "cost")
    ):
        raise ValueError("Check objective, currency and ordered horizon")
    for field in ("opening", "floor", "loss_limit"):
        count(plan[field])
    count(plan["ratio"], 1)
    for k in ("worlds", "options"):
        if not isinstance(plan[k], dict) or not 1 <= len(plan[k]) <= 32:
            raise ValueError("Bound scenario size before submission")
        for name in plan[k]:
            key(name, k)
    if any(plan[f] not in plan["options"] for f in ("baseline", "fallback")):
        raise ValueError("Supply the baseline and fallback")
    if len(plan["options"]) * len(plan["worlds"]) * len(dates) > 256:
        raise ValueError("Exceeds 256 branch turns. No paths run")
    if not isinstance(plan["unknowns"], list) or not isinstance(plan["signals"], list):
        raise ValueError("Declare unknowns and sources")
    if len(plan["signals"]) > 64 or len(plan["unknowns"]) > 64:
        raise ValueError("Reduce observations and unknowns")
    for item in plan["unknowns"]:
        key(item, "unknown")
    for opt in plan["options"].values():
        if len(opt["orders"]) != len(dates):
            raise ValueError("Supply one order per period")
    for world in plan["worlds"].values():
        fields(world, "market cash", "notice lots platform")
        book = world["cash"]
        for rows, limit in (
            (world.get("lots", []), 256),
            (book["flows"], 512),
            (book.get("rules", []), 32),
            (book.get("asset", {}).get("windows", []), 128),
            (world["market"].get("events", []), 52),
        ):
            if not isinstance(rows, list) or len(rows) > limit:
                raise ValueError("Reduce scheduled events before simulation")
        if ("notice" in world) != ("lots" in world):
            raise ValueError("Declare the shipment regime")
        if any(
            f["kind"] in ("payment", "replacement") and timestamp(f["at"]) > dates[-1]
            for f in world["cash"]["flows"]
        ):
            raise ValueError("Extend horizon through every declared liability")
        market = world["market"]
        if any(len(a["orders"]) != len(dates) for a in market["actors"].values()) or any(
            count(e["turn"]) > len(dates) for e in market.get("events", [])
        ):
            raise ValueError("Use the common horizon")
    return dates


def signals(plan, dates, notes):
    """Only numeric observations with declared entity verification can reach a slot."""
    seen, audit, packets = set(), [], defaultdict(dict)
    actors = set.intersection(
        *[set(w["market"]["actors"]) | {"p0"} for w in plan["worlds"].values()]
    )
    for s in plan["signals"]:
        fields(
            s,
            "source_id origin entity verified event known visibility slots kind locator",
            "release authority goods port",
        )
        release = count(s.get("release", 1), 1, len(dates))
        audience = s["slots"]
        origin = key(s["origin"], "origin")
        note = notes.get(s["source_id"])
        event, known = timestamp(s["event"]), timestamp(s["known"])
        if (
            not note
            or s["verified"] is not True
            or not event <= known <= timestamp(plan["cutoff"])
            or note["recorded"] > timestamp(plan["cutoff"])
            or s["entity"] not in actors
            or s["kind"] not in ("delivery", "order", "campaign", "access", "shift", "exception")
            or not isinstance(audience, list)
            or set(audience) - actors
            or len(set(audience)) != len(audience)
        ):
            raise ValueError("Check origin, entity, audience and availability")
        visibility = s["visibility"]
        if not (
            (visibility == "public" and set(audience) == actors)
            or (visibility == "private" and audience == [s["entity"]])
            or (visibility == "shared" and len(audience) >= 2)
            or (visibility in ("unavailable", "referee") and not audience)
        ):
            raise ValueError("Invalid signal scope")
        value = count(note["body"])
        locator = key(s["locator"], "locator")
        tag = ("origin", origin.casefold(), s["entity"], s["kind"], event)
        root = ("root", s["source_id"], s["entity"], s["kind"], event)
        if tag in seen or root in seen:
            raise ValueError("Collapse duplicate origins first")
        seen.update((tag, root))
        audit.append(dict(s, locator=locator, version=note["version"]))
        if s["kind"] == "exception":
            for label in ("authority", "goods", "port"):
                key(s[label], label)
            if value not in (0, 1):
                raise ValueError("Confirm exemption scope")
        for t in range(release, len(dates) + 1):
            for slot in audience:
                view = packets[t, slot]
                view["s" + str(len(view))] = dict(
                    kind=s["kind"],
                    entity=s["entity"],
                    at=event,
                    value=value,
                    release=release,
                    scope=[s[label] for label in ("authority", "goods", "port")]
                    if s["kind"] == "exception"
                    else None,
                )
    return packets, audit


def branch(plan, world, opt, dates, views, rules):
    horizon = len(dates)
    book = world["cash"]
    refunds = []
    for event in world["market"].get("events", []):
        turn = count(event["turn"], 1, 52)
        if turn <= horizon and "reversals" in event:
            if len(event["reversals"]) > 64:
                raise ValueError("Bound the return schedule")
            cost = sum(count(r["units"], 1) * (count(r["refund"]) + count(r["recovery"]))
                       for r in event["reversals"] if r["party"] == "p0")
            if cost:
                refunds.append(dict(id=f"refund-{turn}", kind="payment", amount=cost, at=dates[turn-1]))
    finance = project(
        dict(book, flows=book["flows"] + refunds),
        plan["cutoff"],
        dates[-1],
        plan["unit"],
        plan["ratio"],
        plan["opening"],
        plan["floor"],
        opt["cost"],
        dates[0],
        rules,
    )
    lost, ready = finance["channel_lost"], finance["fallback_at"]
    blocked = {i for i, d in enumerate(dates, 1) if lost and lost <= d < ready}
    lots, arrivals = [], defaultdict(int)
    if "notice" in world:
        notice = world["notice"]
        originals = {r["id"]: r for r in world["lots"]}
        for lot in customs(notice, world["lots"]):
            if lot["at"] <= timestamp(plan["cutoff"]):
                raise ValueError("Use opening stock for prior transactions")
            if lot["at"] > dates[-1]:
                continue
            # An owner-visible exception affects only transactions still ahead at disclosure.
            exceptions = {
                s["value"]
                for s in views.get((horizon, "p0"), {}).values()
                if s["kind"] == "exception"
                and s["scope"] == [notice["authority"], lot["goods"], lot["port"]]
                and dates[s["release"] - 1] <= lot["at"]
            }
            if len(exceptions) > 1:
                lot["state"] = "unknown"
            elif exceptions:
                lot = customs(
                    dict(notice, exempt_cleared=bool(exceptions.pop())), [originals[lot["id"]]]
                )[0]
            lots.append(lot)
            if lot["state"] not in ("blocked", "unknown"):
                arrivals[next(i for i, d in enumerate(dates, 1) if d >= lot["at"])] += lot["units"]
    result = path(
        world["market"], opt, horizon, observations=views, blocked=blocked, extra=arrivals
    )
    for row, date in zip(result["turns"], dates):
        row["effective"] = date
    issues = []
    if finance["shortfall"]:
        issues.append("cash_floor")
    if finance["unknown"] or any(lot["state"] == "unknown" for lot in lots):
        issues.append("verify_implementation")
    # Margins are nonnegative. Before dispatch the full fixed cost is exposed.
    if count(opt["cost"]) > count(plan["loss_limit"]):
        issues.append("loss_limit")
    if plan["objective"] == "retention":
        issues.append("missing_renewal_cohort")
    if result["contribution"] < -count(plan["loss_limit"]) and "loss_limit" not in issues:
        issues.append("loss_limit")
    payoff = {
        "contribution": result["contribution"],
        "cost": -count(opt["cost"]),
        "retention": result["retained"],
    }[plan["objective"]]
    platform = campaign(cycles=horizon, **world["platform"]) if "platform" in world else []
    return dict(
        result, finance=finance, lots=lots, platform=platform, platform_in_payoff=False, blocked=issues, payoff=payoff
    )


def simulate(plan, dates, observations, rules, deadline):
    paths = {}
    for name, w in sorted(plan["worlds"].items()):
        paths[name] = {}
        for action, opt in sorted(plan["options"].items()):
            if monotonic() > deadline:
                raise ValueError("Local time budget exhausted. No transition")
            paths[name][action] = branch(plan, w, opt, dates, observations, rules)
    return paths


def compare(plan, paths, language, veto):
    summary, leaders = {}, {}
    for state, options in paths.items():
        feasible = {k: v["payoff"] for k, v in options.items() if not v["blocked"]}
        leaders[state] = sorted(k for k in feasible if feasible[k] == max(feasible.values()))
    for action in plan["options"]:
        rows = {k: v[action] for k, v in paths.items()}

        def value(state):
            return rows[state]["payoff"] or 0

        adverse = max(rows, key=lambda s: (rows[s]["finance"]["shortfall"], -value(s)))
        good = max(rows, key=value)
        blockers = {k: r["blocked"] for k, r in rows.items() if r["blocked"]}
        regret = None
        if not blockers:
            regret = max(paths[k][leaders[k][0]]["payoff"] - value(k) for k in rows)
        summary[action] = dict(
            favorable=good,
            adverse=adverse,
            blocked=blockers,
            worst_regret=regret,
            recovery={
                s: r["finance"]["recovered_at"]
                for s, r in rows.items()
                if r["finance"]["breach_at"]
            },
            fallback_ready={
                s: r["finance"]["fallback_at"]
                for s, r in rows.items()
                if r["finance"]["channel_lost"]
            },
            peak_gap_rial=rows[adverse]["finance"]["shortfall"],
            earliest_breach=min(
                (r["finance"]["breach_at"] for r in rows.values() if r["finance"]["breach_at"]),
                default=None,
            ),
        )
    valid = {k: v["worst_regret"] for k, v in summary.items() if v["worst_regret"] is not None}
    choices = sorted(k for k in valid if valid[k] == min(valid.values())) if not veto else []
    threshold = None
    if len(paths) == 2 and len(valid) == 2 and plan["baseline"] in valid:
        base = plan["baseline"]
        other = next(a for a in valid if a != base)
        deltas = {s: r[other]["payoff"] - r[base]["payoff"] for s, r in paths.items()}
        lo, hi = min(deltas.values()), max(deltas.values())
        if lo < 0 < hi:
            threshold = dict(
                action=other,
                adverse=min(deltas, key=deltas.get),
                break_even=analysis._exact(Fraction(hi, hi - lo)),
                estimated=False,
            )
    return dict(
        choices=choices,
        wait=not choices,
        baseline=plan["baseline"],
        fallback=plan["fallback"],
        by_action=summary,
        leaders=leaders,
        reversal=len(set(map(tuple, leaders.values()))) > 1,
        constraints=veto,
        threshold=threshold,
        question=clarify(
            language,
            any(x["peak_gap_rial"] for x in summary.values()),
            any(
                "verify_implementation" in reasons
                for x in summary.values()
                for reasons in x["blocked"].values()
            ),
        ),
    )


def clarify(language, funding, uncertain):
    if language == "fa":
        q = (
            "تا موعد پرداخت کدام منبع واقعاً قابل برداشت است؟"
            if funding
            else "چه مدرکی برای ظرفیت واکنش رقیب دارید؟"
        )
        choices = (
            ["وصول طلب", "فروش تسویه‌شده", "ذخیرهٔ مستقل", "نامشخص یا هیچ‌کدام"]
            if funding
            else ["تحویل ثبت‌شده", "شیفت جدید تأییدشده", "فقط تبلیغ", "نامشخص یا مدرک دیگر"]
        )
        why = "کسری نقدی مانع اجراست." if funding else "تغییر ظرفیت می‌تواند انتخاب را عوض کند."
    else:
        q = (
            "Which funds clear before the payment?"
            if funding
            else "What supports the rival's response capacity?"
        )
        choices = (
            ["Collection", "Settled sale", "Independent reserve", "None or unknown"]
            if funding
            else [
                "Recorded deliveries",
                "Confirmed new shift",
                "Only advertising",
                "Other or unknown",
            ]
        )
        why = (
            "A shortfall blocks execution."
            if funding
            else "Capacity can reverse the preferred action."
        )
    if uncertain:
        if language == "fa":
            q = "اجرای مقررات برای این معامله چگونه تأیید شده است؟"
            choices = ["سند اجرای معامله", "معافیت معتبر", "فقط اطلاعیه", "نامشخص یا سایر"]
            why = "زمان اجرا یا تسویه می‌تواند مسیر قابل اتکا را تغییر دهد."
        else:
            q = "What confirms implementation for this transaction?"
            choices = [
                "Execution record",
                "Applicable exemption",
                "Announcement only",
                "Other or unknown",
            ]
            why = "The effective restriction or clearing date may change which path is feasible."
    return dict(
        topic="implementation" if uncertain else "funding" if funding else "capacity",
        question=q,
        choices=choices,
        reason=why,
        skip=True,
        correct=True,
        free_text=True,
        consent=False,
    )
