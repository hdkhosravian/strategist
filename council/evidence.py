"""Offline inspection of declared source links. No retrieval or inference."""
import unicodedata
from urllib.parse import urlsplit

from .policy import key, text, timestamp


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
    return url.scheme, url.hostname, port, url.path or "/", url.query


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
    if "expires" in source:
        if timestamp(source["expires"]) <= cutoff:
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
    ids, stances = set(), set()
    documents, families, excluded = {}, {}, {}
    for source in request["sources"]:
        _validate(source, _SOURCE, ("expires",))
        ref = key(source["id"], "id")
        family = key(source["family"], "family")
        if ref in ids:
            raise ValueError("Duplicate evidence ID")
        ids.add(ref)
        for field in ("issuer", "document", "locator", "excerpt", "limitations"):
            text(source[field], field)
        identity = _document_identity(source["document"])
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
        stances.add(source["stance"])

    status = "unknown"
    if len(stances) == 2:
        status = "disputed"
    elif stances:
        status = "supported" if "supports" in stances else "contradicted"
    return {**request, "status": status, "verified": False, "families": families, "excluded": excluded}
