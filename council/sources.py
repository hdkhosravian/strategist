"""Offline checks on owner-transcribed evidence. No implicit document verification."""
from fractions import Fraction

from .analysis import _exact, _label
from .policy import key, text, timestamp


def _fields(record, required):
    if not isinstance(record, dict) or record.keys() != required:
        raise ValueError("Missing or unexpected source fields")


def report_growth(request, *, clean_html=False):
    """Restate two periods on an explicitly comparable basis."""
    _fields(request, {"op", "document", "scope", "unit", "coverage", "comparable",
                      "prior", "current", "footnote"})
    for field in ("document", "scope", "unit"):
        text(request[field], field)
    if not clean_html and request["coverage"] not in ("snippet", "table_only", "table_and_notes"):
        raise ValueError("Unknown report coverage")
    gaps, continuing, periods = [], {}, set()
    if not clean_html and request["coverage"] != "table_and_notes":
        gaps.append("coverage")
    if type(request["comparable"]) is not bool:
        raise ValueError("Declare whether both periods have comparable scope and units")
    if not request["comparable"]:
        gaps.append("scope")
    note = request["footnote"]
    if note is None:
        if not clean_html:
            gaps.append("footnote")
    else:
        _fields(note, {"locator", "excerpt"})
        for field in note:
            text(note[field], field)

    for name in ("prior", "current"):
        row = request[name]
        _fields(row, {"period", "locator", "reported", "excluded"})
        periods.add(_label(row["period"], "period"))
        text(row["locator"], "locator")
        for field in ("reported", "excluded"):
            if row[field] is None:
                gaps.append(f"{name}.{field}")
            elif type(row[field]) is not int:
                raise ValueError("Use signed whole amounts in one declared scale")
        if row["reported"] is not None and row["excluded"] is not None:
            continuing[name] = row["reported"] - row["excluded"]
    if len(periods) != 2:
        raise ValueError("Use distinct reporting periods")
    growth = None
    if gaps:
        continuing = None
    elif continuing["prior"] <= 0:
        gaps.append("nonpositive_base")
    else:
        growth = _exact(100 * Fraction(continuing["current"] - continuing["prior"], continuing["prior"]))
    return dict(source=request, continuing=continuing, growth_percent=growth,
                gaps=gaps, verified=False, origin="declared")


def _order(record):
    key(record["scope"], "scope")
    text(record["unit"], "unit")
    if record["cohort"] not in ("public", "member"):
        raise ValueError("Choose public or member terms")
    if type(record["quantity"]) is not int or record["quantity"] <= 0:
        raise ValueError("Use a positive whole quantity")


def quote_review(request):
    """Check declared terms at purchase time. Do not rank unlike offers."""
    match = {"scope", "cohort", "unit", "quantity"}
    costs = ("unit_price", "tax", "delivery", "fees")
    dates = ("observed", "valid_from", "expires")
    _fields(request, match | {"op", "as_of", "purchase_at", "offers"})
    _order(request)
    cutoff, purchase = timestamp(request["as_of"]), timestamp(request["purchase_at"])
    if purchase < cutoff or not isinstance(request["offers"], list):
        raise ValueError("Supply offers and a purchase at or after the decision time")
    eligible, excluded, expired = {}, {}, {}
    for offer in request["offers"]:
        _fields(offer, match | set(costs) | set(dates) | {"id", "kind", "terms"})
        _order(offer)
        ref = key(offer["id"], "offer")
        if ref in eligible or ref in excluded:
            raise ValueError("Duplicate offer")
        if offer["kind"] not in ("signed_quote", "checkout", "screenshot", "listing"):
            raise ValueError("Unknown source of terms")
        if offer["terms"] not in ("confirmed", "withdrawn", "unknown"):
            raise ValueError("Declare the current status of the terms")
        reasons = sorted(k for k in match if offer[k] != request[k])
        if offer["kind"] not in ("signed_quote", "checkout"):
            reasons.append("kind")
        if offer["terms"] != "confirmed":
            reasons.append("terms")
        times = {k: timestamp(offer[k]) if offer[k] is not None else None for k in dates}
        if times["observed"] is None or times["observed"] > cutoff:
            reasons.append("observed")
        if times["valid_from"] is None or times["valid_from"] > purchase:
            reasons.append("valid_from")
        if times["expires"] is None or times["expires"] <= purchase:
            reasons.append("expires")
        if times["valid_from"] and times["expires"] and times["valid_from"] >= times["expires"]:
            raise ValueError("Invalid offer validity interval")
        for field in costs:
            if offer[field] is None:
                reasons.append(field)
            elif type(offer[field]) is not int or offer[field] < 0:
                raise ValueError("Use whole nonnegative costs or null for unknowns")
        if reasons:
            excluded[ref] = reasons
        if not reasons or (reasons == ["expires"] and times["expires"] is not None):
            total = offer["quantity"] * offer["unit_price"] + sum(offer[k] for k in costs[1:])
            if reasons:
                expired[ref] = total
            else:
                eligible[ref] = total
    return dict(unit=request["unit"], cohort=request["cohort"], purchase_at=purchase,
                eligible=eligible, excluded=excluded, expired_reference_only=expired,
                request_fresh_terms=not eligible, origin="declared", verified=False)


def selected_quotes(require_receipt, *, now, purchase_at, scope, quantity, unit, selections):
    """Apply the same pricing checks to separately authorized public and member terms."""
    if not isinstance(selections, list) or not selections:
        raise ValueError("Supply the approved selections and transcribed offers")
    cohorts = {"public": [], "member": []}
    seen, aliases = set(), set()
    for entry in selections:
        _fields(entry, {"reader_id", "capture", "offer"})
        ref, capture, offer = entry["reader_id"], entry["capture"], entry["offer"]
        require_receipt(ref, capture)
        if ref in seen or not isinstance(offer, dict) or offer.get("cohort") != capture["access"]:
            raise ValueError("Use one receipt per offer with the same access context")
        alias = key(offer.get("id"), "offer")
        if alias in aliases:
            raise ValueError("Duplicate offer alias")
        if offer.get("observed") and timestamp(offer["observed"]) > timestamp(capture["captured_at"]):
            raise ValueError("The selection predates the observation")
        seen.add(ref)
        aliases.add(alias)
        cohorts[capture["access"]].append(offer)
    results = {cohort: quote_review(dict(op="quote_review", as_of=now, purchase_at=purchase_at,
                                        scope=scope, quantity=quantity, unit=unit,
                                        cohort=cohort, offers=offers))
               for cohort, offers in cohorts.items()}
    return dict(cohorts=results, origin="local_receipts", terms="declared", verified=False)
