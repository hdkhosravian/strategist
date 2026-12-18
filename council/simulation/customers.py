"""Aggregate-only switching sensitivities and separate weighted cohort checks."""

from fractions import Fraction
import re
from ..analysis import _exact
from ..policy import key
from .market import timestamp
from .market import fields, count, flag


def weighted(spec):
    """Two independent stratified samples. Weights are inverse sampling fractions."""
    fields(spec, "target population origin cutoff through strata groups")
    if spec["target"] not in ("purchase", "churn") or spec["origin"] not in (
        "synthetic",
        "declared",
    ):
        raise ValueError("Check outcome definition")
    start, end = timestamp(spec["cutoff"]), timestamp(spec["through"])
    population = key(spec["population"], "population")
    if len(spec["strata"]) > 64 or len(spec["groups"]) > 128:
        raise ValueError("Reduce the number of sampled strata")
    strata = {key(k, "stratum"): count(n, 5) for k, n in spec["strata"].items()}
    if not strata or start >= end:
        raise ValueError("Check target support and dates")
    samples = {}
    families = set()
    for row in spec["groups"]:
        fields(row, "stratum split known at family population sampled events weight selection")
        family = key(row["family"], "family").casefold()
        code, split = row["stratum"], row["split"]
        at, known = timestamp(row["at"]), timestamp(row["known"])
        if (
            row["population"] != population
            or code not in strata
            or row["selection"] != "random"
            or family in families
            or (code, split) in samples
            or not at <= known <= end
            or not ((split == "past" and known <= start) or (split == "future" and at > start))
        ):
            raise ValueError("Use separate random cohorts with comparable dates and scope")
        families.add(family)
        n = count(row["sampled"], 5, strata[code])
        successes = count(row["events"], 0, n)
        if not re.fullmatch(r"[0-9]{1,16}(?:/[1-9][0-9]{0,15})?", str(row["weight"])) or Fraction(
            str(row["weight"])
        ) != Fraction(strata[code], n):
            raise ValueError("Require population divided by sampled count")
        samples[code, split] = (successes, n)
    missing = [(k, s) for k in strata for s in ("past", "future") if (k, s) not in samples]
    report = dict(missing=missing, origin=spec["origin"], target=spec["target"], future_rate=None)
    if missing:
        return report

    def rate(k, s):
        return Fraction(*samples[k, s])

    total = sum(strata.values())

    def combine(metric):
        return _exact(sum(metric(k) * n for k, n in strata.items()) / total)

    def loss(k):
        predicted, actual = rate(k, "past"), rate(k, "future")
        return actual * (1 - predicted) ** 2 + (1 - actual) * predicted**2

    return dict(
        report,
        future_rate=combine(lambda k: rate(k, "future")),
        forecast=combine(lambda k: rate(k, "past")),
        weighted_brier=combine(loss),
        n_future=sum(samples[k, "future"][1] for k in strata),
        release=False,
    )


def _choice(budget, approval_limit, veto, access, approval_days, offers, *, name, city, language):
    # Descriptors are negative controls. Resolve ties by meaning, never by order.
    eligible = [(cost, k) for k, cost in offers if cost <= approval_limit and cost <= budget]
    if not eligible or veto or not access:
        return dict(offer=None, action="stay", days=None)
    price, which = min(eligible)
    return dict(offer=which, price=price, action="switch", days=approval_days)


def study(spec):
    fields(
        spec,
        "members consent expires_at eligible nonbuyers generated renewed budget approval_limit "
        "price switching veto access approval_days unit basis",
        "sample types",
    )
    members = spec["members"]
    if (
        spec["consent"] != "aggregate-only"
        or spec["basis"] != "renewals"
        or not isinstance(members, list)
        or len(members) > 5000
        or len({key(m, "member") for m in members}) != len(members)
        or spec["unit"] not in ("rial", "toman")
    ):
        raise ValueError("Require distinct anonymous aggregate permissions")
    eligible = count(spec["eligible"], 1)
    renewed = count(spec["renewed"], 0, eligible)
    if len(members) != renewed:
        raise ValueError("Check interview denominator")
    if renewed < 5:
        return dict(state="withheld", reason="small_segment")
    generated = count(spec["generated"], 1, 100000)
    budget = count(spec["budget"])
    price = count(spec["price"])
    base = dict(
        approval_limit=count(spec["approval_limit"]),
        veto=flag(spec["veto"]),
        access=flag(spec["access"]),
        approval_days=count(spec["approval_days"]),
        budget=budget,
        offers=[("standard", price), ("service", price + 1)],
        name="alias1",
        city="site1",
        language="en",
    )
    original = _choice(**base)
    pairs = []
    for field, value in (
        ("name", "alias2"),
        ("city", "site2"),
        ("language", "fa"),
        ("offers", base["offers"][::-1]),
        ("access", not base["access"]),
    ):
        alternate = _choice(**dict(base, **{field: value}))
        pairs.append(
            dict(
                factor=field,
                before=original,
                after=alternate,
                changed=original != alternate,
                investigate=field != "access" and original != alternate,
            )
        )
    types = spec.get("types", [dict(budget=budget, size=generated)])
    if (
        not isinstance(types, list)
        or len(types) > 64
        or not isinstance(spec["switching"], list)
        or len(spec["switching"]) > 128
    ):
        raise ValueError("Reduce the switching grid")
    for group in types:
        fields(group, "budget size")
        count(group["budget"])
    if sum(count(g["size"], 5) for g in types) != generated:
        raise ValueError("Reconcile broad hypothetical segments")
    sensitivity = []
    for cost in spec["switching"]:
        cost = count(cost)
        switches = sum(
            count(g["size"])
            for g in types
            if _choice(
                **dict(base, budget=count(g["budget"]), offers=[("standard", price + cost)])
            )["action"]
            == "switch"
        )
        sensitivity.append(dict(switching_cost=cost, switches=switches))
    if not sensitivity:
        raise ValueError("Specify switching assumptions")
    return dict(
        state="exploratory",
        interviews=renewed,
        synthetic_choices=generated,
        sensitivity=sensitivity,
        pairs=pairs,
        national_rate=None,
        unknown_exits=eligible - renewed,
        nonbuyers=count(spec["nonbuyers"]),
        churn_bounds=["0", _exact(Fraction(eligible - renewed, eligible))],
        sample=weighted(spec["sample"]) if "sample" in spec else None,
        sampling=[
            "define eligible market and time",
            "sample buyers, exits and nonbuyers by stratum",
            "verify inclusion weights and actual payment access",
            "reserve later independent purchases",
        ],
    )


def permissions(db, case, spec, cutoff, now):
    if "sample" in spec and timestamp(spec["sample"]["through"]) > cutoff:
        raise ValueError("Keep later validation outcomes outside this decision")
    if timestamp(spec["expires_at"]) <= now:
        raise ValueError("Segment permission expired")
    allowed = {
        r[0]
        for r in db.execute(
            """SELECT source_id FROM memory_sources WHERE case_id=?
             AND registered<=? AND origin='aggregate' AND state='registered'""",
            (case, cutoff),
        )
    }
    if set(spec["members"]) - allowed:
        raise ValueError("Rebuild the anonymous cohort under current permissions")
