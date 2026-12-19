"""Coverage gate for a decision map. Pure function: no journal, network or model.

The chair declares the drivers a decision depends on, how old evidence for each may be
(the analysts judge this per driver: a price moves in days, a statute holds until amended)
and whether the driver is decisive. Analysts' dated claims are then checked against that map.
"""
from datetime import date

from .policy import key, text

CONFIDENCE = ("high", "medium", "low")


def _day(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a Gregorian date written as YYYY-MM-DD") from None


def coverage(request):
    if request.keys() != {"op", "as_of", "drivers", "claims"}:
        raise ValueError("Missing or unexpected coverage fields")
    today = _day(request["as_of"], "as_of")
    drivers, claims = request["drivers"], request["claims"]
    if not isinstance(drivers, list) or not drivers or len(drivers) > 40 or not isinstance(claims, list) or len(claims) > 400:
        raise ValueError("Supply 1 to 40 drivers and up to 400 claims")
    table = {}
    for driver in drivers:
        if not isinstance(driver, dict) or driver.keys() != {"id", "question", "max_age_days", "decisive"}:
            raise ValueError("Each driver needs id, question, max_age_days and decisive")
        ident = key(driver["id"], "driver id")
        limit = driver["max_age_days"]
        if ident in table or type(limit) is not int or not 1 <= limit <= 36500 or type(driver["decisive"]) is not bool:
            raise ValueError("Driver ids must be unique, max_age_days a whole number of days and decisive a boolean")
        table[ident] = dict(id=ident, question=text(driver["question"], "question"), max_age_days=limit,
                            decisive=driver["decisive"], ages=[], families=set())
    for claim in claims:
        if not isinstance(claim, dict) or claim.keys() != {"driver", "observed", "family", "confidence"}:
            raise ValueError("Each claim needs driver, observed, family and confidence")
        if claim["driver"] not in table or claim["confidence"] not in CONFIDENCE:
            raise ValueError("Claims must name a declared driver and a confidence of high, medium or low")
        age = (today - _day(claim["observed"], "observed")).days
        if age < 0:
            raise ValueError("A claim cannot be observed after as_of")
        entry = table[claim["driver"]]
        entry["ages"].append(age)
        # Only evidence inside the driver's freshness window counts toward independent sources.
        if age <= entry["max_age_days"]:
            entry["families"].add(text(claim["family"], "family").casefold())
    report, gaps, background = [], [], []
    for entry in table.values():
        freshest = min(entry["ages"], default=None)
        fresh_families = len(entry["families"])
        if freshest is None:
            state, need = "missing", "No evidence. Research this driver."
        elif fresh_families == 0:
            state, need = "stale", f"Newest evidence is {freshest} days old; the driver needs {entry['max_age_days']} days or newer."
        elif entry["decisive"] and fresh_families < 2:
            state, need = "single_source", "A decisive driver needs current evidence from at least two independent source families."
        else:
            state, need = "covered", None
        report.append(dict(id=entry["id"], question=entry["question"], decisive=entry["decisive"], state=state,
                           claims=len(entry["ages"]), freshest_age_days=freshest, fresh_families=fresh_families,
                           max_age_days=entry["max_age_days"]))
        if state != "covered":
            (gaps if entry["decisive"] else background).append(dict(driver=entry["id"], state=state, need=need))
    return dict(as_of=today.isoformat(), drivers=report, gaps=gaps,
                open_background=[item["driver"] for item in background],
                ready=not gaps, verified=False,
                note="Checks dates and source counts only. It cannot judge whether a source is true.")
