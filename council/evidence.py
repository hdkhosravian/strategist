"""Offline inspection of declared source links. No retrieval or inference."""
import unicodedata
from urllib.parse import urlsplit, unquote_plus

from .policy import key, mechanism, text, timestamp


_MATCH = {"scope", "jurisdiction", "period", "stage", "unit"}
_REQUEST = _MATCH | {"op", "claim", "as_of", "sources"}
_SOURCE = _MATCH | {"id", "family", "issuer", "document", "locator", "excerpt",
                    "limitations", "published", "observed", "retrieved", "coverage", "stance"}


def _document_identity(document):
    """Compare common aliases without rewriting the original citation."""
    name = unicodedata.normalize("NFC", document.strip())
    if not name.lower().startswith(("http://", "https://")):
        return name
    url = urlsplit(name)
    if not url.hostname or url.username is not None or any(c.isspace() for c in name):
        raise ValueError("Use a document URL without credentials or a private record ID")
    default_port = 443 if url.scheme == "https" else 80
    port = default_port if url.port is None else url.port
    # Flag conflicting families for conventional tracking aliases. Preserve
    # every other parameter byte (including order, edition and repeated keys).
    tracking = {"utm_source", "utm_campaign", "utm_medium", "utm_term", "utm_content"}
    query = tuple(pair for pair in url.query.split("&") if pair and
                  unquote_plus(pair.partition("=")[0]).casefold() not in tracking)
    return url.scheme, url.hostname, port, url.path or "/", query


def _validate(record, required, optional=()):
    if not isinstance(record, dict) or not required.issubset(record) or record.keys() - required - set(optional):
        raise ValueError("Missing or unexpected evidence fields")
    for field in _MATCH:
        text(record[field], field)
    if record["stage"] not in ("observation", "quote", "contract", "invoice", "acceptance", "settlement"):
        raise ValueError("Unknown evidence stage")


def _exclusions(source, request, cutoff):
    reasons = sorted(field for field in _MATCH if source[field] != request[field])
    if source["coverage"] != "complete":
        reasons.append("coverage")
    dates = {field: timestamp(source[field]) for field in ("observed", "published", "retrieved")}
    if max(dates.values()) > dates["retrieved"]:
        raise ValueError("Observation and publication must precede or coincide with retrieval")
    reasons.extend(field for field, value in dates.items() if value > cutoff)
    start = timestamp(source["effective_from"]) if "effective_from" in source else None
    if start and start > cutoff:
        reasons.append("effective_from")
    if "expires" in source:
        expiry = timestamp(source["expires"])
        if start and expiry <= start:
            raise ValueError("Empty evidence validity interval")
        if expiry <= cutoff:
            reasons.append("expires")
    elif source["stage"] == "quote":
        reasons.append("expires")
    return reasons


def assess(request):
    """Retain original text and dissent, including dissent within a single family."""
    _validate(request, _REQUEST)
    text(request["claim"], "claim")
    cutoff = timestamp(request["as_of"])
    if not isinstance(request["sources"], list):
        raise ValueError("Expected a list of sources")
    ids = set()
    support, dissent = set(), set()
    documents, families, excluded = {}, {}, {}
    for source in request["sources"]:
        _validate(source, _SOURCE, ("expires", "effective_from", "ancestor", "content_sha256"))
        ref = key(source["id"], "id")
        family = key(source["family"], "family")
        if ref in ids:
            raise ValueError("Duplicate evidence ID")
        ids.add(ref)
        for field in ("issuer", "document", "locator", "excerpt", "limitations"):
            text(source[field], field)
        identity = _document_identity(source["document"])
        for label in ("ancestor", "content_sha256"):
            if label in source:
                value = key(source[label], label).casefold()
                if label == "content_sha256" and (len(value) != 64 or set(value) - set("0123456789abcdef")):
                    raise ValueError("Invalid content digest")
                if documents.setdefault((label, value), family) != family:
                    raise ValueError("Confirm one origin family for related records")
        if documents.setdefault(identity, family) != family:
            raise ValueError("Conflicting origin families for one document")
        if source["stance"] not in ("supports", "contradicts"):
            raise ValueError("Unknown stance")
        if source["coverage"] not in ("complete", "partial", "snippet"):
            raise ValueError("Unknown coverage")
        reasons = _exclusions(source, request, cutoff)
        if reasons:
            excluded[ref] = reasons
            continue
        families.setdefault(family, []).append(ref)
        (support if source["stance"] == "supports" else dissent).add(family)

    def status(omit=None):
        # Each origin may contain both stances. Drop all its copies together.
        positive = len(support) > (omit in support)
        negative = len(dissent) > (omit in dissent)
        if positive and negative:
            return "disputed"
        if positive:
            return "supported"
        return "contradicted" if negative else "unknown"

    overall = status()
    without = {family: status(family) for family in families}
    return {**request, "status": overall, "verified": False, "families": families, "excluded": excluded,
            "without_family": without, "sensitive_to": sorted(k for k, v in without.items() if v != overall)}


# Each pair contains an original-source query and a contrary or limiting query.
_TERMS = {
    "settlement": (("شرایط تسویه", "تأخیر در واریز"), ("settlement terms", "transfer delay")),
    "service": (("تعرفه پشتیبانی", "استثناهای خدمات"), ("support tiers", "service exclusions")),
    "trading": (("اطلاعیه بازگشایی نماد", "توقف معاملات"), ("reopening notice", "trading halt")),
    "filing": (("صورت مالی تلفیقی", "اصلاحیه درآمد عملیاتی"), ("consolidated filing", "revenue restatement")),
    "band": (("دامنه نوسان", "استثنای صندوق"), ("price band", "fund exemption")),
    "identity": (("شناسه ملی", "شماره ثبت شعبه"), ("legal identifier", "branch registration")),
}


def research_plan(request):
    """Offer search text locally. No URL, automation, storage or implicit approval."""
    if request.keys() != {"op", "subject_fa", "subject_en", "topic", "period"}:
        raise ValueError("Supply both public aliases, one topic and a date window")
    topic = request["topic"]
    if not isinstance(topic, str) or topic not in _TERMS:
        raise ValueError("Unknown research topic")
    for field in ("subject_fa", "subject_en", "period"):
        value = text(request[field], field)
        if len(value) > 160 or value.splitlines() != [value]:
            raise ValueError("Use a short public label on one line")
    queries = {}
    for lang, terms in zip(("fa", "en"), _TERMS[topic]):
        queries[lang] = [f'{request["subject_" + lang]} {term} {request["period"]}' for term in terms]
    lookup = {lang: mechanism(request["subject_" + lang]) for lang in queries}
    return dict(queries=queries, lookup_keys=lookup, manual_only=True, verified=False,
                next_step="review_original_with_permission", snippets_are_evidence=False)
