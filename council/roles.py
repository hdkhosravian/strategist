"""Fixed local calculation roles. Never dispatch a caller-selected command."""
from decimal import Decimal
from hashlib import sha256
import json

ROUTE = "local-v1"
OPERATIONS = {"decision": "information", "treasurer": "cash", "examiner": "assessment"}


def digest(role, payload):
    if (role not in OPERATIONS or not isinstance(payload, dict)
            or payload.get("op") != OPERATIONS[role]):
        raise ValueError("Expected the calculation assigned to this local role")
    if role == "examiner":
        from .challenge import compute
        # Reject malformed stage envelopes before enqueue or any worker launch.
        compute(payload)
    data = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode("ascii")).hexdigest()


def calculate(role, payload):
    """Retain a decision summary only, never the underlying schedule or payoffs."""
    from . import analysis, cash

    if role == "examiner":
        from .challenge import compute
        return validate(role, compute(payload))
    if role == "treasurer":
        result = cash.calculate(payload)
        fields = ("unit", "floor_status", "shortfall", "closing")
    elif role == "decision":
        result = analysis.information(payload)
        fields = ("unit", "choice", "advantage")
    else:
        raise ValueError("Unsupported role")
    return validate(role, {k: result[k] for k in fields})


def validate(role, result):
    from .policy import text
    import re

    if isinstance(result, dict):
        if role == "examiner":
            from .policy import key
            key(result.get("source"), "source")
            if result.keys() == {"source", "value"} and type(result["value"]) is int:
                return result
            key(result.get("target"), "target")
            if (result.keys() == {"source", "target", "check", "observed", "challenged"}
                    and type(result["observed"]) is int and type(result["challenged"]) is int):
                return result
            if (result.keys() == {"source", "target", "contrary", "reconstruction", "decision"}
                    and result["reconstruction"] is True and isinstance(result["decision"], dict)):
                return result
        if (role == "treasurer" and result.keys() == {"unit", "floor_status", "shortfall", "closing"}
                and result["unit"] == "rial" and type(result["closing"]) is int
                # The floor is nonnegative and the minimum includes closing cash.
                and type(result["shortfall"]) is int
                and result["shortfall"] >= max(0, -result["closing"])
                and result["floor_status"] in ("covered", "breach", "incomplete")
                and (result["floor_status"] == "incomplete"
                     or (result["floor_status"] == "breach") == (result["shortfall"] > 0))):
            return result
        if (role == "decision" and result.keys() == {"unit", "choice", "advantage"}
                and len(text(result["unit"], "unit")) <= 32
                and result["choice"] in ("now", "test", "tie")):
            value = result["advantage"]
            if value is None and result["choice"] == "now":
                return result
            if isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value):
                advantage = Decimal(value)
                expected = "test" if advantage > 0 else ("now" if advantage < 0 else "tie")
                if result["choice"] == expected:
                    return result
    raise ValueError("Invalid local reply")
