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
        summary = {k: result[k] for k in ("unit", "choice", "advantage")}
        return validate(role, dict(summary, contract=2, immediate=result["now"]["action"],
                                   blocked=result.get("blocked"), loss_limit="loss_limit" in payload,
                                   signals={k: v["action"] for k, v in result["signals"].items()}))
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
        if (role == "decision" and result.keys() == {"unit", "choice", "advantage", "contract",
                "immediate", "blocked", "loss_limit", "signals"}
                and type(result["contract"]) is int and result["contract"] == 2
                and type(result["loss_limit"]) is bool and isinstance(result["signals"], dict)
                and result["immediate"] in ("act", "tie", "abstain")
                and len(text(result["unit"], "unit")) <= 32
                and result["choice"] in ("now", "test", "tie")):
            value = result["advantage"]
            if (value is None and result["choice"] == "now" and result["loss_limit"]
                    and result["blocked"] == "test_cost_exceeds_limit" and not result["signals"]):
                return result
            signals = result["signals"]
            if (result["blocked"] is not None or signals.keys() != {"positive", "negative"}
                    or not any(signals.values())
                    or any(v not in (None, "act", "tie", "abstain") for v in signals.values())):
                raise ValueError("Incomplete decision policy")
            if isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value):
                advantage = Decimal(value)
                expected = "test" if advantage > 0 else ("now" if advantage < 0 else "tie")
                if result["choice"] == expected:
                    return result
    raise ValueError("Invalid local reply")
