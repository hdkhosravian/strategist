"""Offline checks on owner-transcribed evidence. No implicit document verification."""
from fractions import Fraction

from .analysis import _exact, _label
from .policy import text


def _fields(record, required):
    if not isinstance(record, dict) or record.keys() != required:
        raise ValueError("Missing or unexpected source fields")


def report_growth(request):
    """Restate two periods on an explicitly comparable basis."""
    _fields(request, {"op", "document", "scope", "unit", "coverage", "comparable",
                      "prior", "current", "footnote"})
    for field in ("document", "scope", "unit"):
        text(request[field], field)
    if request["coverage"] not in ("snippet", "table_only", "table_and_notes"):
        raise ValueError("Unknown report coverage")
    gaps, continuing, periods = [], {}, set()
    if request["coverage"] != "table_and_notes":
        gaps.append("coverage")
    if type(request["comparable"]) is not bool:
        raise ValueError("Declare whether both periods have comparable scope and units")
    if not request["comparable"]:
        gaps.append("scope")
    note = request["footnote"]
    if note is None:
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
