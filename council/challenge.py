"""Small, closed decision checks. Only the assigned evidence enters a first pass."""
from .policy import key

FIELDS = {
    "summary": ("buyer", "days"), "amendment": ("buyer", "days"),
    "estimate": ("period", "profit"), "receipts": ("period", "gross", "returns"),
    "term": ("months", "break_at"), "notice": ("exercised",),
    "purchase": ("cost", "service"), "rental": ("cost", "service"),
    "certification": ("ownership",),
    "fx": ("exposure", "hedge"), "approval": ("pending",),
    "channel": ("units", "margin", "fixed"),
}
PANELS = {
    "payment": ("summary", "summary", "amendment"),
    "ledger": ("estimate", "receipts"),
    "service": ("term", "notice"),
    "equipment": ("purchase", "rental", "certification"),
    "risk": ("fx", "approval"),
    "markets": ("channel", "channel", "channel"),
}


def finding(row):
    if not isinstance(row, dict):
        raise ValueError("Supply structured evidence")
    kind = key(row.get("kind"), "kind")
    if kind not in FIELDS or row.keys() != {"id", "family", "kind", *FIELDS[kind]}:
        raise ValueError("Unexpected evidence fields")
    key(row["id"], "source")
    key(row["family"], "family")
    for field in FIELDS[kind]:
        value = row[field]
        if field in ("buyer", "period"):
            key(value, field)
        elif field in ("service", "ownership", "pending", "exercised"):
            if type(value) is not bool:
                raise ValueError("Need an explicit observation")
        elif type(value) is not int or not 0 <= value < 2**63:
            raise ValueError("Use whole nonnegative inputs in common units")
    if kind in ("summary", "amendment"):
        return row["days"]
    if kind == "estimate":
        return row["profit"]
    if kind == "receipts":
        return row["gross"] - row["returns"]
    if kind == "term":
        if not 0 < row["break_at"] < row["months"]:
            raise ValueError("Require a break within the contract")
        return row["months"]
    if kind == "fx":
        return max(0, row["exposure"] - row["hedge"])
    if kind == "channel":
        return row["units"] * row["margin"] - row["fixed"]
    return int(row[FIELDS[kind][0]])


def validate(panel, records, constraints):
    if (key(panel, "panel") not in PANELS or not isinstance(records, list)
            or len(records) != len(PANELS[panel]) or not isinstance(constraints, dict)):
        raise ValueError("Incomplete panel")
    for row in records:
        finding(row)
    if (sorted(r["kind"] for r in records) != sorted(PANELS[panel])
            or len({r["id"] for r in records}) != len(records)):
        raise ValueError("Supply the required evidence types with distinct aliases")
    _constraints(panel, constraints)


def _constraints(panel, constraints):
    if key(panel, "panel") not in PANELS or not isinstance(constraints, dict):
        raise ValueError("Invalid panel or constraints")
    required = {"buyer", "runway"} if panel == "payment" else {"unit"}
    if constraints.keys() != required:
        raise ValueError("Check common constraints")
    if panel == "payment":
        key(constraints["buyer"], "buyer")
        if type(constraints["runway"]) is not int or constraints["runway"] < 0:
            raise ValueError("Invalid runway")
    elif constraints["unit"] != ("months" if panel == "service" else "rial"):
        raise ValueError("Supply comparable units")


def resolve(panel, records, constraints):
    """The workers and controller check the same operation against declared facts."""
    validate(panel, records, constraints)
    by_kind = {r["kind"]: r for r in records}
    values = {k: finding(r) for k, r in by_kind.items()}
    if panel == "payment":
        matches = [r for r in records if r["buyer"] == constraints["buyer"]]
        terms = [r for r in matches if r["kind"] == "amendment"] or matches
        if len({r["days"] for r in terms}) != 1:
            return dict(state="unresolved")
        days = terms[0]["days"]
        gap = max(0, days - constraints["runway"])
        return dict(state="hold" if gap else "within_runway", days=days, gap_days=gap,
                    basis=sorted(r["id"] for r in terms),
                    excluded=sorted(r["id"] for r in records if r not in matches))
    if panel == "ledger":
        if len({r["period"] for r in records}) > 1:
            return dict(state="unresolved")
        return dict(state="reconciled", profit=values["receipts"],
                    discrepancy=values["estimate"] - values["receipts"],
                    basis=[by_kind["receipts"]["id"]])
    if panel == "service":
        term = by_kind["term"]
        paths = [term["break_at"]]
        if not values["notice"]:
            paths.append(term["months"])
        return dict(state="notice_effective" if values["notice"] else "conditional", paths=paths)
    if panel == "equipment":
        feasible = [k for k in ("purchase", "rental")
                    if by_kind[k]["service"] and (k != "rental" or not values["certification"])]
        return dict(state="compare" if feasible else "unresolved", feasible=feasible,
                    cheapest=[k for k in feasible if values[k] == min(values[j] for j in feasible)])
    if panel == "risk":
        triggers = [name for name in ("fx", "approval") if values[name]]
        return dict(state="wait" if triggers else "screen_clear", triggers=triggers,
                    without={k: [j for j in triggers if k != j] for k in values})
    return dict(state="compare", contributions={r["id"]: finding(r) for r in records})


def compute(payload):
    """Return bounded claims. A response is a fresh reconstruction, never a continuation."""
    fields = {"op", "panel", "constraints", "source", "stage"}
    if payload.get("stage") != "first":
        fields.update({"target", "records", "target_job", "message"})
    if payload.keys() != fields or payload["op"] != "assessment":
        raise ValueError("Invalid review envelope")
    row = payload["source"]
    value = finding(row)
    stage = payload["stage"]
    if stage == "first":
        _constraints(payload["panel"], payload["constraints"])
        if row["kind"] not in PANELS[payload["panel"]]:
            raise ValueError("Evidence does not belong to this panel")
        return dict(source=row["id"], value=value)
    rows = payload["records"]
    decision = resolve(payload["panel"], rows, payload["constraints"])
    target = payload["target"]
    if row not in rows or target not in rows or row == target:
        raise ValueError("Invalid assignment")
    link = key(payload["target_job"], "target_job")
    if stage == "challenge":
        if payload["message"] != dict(source=target["id"], value=finding(target)):
            raise ValueError("Challenge does not match the cited finding")
        if row["kind"] in ("summary", "amendment") and (row["buyer"], value) == (
                target["buyer"], finding(target)):
            raise ValueError("No contrary payment observation")
        return dict(source=row["id"], target=link, check=payload["panel"],
                    observed=value, challenged=finding(target))
    if stage == "reply":
        issue = payload["message"]
        if not isinstance(issue, dict) or issue != dict(
                target=key(issue.get("target"), "claim"), source=target["id"],
                check=payload["panel"], observed=finding(target), challenged=value):
            raise ValueError("Reply does not match the challenged claim")
        return dict(source=row["id"], target=link, contrary=target["id"],
                    reconstruction=True, decision=decision)
    raise ValueError("Invalid review stage")
