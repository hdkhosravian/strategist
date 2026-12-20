"""Coverage gate for a decision map. Pure function: no journal, network or model.

The chair declares the drivers a decision depends on, how old evidence for each may be
(the analysts judge this per driver: a price moves in days, a statute holds until amended)
and whether the driver is decisive. Analysts' dated claims are then checked against that map.
"""
from datetime import date
from urllib.parse import urlsplit

from .policy import key, text

CONFIDENCE = ("high", "medium", "low")
CLAIM_FIELDS = {"driver", "observed", "family", "confidence"}
# Second-level labels under which the registrable name is three labels long (news.co.ir).
SECOND_LEVEL = {"co", "ac", "gov", "org", "net", "com", "sch", "id"}

def _site(url):
    host = (urlsplit(url).hostname or "") if isinstance(url, str) and len(url) <= 2000 else ""
    labels = [part for part in host.casefold().split(".") if part]
    if len(labels) < 2 or not url.startswith(("http://", "https://")):
        raise ValueError("url must be an http or https address with a host name")
    size = 3 if len(labels) >= 3 and labels[-2] in SECOND_LEVEL else 2
    return ".".join(labels[-size:])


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
                            decisive=driver["decisive"], ages=[], families=set(), sites=set(), unopened=0)
    for claim in claims:
        if not isinstance(claim, dict) or not CLAIM_FIELDS <= claim.keys() <= CLAIM_FIELDS | {"url", "opened"}:
            raise ValueError("Each claim needs driver, observed, family and confidence, and may add url and opened")
        if "opened" in claim and type(claim["opened"]) is not bool:
            raise ValueError("opened must be true when the analyst read the page and false for a search snippet")
        if claim["driver"] not in table or claim["confidence"] not in CONFIDENCE:
            raise ValueError("Claims must name a declared driver and a confidence of high, medium or low")
        age = (today - _day(claim["observed"], "observed")).days
        if age < 0:
            raise ValueError("A claim cannot be observed after as_of")
        entry = table[claim["driver"]]
        family = text(claim["family"], "family").casefold()
        site = _site(claim["url"]) if "url" in claim else family
        if claim.get("opened") is False:
            entry["unopened"] += 1  # a snippet is a lead, not evidence
            continue
        entry["ages"].append(age)
        # Only evidence inside the driver's freshness window counts toward independent sources.
        if age <= entry["max_age_days"]:
            entry["families"].add(family)
            entry["sites"].add(site)
    report, gaps, background = [], [], []
    for entry in table.values():
        freshest = min(entry["ages"], default=None)
        # Independent means a different origin and a different site, so one outlet cannot pose as two families.
        fresh_families = min(len(entry["families"]), len(entry["sites"]))
        if freshest is None and entry["unopened"]:
            state, need = "unopened", "Only search snippets. Open and read the pages behind the figures."
        elif freshest is None:
            state, need = "missing", "No evidence. Research this driver."
        elif fresh_families == 0:
            state, need = "stale", f"Newest evidence is {freshest} days old; the driver needs {entry['max_age_days']} days or newer."
        elif entry["decisive"] and fresh_families < 2:
            state, need = "single_source", "A decisive driver needs current evidence from at least two independent source families."
        else:
            state, need = "covered", None
        report.append(dict(id=entry["id"], question=entry["question"], decisive=entry["decisive"], state=state,
                           claims=len(entry["ages"]), unopened=entry["unopened"], freshest_age_days=freshest,
                           fresh_families=fresh_families,
                           max_age_days=entry["max_age_days"]))
        if state != "covered":
            (gaps if entry["decisive"] else background).append(dict(driver=entry["id"], state=state, need=need))
    return dict(as_of=today.isoformat(), drivers=report, gaps=gaps,
                open_background=[item["driver"] for item in background],
                ready=not gaps, verified=False,
                note="Checks dates, opened pages and source counts only. It cannot judge whether a source is true. "
                     "Claims marked opened=false are not counted; claims with a url count one family per site.")
