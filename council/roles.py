"""Fixed local calculation roles. Never dispatch a caller-selected command."""
from hashlib import sha256
import json

ROUTE = "local-v1"
OPERATIONS = {"decision": "information", "treasurer": "cash"}


def digest(role, payload):
    if (role not in OPERATIONS or not isinstance(payload, dict)
            or payload.get("op") != OPERATIONS[role]):
        raise ValueError("Expected the calculation assigned to this local role")
    data = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode("ascii")).hexdigest()


def calculate(role, payload):
    """Retain a decision summary only, never the underlying schedule or payoffs."""
    from . import analysis, cash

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
        if (role == "treasurer" and result.keys() == {"unit", "floor_status", "shortfall", "closing"}
                and result["unit"] == "rial" and type(result["closing"]) is int
                and type(result["shortfall"]) is int and result["shortfall"] >= 0
                and result["floor_status"] in ("covered", "breach", "incomplete")):
            return result
        if (role == "decision" and result.keys() == {"unit", "choice", "advantage"}
                and len(text(result["unit"], "unit")) <= 32
                and result["choice"] in ("now", "test", "tie")):
            value = result["advantage"]
            if ((value is None and result["choice"] == "now")
                    or (isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value))):
                return result
    raise ValueError("Invalid local reply")
